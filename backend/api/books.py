from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, desc, asc
from typing import Optional, List
from database import get_db
from models import Book, Author, Series, Genre
from schemas import (
    Book as BookSchema, BookCreate, BookUpdate, BookListResponse,
    BookFilter, BookSort, PaginationParams, APIResponse
)
from services.library_scanner import LibraryScanner
import logging

logger = logging.getLogger(__name__)
router = APIRouter()

@router.get("/", response_model=BookListResponse)
async def get_books(
    page: int = Query(1, ge=1, description="Page number"),
    per_page: int = Query(24, ge=1, le=100, description="Books per page"),
    title: Optional[str] = Query(None, description="Filter by title (partial match)"),
    author: Optional[str] = Query(None, description="Filter by author name"),
    series: Optional[str] = Query(None, description="Filter by series name"),
    genre: Optional[str] = Query(None, description="Filter by genre"),
    format: Optional[str] = Query(None, description="Filter by file format"),
    year_from: Optional[int] = Query(None, ge=1800, le=2030, description="Filter by year from"),
    year_to: Optional[int] = Query(None, ge=1800, le=2030, description="Filter by year to"),
    is_read: Optional[bool] = Query(None, description="Filter by read status"),
    language: Optional[str] = Query(None, description="Filter by language"),
    sort_by: str = Query("title", description="Sort field"),
    sort_order: str = Query("asc", description="Sort order (asc/desc)"),
    db: Session = Depends(get_db)
):
    """Get paginated list of books with optional filtering and sorting"""
    try:
        # Build query
        query = db.query(Book).options(
            db.joinedload(Book.author),
            db.joinedload(Book.series),
            db.joinedload(Book.genre)
        )
        
        # Apply filters
        if title:
            query = query.filter(Book.title.ilike(f"%{title}%"))
        
        if author:
            query = query.join(Author).filter(Author.name.ilike(f"%{author}%"))
        
        if series:
            query = query.join(Series).filter(Series.name.ilike(f"%{series}%"))
        
        if genre:
            query = query.join(Genre).filter(Genre.name.ilike(f"%{genre}%"))
        
        if format:
            query = query.filter(Book.file_format == format.lower())
        
        if year_from:
            query = query.filter(Book.publication_year >= year_from)
        
        if year_to:
            query = query.filter(Book.publication_year <= year_to)
        
        if is_read is not None:
            query = query.filter(Book.is_read == is_read)
        
        if language:
            query = query.filter(Book.language == language.lower())
        
        # Get total count
        total = query.count()
        
        # Apply sorting
        if sort_by == "title":
            query = query.order_by(asc(Book.title) if sort_order == "asc" else desc(Book.title))
        elif sort_by == "author":
            query = query.join(Author).order_by(asc(Author.name) if sort_order == "asc" else desc(Author.name))
        elif sort_by == "date_added":
            query = query.order_by(asc(Book.date_added) if sort_order == "asc" else desc(Book.date_added))
        elif sort_by == "publication_year":
            query = query.order_by(asc(Book.publication_year) if sort_order == "asc" else desc(Book.publication_year))
        elif sort_by == "file_size":
            query = query.order_by(asc(Book.file_size) if sort_order == "asc" else desc(Book.file_size))
        else:
            query = query.order_by(asc(Book.title))
        
        # Apply pagination
        offset = (page - 1) * per_page
        books = query.offset(offset).limit(per_page).all()
        
        # Calculate pagination info
        total_pages = (total + per_page - 1) // per_page
        
        return BookListResponse(
            books=books,
            total=total,
            page=page,
            per_page=per_page,
            total_pages=total_pages
        )
        
    except Exception as e:
        logger.error(f"Error fetching books: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")

@router.get("/{book_id}", response_model=BookSchema)
async def get_book(book_id: int, db: Session = Depends(get_db)):
    """Get a specific book by ID"""
    try:
        book = db.query(Book).options(
            db.joinedload(Book.author),
            db.joinedload(Book.series),
            db.joinedload(Book.genre)
        ).filter(Book.id == book_id).first()
        
        if not book:
            raise HTTPException(status_code=404, detail="Book not found")
        
        return book
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching book {book_id}: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")

