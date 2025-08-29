import os
import time
import logging
from pathlib import Path
from typing import List, Dict, Optional
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
from sqlalchemy.orm import Session
from database import get_db
from models import Book, Author, Series, Genre
from services.metadata_extractor import MetadataExtractor
from config import settings

logger = logging.getLogger(__name__)

class LibraryScanner:
    """Scan and monitor library folder for book files"""
    
    def __init__(self):
        self.library_path = Path(settings.library_path)
        self.metadata_extractor = MetadataExtractor()
        self.observer = None
        self.is_watching = False
        
    def scan_library(self, db: Session) -> Dict[str, int]:
        """Perform initial library scan"""
        logger.info(f"Starting library scan of {self.library_path}")
        
        if not self.library_path.exists():
            logger.error(f"Library path does not exist: {self.library_path}")
            return {"error": "Library path does not exist"}
        
        stats = {
            "total_files": 0,
            "processed_books": 0,
            "errors": 0,
            "new_books": 0,
            "updated_books": 0
        }
        
        try:
            # Get all book files
            book_files = self._get_book_files()
            stats["total_files"] = len(book_files)
            
            for file_path in book_files:
                try:
                    result = self._process_book_file(file_path, db)
                    if result == "new":
                        stats["new_books"] += 1
                    elif result == "updated":
                        stats["updated_books"] += 1
                    stats["processed_books"] += 1
                    
                except Exception as e:
                    logger.error(f"Error processing {file_path}: {str(e)}")
                    stats["errors"] += 1
            
            logger.info(f"Library scan completed: {stats}")
            return stats
            
        except Exception as e:
            logger.error(f"Library scan failed: {str(e)}")
            return {"error": str(e)}
    
    def _get_book_files(self) -> List[Path]:
        """Get all book files from library directory"""
        book_files = []
        
        for file_path in self.library_path.rglob("*"):
            if file_path.is_file() and file_path.suffix.lower() in settings.supported_formats:
                book_files.append(file_path)
        
        return book_files
    
    def _process_book_file(self, file_path: Path, db: Session) -> str:
        """Process a single book file"""
        try:
            # Check if book already exists
            existing_book = db.query(Book).filter(Book.file_path == str(file_path)).first()
            
            if existing_book:
                # Check if file has been modified
                if existing_book.updated_at and file_path.stat().st_mtime <= existing_book.updated_at.timestamp():
                    return "unchanged"
                
                # Update existing book
                return self._update_book(existing_book, file_path, db)
            else:
                # Create new book
                return self._create_book(file_path, db)
                
        except Exception as e:
            logger.error(f"Error processing book file {file_path}: {str(e)}")
            raise
    
    def _create_book(self, file_path: Path, db: Session) -> str:
        """Create a new book record"""
        try:
            # Extract metadata
            metadata = self.metadata_extractor.extract_metadata(str(file_path))
            
            if 'error' in metadata:
                logger.warning(f"Metadata extraction failed for {file_path}: {metadata['error']}")
                # Create basic record with minimal info
                metadata = {
                    'file_path': str(file_path),
                    'file_name': file_path.name,
                    'file_size': file_path.stat().st_size,
                    'file_format': file_path.suffix.lower(),
                    'title': file_path.stem
                }
            
            # Get or create author
            author = None
            if metadata.get('author'):
                author = self._get_or_create_author(metadata['author'], db)
            
            # Get or create series
            series = None
            series_order = None
            if metadata.get('series'):
                series, series_order = self._get_or_create_series(metadata['series'], db)
            
            # Get or create genre
            genre = None
            if metadata.get('genre'):
                genre = self._get_or_create_genre(metadata['genre'], db)
            
            # Create book record
            book = Book(
                title=metadata.get('title', file_path.stem),
                subtitle=metadata.get('subtitle'),
                file_path=str(file_path),
                file_name=metadata.get('file_name', file_path.name),
                file_size=metadata.get('file_size', file_path.stat().st_size),
                file_format=metadata.get('file_format', file_path.suffix.lower()),
                isbn=metadata.get('isbn'),
                publication_year=metadata.get('publication_year'),
                publisher=metadata.get('publisher'),
                language=metadata.get('language', 'en'),
                page_count=metadata.get('page_count'),
                description=metadata.get('description'),
                cover_path=metadata.get('cover_path'),
                cover_url=metadata.get('cover_url'),
                author_id=author.id if author else None,
                series_id=series.id if series else None,
                series_order=series_order,
                genre_id=genre.id if genre else None
            )
            
            db.add(book)
            db.commit()
            
            logger.info(f"Created new book: {book.title}")
            return "new"
            
        except Exception as e:
            db.rollback()
            logger.error(f"Error creating book {file_path}: {str(e)}")
            raise
    
    def _update_book(self, book: Book, file_path: Path, db: Session) -> str:
        """Update existing book record"""
        try:
            # Extract fresh metadata
            metadata = self.metadata_extractor.extract_metadata(str(file_path))
            
            if 'error' not in metadata:
                # Update metadata fields
                if metadata.get('title'):
                    book.title = metadata['title']
                if metadata.get('subtitle'):
                    book.subtitle = metadata['subtitle']
                if metadata.get('isbn'):
                    book.isbn = metadata['isbn']
                if metadata.get('publication_year'):
                    book.publication_year = metadata['publication_year']
                if metadata.get('publisher'):
                    book.publisher = metadata['publisher']
                if metadata.get('language'):
                    book.language = metadata['language']
                if metadata.get('page_count'):
                    book.page_count = metadata['page_count']
                if metadata.get('description'):
                    book.description = metadata['description']
                if metadata.get('cover_path'):
                    book.cover_path = metadata['cover_path']
                if metadata.get('cover_url'):
                    book.cover_url = metadata['cover_url']
                
                # Update relationships
                if metadata.get('author'):
                    author = self._get_or_create_author(metadata['author'], db)
                    book.author_id = author.id
                
                if metadata.get('series'):
                    series, series_order = self._get_or_create_series(metadata['series'], db)
                    book.series_id = series.id
                    book.series_order = series_order
                
                if metadata.get('genre'):
                    genre = self._get_or_create_genre(metadata['genre'], db)
                    book.genre_id = genre.id
                
                # Update file info
                book.file_size = file_path.stat().st_size
                book.updated_at = time.time()
                
                db.commit()
                logger.info(f"Updated book: {book.title}")
                return "updated"
            
            return "unchanged"
            
        except Exception as e:
            db.rollback()
            logger.error(f"Error updating book {file_path}: {str(e)}")
            raise
    
    def _get_or_create_author(self, name: str, db: Session) -> Author:
        """Get existing author or create new one"""
        author = db.query(Author).filter(Author.name == name).first()
        if not author:
            author = Author(name=name)
            db.add(author)
            db.commit()
        return author
    
    def _get_or_create_series(self, name: str, db: Session) -> tuple[Series, Optional[int]]:
        """Get existing series or create new one"""
        series = db.query(Series).filter(Series.name == name).first()
        if not series:
            series = Series(name=name)
            db.add(series)
            db.commit()
        
        # For now, we'll set series_order to None
        # This could be enhanced to parse series numbers from titles
        return series, None
    
    def _get_or_create_genre(self, name: str, db: Session) -> Genre:
        """Get existing genre or create new one"""
        genre = db.query(Genre).filter(Genre.name == name).first()
        if not genre:
            genre = Genre(name=name)
            db.add(genre)
            db.commit()
        return genre
    
    def start_watching(self):
        """Start watching library folder for changes"""
        if self.is_watching:
            return
        
        try:
            event_handler = LibraryEventHandler(self)
            self.observer = Observer()
            self.observer.schedule(event_handler, str(self.library_path), recursive=True)
            self.observer.start()
            self.is_watching = True
            logger.info(f"Started watching library folder: {self.library_path}")
            
        except Exception as e:
            logger.error(f"Failed to start file watching: {str(e)}")
    
    def stop_watching(self):
        """Stop watching library folder"""
        if self.observer:
            self.observer.stop()
            self.observer.join()
            self.is_watching = False
            logger.info("Stopped watching library folder")
    
    def cleanup_orphaned_books(self, db: Session) -> int:
        """Remove books that no longer exist on disk"""
        try:
            # Get all books from database
            books = db.query(Book).all()
            orphaned_count = 0
            
            for book in books:
                if not Path(book.file_path).exists():
                    # Remove cover file if it exists
                    if book.cover_path and Path(book.cover_path).exists():
                        Path(book.cover_path).unlink()
                    
                    # Remove book record
                    db.delete(book)
                    orphaned_count += 1
            
            db.commit()
            logger.info(f"Cleaned up {orphaned_count} orphaned books")
            return orphaned_count
            
        except Exception as e:
            db.rollback()
            logger.error(f"Error cleaning up orphaned books: {str(e)}")
            return 0


