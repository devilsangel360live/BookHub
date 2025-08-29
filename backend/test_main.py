from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import JSONResponse
import uvicorn
import os
from pathlib import Path
import glob
import ebooklib
from ebooklib import epub
from PIL import Image
import io
import requests
import json
import re

# Import test config
from test_config import *

app = FastAPI(
    title=PROJECT_NAME,
    openapi_url=f"{API_V1_STR}/openapi.json"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files for covers
app.mount("/covers", StaticFiles(directory=COVERS_PATH), name="covers")

def clean_title_for_search(title):
    """Clean title for better API search results"""
    # Remove common prefixes and suffixes
    title = re.sub(r'^(the|a|an)\s+', '', title.lower())
    title = re.sub(r'\s+(book|novel|story|tale)$', '', title)
    # Remove special characters but keep spaces
    title = re.sub(r'[^\w\s]', '', title)
    return title.strip()

def fetch_google_books_metadata(title, author):
    """Fetch metadata from Google Books API as fallback"""
    try:
        # Search for the book
        search_query = f"{title} {author}"
        search_url = "https://www.googleapis.com/books/v1/volumes"
        params = {
            'q': search_query,
            'maxResults': 1
        }
        
        response = requests.get(search_url, params=params, timeout=10)
        response.raise_for_status()
        
        data = response.json()
        
        if data.get('totalItems', 0) > 0:
            book_data = data['items'][0]
            volume_info = book_data.get('volumeInfo', {})
            
            metadata = {
                'description': volume_info.get('description', ''),
                'publisher': volume_info.get('publisher', ''),
                'page_count': volume_info.get('pageCount'),
                'language': volume_info.get('language', 'en'),
                'isbn': volume_info.get('industryIdentifiers', [{}])[0].get('identifier', '') if volume_info.get('industryIdentifiers') else '',
                'rating': volume_info.get('averageRating'),
                'rating_count': volume_info.get('ratingsCount'),
                'subjects': volume_info.get('categories', [])[:5]
            }
            
            return metadata
            
    except Exception as e:
        print(f"Error fetching Google Books metadata: {e}")
    
    return None

def fetch_openlibrary_metadata(title, author):
    """Fetch metadata from Open Library API"""
    try:
        # Clean the title for better search
        clean_title = clean_title_for_search(title)
        
        # Try multiple search strategies
        search_strategies = [
            # Strategy 1: Title + Author (most specific)
            {'title': clean_title, 'author': author, 'limit': 5},
            # Strategy 2: Just title (broader search)
            {'title': clean_title, 'limit': 10},
            # Strategy 3: Author + title keywords
            {'author': author, 'q': clean_title, 'limit': 5},
        ]
        
        for strategy in search_strategies:
            try:
                search_url = "https://openlibrary.org/search.json"
                response = requests.get(search_url, params=strategy, timeout=10)
                response.raise_for_status()
                
                data = response.json()
                
                if data.get('numFound', 0) > 0:
                    # Get the first (most relevant) result
                    book_data = data['docs'][0]
                    
                    # Extract basic information
                    metadata = {
                        'title': book_data.get('title', title),
                        'author': book_data.get('author_name', [author])[0] if book_data.get('author_name') else author,
                        'description': book_data.get('description', ''),
                        'publisher': book_data.get('publisher', [''])[0] if book_data.get('publisher') else '',
                        'publication_year': book_data.get('first_publish_year'),
                        'language': book_data.get('language', ['en'])[0] if book_data.get('language') else 'en',
                        'page_count': book_data.get('number_of_pages_median'),
                        'subjects': book_data.get('subject', [])[:5],  # Top 5 subjects
                        'isbn': book_data.get('isbn', [''])[0] if book_data.get('isbn') else '',
                        'cover_id': book_data.get('cover_i'),
                        'openlibrary_id': book_data.get('key', ''),
                        'rating': book_data.get('ratings_average'),
                        'rating_count': book_data.get('ratings_count')
                    }
                    
                    # Get cover URL if available
                    if metadata['cover_id']:
                        metadata['cover_url'] = f"https://covers.openlibrary.org/b/id/{metadata['cover_id']}-L.jpg"
                    
                    # If we got a work ID, try to fetch full details
                    if metadata['openlibrary_id'] and metadata['openlibrary_id'].startswith('/works/'):
                        try:
                            work_url = f"https://openlibrary.org{metadata['openlibrary_id']}.json"
                            work_response = requests.get(work_url, timeout=10)
                            work_response.raise_for_status()
                            
                            work_data = work_response.json()
                            
                            # Update with work details
                            if work_data.get('description'):
                                if isinstance(work_data['description'], dict):
                                    metadata['description'] = work_data['description'].get('value', '')
                                else:
                                    metadata['description'] = work_data['description']
                            
                            if work_data.get('subjects'):
                                metadata['subjects'] = work_data['subjects'][:5]
                            
                            if work_data.get('excerpts'):
                                metadata['excerpts'] = work_data['excerpts']
                                
                        except Exception as e:
                            print(f"Error fetching work details: {e}")
                    
                    # If we still don't have a description, try Google Books API
                    if not metadata['description']:
                        google_metadata = fetch_google_books_metadata(title, author)
                        if google_metadata:
                            # Merge Google Books data with Open Library data
                            if google_metadata.get('description'):
                                metadata['description'] = google_metadata['description']
                            if google_metadata.get('publisher') and not metadata['publisher']:
                                metadata['publisher'] = google_metadata['publisher']
                            if google_metadata.get('page_count') and not metadata['page_count']:
                                metadata['page_count'] = google_metadata['page_count']
                            if google_metadata.get('isbn') and not metadata['isbn']:
                                metadata['isbn'] = google_metadata['isbn']
                            if google_metadata.get('rating') and not metadata['rating']:
                                metadata['rating'] = google_metadata['rating']
                            if google_metadata.get('rating_count') and not metadata['rating_count']:
                                metadata['rating_count'] = google_metadata['rating_count']
                            if google_metadata.get('subjects') and not metadata['subjects']:
                                metadata['subjects'] = google_metadata['subjects']
                    
                    # If we got a good result, return it
                    if metadata['description'] or metadata['subjects'] or metadata['publisher']:
                        return metadata
                    
                    # If we got a cover but no description, still return it
                    if metadata['cover_id']:
                        return metadata
                        
            except Exception as e:
                print(f"Search strategy failed: {e}")
                continue
        
        # If no good results from any strategy, try to get at least basic info
        try:
            search_url = "https://openlibrary.org/search.json"
            response = requests.get(search_url, params={'q': f"{title} {author}", 'limit': 1}, timeout=10)
            response.raise_for_status()
            
            data = response.json()
            
            if data.get('numFound', 0) > 0:
                book_data = data['docs'][0]
                
                metadata = {
                    'title': book_data.get('title', title),
                    'author': book_data.get('author_name', [author])[0] if book_data.get('author_name') else author,
                    'description': book_data.get('description', ''),
                    'publisher': book_data.get('publisher', [''])[0] if book_data.get('publisher') else '',
                    'publication_year': book_data.get('first_publish_year'),
                    'language': book_data.get('language', ['en'])[0] if book_data.get('language') else 'en',
                    'page_count': book_data.get('number_of_pages_median'),
                    'subjects': book_data.get('subject', [])[:5],
                    'isbn': book_data.get('isbn', [''])[0] if book_data.get('isbn') else '',
                    'cover_id': book_data.get('cover_i'),
                    'openlibrary_id': book_data.get('key', ''),
                    'rating': book_data.get('ratings_average'),
                    'rating_count': book_data.get('ratings_count')
                }
                
                if metadata['cover_id']:
                    metadata['cover_url'] = f"https://covers.openlibrary.org/b/id/{metadata['cover_id']}-L.jpg"
                
                return metadata
                
        except Exception as e:
            print(f"Fallback search failed: {e}")
        
    except Exception as e:
        print(f"Error fetching Open Library metadata: {e}")
    
    return None

def extract_epub_cover(epub_path):
    """Extract cover image from EPUB file"""
    try:
        book = epub.read_epub(epub_path)
        
        # Look for cover in manifest
        for item in book.get_items():
            if item.get_type() == ebooklib.ITEM_COVER:
                # Save cover image
                cover_filename = f"cover_{os.path.basename(epub_path)}.jpg"
                cover_path = os.path.join(COVERS_PATH, cover_filename)
                
                with open(cover_path, 'wb') as f:
                    f.write(item.get_content())
                
                return cover_filename
        
        # If no cover found, try to find image with 'cover' in filename
        for item in book.get_items():
            if item.get_type() == ebooklib.ITEM_IMAGE and 'cover' in item.get_name().lower():
                cover_filename = f"cover_{os.path.basename(epub_path)}.jpg"
                cover_path = os.path.join(COVERS_PATH, cover_filename)
                
                with open(cover_path, 'wb') as f:
                    f.write(item.get_content())
                
                return cover_filename
                
    except Exception as e:
        print(f"Error extracting cover from {epub_path}: {e}")
    
    return None

def scan_library_for_books():
    """Scan the library folder for actual book files"""
    books = []
    book_id = 1
    
    # Look for actual book files in the library
    for format_ext in SUPPORTED_FORMATS:
        pattern = os.path.join(LIBRARY_PATH, f"*{format_ext}")
        files = glob.glob(pattern)
        
        for file_path in files:
            file_name = os.path.basename(file_path)
            file_size = os.path.getsize(file_path)
            
            # Extract basic info from filename
            title = os.path.splitext(file_name)[0]
            
            # Try to extract author from filename (assuming "Title - Author.ext" format)
            if " - " in title:
                parts = title.split(" - ")
                if len(parts) >= 2:
                    book_title = parts[0].strip()
                    author = parts[1].strip()
                else:
                    book_title = title
                    author = "Unknown Author"
            else:
                book_title = title
                author = "Unknown Author"
            
            # Extract cover for EPUB files
            cover_filename = None
            if format_ext.lower() == '.epub':
                cover_filename = extract_epub_cover(file_path)
            
            # Fetch enhanced metadata from Open Library
            external_metadata = fetch_openlibrary_metadata(book_title, author)
            
            # Format file size
            if file_size > 1024 * 1024:
                size_str = f"{file_size / (1024 * 1024):.1f} MB"
            else:
                size_str = f"{file_size / 1024:.1f} KB"
            
            books.append({
                "id": book_id,
                "title": external_metadata.get('title', book_title) if external_metadata else book_title,
                "subtitle": None,
                "author": {"name": external_metadata.get('author', author) if external_metadata else author},
                "series": None,
                "series_order": None,
                "cover_path": cover_filename,
                "cover_url": external_metadata.get('cover_url') if external_metadata else None,
                "is_read": False,
                "reading_progress": 0,
                "file_format": format_ext.upper().replace(".", ""),
                "file_size": file_size,
                "publication_year": external_metadata.get('publication_year') if external_metadata else None,
                "publisher": external_metadata.get('publisher') if external_metadata else None,
                "language": external_metadata.get('language', 'en') if external_metadata else 'en',
                "page_count": external_metadata.get('page_count') if external_metadata else None,
                "description": external_metadata.get('description') if external_metadata else None,
                "date_added": "2025-08-23T00:00:00Z",
                "date_read": None,
                # Additional metadata from external API
                "subjects": external_metadata.get('subjects', []) if external_metadata else [],
                "isbn": external_metadata.get('isbn') if external_metadata else None,
                "openlibrary_id": external_metadata.get('openlibrary_id') if external_metadata else None,
                "rating": external_metadata.get('rating') if external_metadata else None,
                "rating_count": external_metadata.get('rating_count') if external_metadata else None
            })
            book_id += 1
    
    return books

@app.get("/")
async def root():
    return {"message": "BookHub API is running!", "status": "success"}

@app.get("/health")
async def health_check():
    return {"status": "healthy", "service": "BookHub API"}

@app.get("/api/books")
async def get_books():
    # Get real books from the library
    books = scan_library_for_books()
    
    # Return in the format the frontend expects
    return {
        "books": books,
        "total": len(books),
        "page": 1,
        "per_page": len(books),
        "total_pages": 1
    }

@app.get("/api/books/{book_id}")
async def get_book(book_id: int):
    # Get real books from the library
    books = scan_library_for_books()
    
    # Find the book with the specified ID
    book = next((book for book in books if book["id"] == book_id), None)
    
    if not book:
        raise HTTPException(status_code=404, detail="Book not found")
    
    return book

@app.get("/api/stats/overview")
async def get_stats():
    books = scan_library_for_books()
    total_books = len(books)
    
    # Count formats
    formats = {}
    for book in books:
        format_type = book["file_format"]
        formats[format_type] = formats.get(format_type, 0) + 1
    
    return {
        "total_books": total_books,
        "total_authors": len(set(book["author"]["name"] for book in books)),
        "total_series": 0,
        "total_genres": 0,
        "books_by_format": formats,
        "books_by_year": {},
        "recent_additions": books[:5] if books else []
    }

@app.post("/api/scan")
async def scan_library():
    books = scan_library_for_books()
    return {"message": "Library scan completed", "books_found": len(books)}

if __name__ == "__main__":
    print("Starting BookHub API server...")
    print(f"Library path: {LIBRARY_PATH}")
    print(f"Covers path: {COVERS_PATH}")
    print("Server will be available at: http://localhost:8000")
    print("API docs will be available at: http://localhost:8000/docs")
    
    uvicorn.run(
        "test_main:app",
        host="0.0.0.0",
        port=8000,
        reload=True
    )