@router.put("/{book_id}", response_model=BookSchema)
async def update_book(
    book_id: int,
    book_update: BookUpdate,
    db: Session = Depends(get_db)
):
    """Update a book's metadata"""
    try:
        book = db.query(Book).filter(Book.id == book_id).first()
        if not book:
            raise HTTPException(status_code=404, detail="Book not found")
        
        # Update fields
        update_data = book_update.dict(exclude_unset=True)
        for field, value in update_data.items():
            setattr(book, field, value)
        
        # Update timestamp
        from datetime import datetime
        book.updated_at = datetime.utcnow()
        
        db.commit()
        db.refresh(book)
        
        return book
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"Error updating book {book_id}: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")

@router.delete("/{book_id}")
async def delete_book(book_id: int, db: Session = Depends(get_db)):
    """Delete a book (removes from database but keeps file)"""
    try:
        book = db.query(Book).filter(Book.id == book_id).first()
        if not book:
            raise HTTPException(status_code=404, detail="Book not found")
        
        # Remove cover file if it exists
        if book.cover_path:
            import os
            if os.path.exists(book.cover_path):
                os.remove(book.cover_path)
        
        db.delete(book)
        db.commit()
        
        return {"message": "Book deleted successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"Error deleting book {book_id}: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")

@router.post("/{book_id}/toggle-read")
async def toggle_read_status(book_id: int, db: Session = Depends(get_db)):
    """Toggle the read status of a book"""
    try:
        book = db.query(Book).filter(Book.id == book_id).first()
        if not book:
            raise HTTPException(status_code=404, detail="Book not found")
        
        book.is_read = not book.is_read
        
        # Update reading progress
        if book.is_read:
            book.reading_progress = 1.0
            from datetime import datetime
            book.date_read = datetime.utcnow()
        else:
            book.reading_progress = 0.0
            book.date_read = None
        
        db.commit()
        db.refresh(book)
        
        return {
            "message": f"Book marked as {'read' if book.is_read else 'unread'}",
            "is_read": book.is_read
        }
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"Error toggling read status for book {book_id}: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")

@router.get("/stats/overview")
async def get_library_stats(db: Session = Depends(get_db)):
    """Get library statistics overview"""
    try:
        total_books = db.query(Book).count()
        total_authors = db.query(Author).count()
        total_series = db.query(Series).count()
        total_genres = db.query(Genre).count()
        
        # Books by format
        from sqlalchemy import func
        format_stats = db.query(
            Book.file_format,
            func.count(Book.id)
        ).group_by(Book.file_format).all()
        
        books_by_format = {fmt: count for fmt, count in format_stats}
        
        # Books by year
        year_stats = db.query(
            Book.publication_year,
            func.count(Book.id)
        ).filter(Book.publication_year.isnot(None)).group_by(Book.publication_year).all()
        
        books_by_year = {year: count for year, count in year_stats}
        
        # Recent additions
        recent_books = db.query(Book).order_by(desc(Book.date_added)).limit(10).all()
        
        return {
            "total_books": total_books,
            "total_authors": total_authors,
            "total_series": total_series,
            "total_genres": total_genres,
            "books_by_format": books_by_format,
            "books_by_year": books_by_year,
            "recent_additions": recent_books
        }
        
    except Exception as e:
        logger.error(f"Error fetching library stats: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")

@router.post("/scan")
async def scan_library(db: Session = Depends(get_db)):
    """Trigger a manual library scan"""
    try:
        scanner = LibraryScanner()
        stats = scanner.scan_library(db)
        
        if "error" in stats:
            return {
                "success": False,
                "message": "Library scan failed",
                "error": stats["error"]
            }
        
        return {
            "success": True,
            "message": "Library scan completed successfully",
            "stats": stats
        }
        
    except Exception as e:
        logger.error(f"Error during library scan: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")