class LibraryEventHandler(FileSystemEventHandler):
    """Handle file system events for library folder"""
    
    def __init__(self, scanner: LibraryScanner):
        self.scanner = scanner
    
    def on_created(self, event):
        if not event.is_directory and Path(event.src_path).suffix.lower() in settings.supported_formats:
            logger.info(f"New book file detected: {event.src_path}")
            # Process the new file
            with next(get_db()) as db:
                self.scanner._process_book_file(Path(event.src_path), db)
    
    def on_deleted(self, event):
        if not event.is_directory and Path(event.src_path).suffix.lower() in settings.supported_formats:
            logger.info(f"Book file deleted: {event.src_path}")
            # Remove from database
            with next(get_db()) as db:
                book = db.query(Book).filter(Book.file_path == event.src_path).first()
                if book:
                    if book.cover_path and Path(book.cover_path).exists():
                        Path(book.cover_path).unlink()
                    db.delete(book)
                    db.commit()
    
    def on_modified(self, event):
        if not event.is_directory and Path(event.src_path).suffix.lower() in settings.supported_formats:
            logger.info(f"Book file modified: {event.src_path}")
            # Update the book
            with next(get_db()) as db:
                book = db.query(Book).filter(Book.file_path == event.src_path).first()
                if book:
                    self.scanner._update_book(book, Path(event.src_path), db)
