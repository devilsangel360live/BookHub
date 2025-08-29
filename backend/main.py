from fastapi import FastAPI, HTTPException, Depends, UploadFile, File, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import JSONResponse
import uvicorn
import os
import shutil
from pathlib import Path
import requests
import json
import re
import hashlib
from datetime import datetime, timedelta
from typing import List, Optional, Dict

# Import database models and functions
from database import SessionLocal, Author, Book, BookMetadata, APICache, get_db
from sqlalchemy.orm import Session

# Import test config for paths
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

# Note: Covers are served dynamically via the /covers/{author_name}/{book_title}/{filename} endpoint
# No static file mounting needed

# Static file serving for the library folder (includes covers)
app.mount("/library", StaticFiles(directory=LIBRARY_PATH), name="library")

def clean_title_for_search(title):
    """Clean title for better API search results"""
    title = re.sub(r'^(the|a|an)\s+', '', title.lower())
    title = re.sub(r'\s+(book|novel|story|tale)$', '', title)
    title = re.sub(r'[^\w\s]', '', title)
    return title.strip()

def get_cache_key(title: str, author: str) -> str:
    """Generate a cache key for API calls"""
    search_string = f"{title.lower().strip()} {author.lower().strip()}"
    return hashlib.md5(search_string.encode()).hexdigest()

def get_cached_metadata(title: str, author: str, db: Session) -> Optional[dict]:
    """Get cached metadata from database"""
    cache_key = get_cache_key(title, author)
    cache_entry = db.query(APICache).filter(APICache.search_key == cache_key).first()
    
    if cache_entry and cache_entry.expires_at > datetime.utcnow():
        return cache_entry.cached_metadata
    
    return None

def cache_metadata(title: str, author: str, metadata: dict, db: Session):
    """Cache metadata in database"""
    cache_key = get_cache_key(title, author)
    
    # Set expiration to 30 days from now
    expires_at = datetime.utcnow() + timedelta(days=30)
    
    # Check if entry exists
    existing = db.query(APICache).filter(APICache.search_key == cache_key).first()
    
    if existing:
        existing.cached_metadata = metadata
        existing.expires_at = expires_at
        existing.created_at = datetime.utcnow()
    else:
        cache_entry = APICache(
            search_key=cache_key,
            cached_metadata=metadata,
            expires_at=expires_at
        )
        db.add(cache_entry)
    
    db.commit()

def fetch_google_books_metadata(title: str, author: str) -> Optional[dict]:
    """Fetch metadata from Google Books API"""
    try:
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
                'description': render_html_text(volume_info.get('description', '')),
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

def fetch_openlibrary_metadata(title: str, author: str) -> Optional[dict]:
    """Fetch metadata from Open Library API"""
    try:
        clean_title = clean_title_for_search(title)
        
        search_strategies = [
            {'title': clean_title, 'author': author, 'limit': 5},
            {'title': clean_title, 'limit': 10},
            {'author': author, 'q': clean_title, 'limit': 5},
        ]
        
        for strategy in search_strategies:
            try:
                search_url = "https://openlibrary.org/search.json"
                response = requests.get(search_url, params=strategy, timeout=10)
                response.raise_for_status()
                
                data = response.json()
                
                if data.get('numFound', 0) > 0:
                    book_data = data['docs'][0]
                    
                    metadata = {
                        'title': book_data.get('title', title),
                        'author': book_data.get('author_name', [author])[0] if book_data.get('author_name') else author,
                        'description': render_html_text(book_data.get('description', '')),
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
                    
                    # Try to get work details
                    if metadata['openlibrary_id'] and metadata['openlibrary_id'].startswith('/works/'):
                        try:
                            work_url = f"https://openlibrary.org{metadata['openlibrary_id']}.json"
                            work_response = requests.get(work_url, timeout=10)
                            work_response.raise_for_status()
                            
                            work_data = work_response.json()
                            
                            if work_data.get('description'):
                                if isinstance(work_data['description'], dict):
                                    metadata['description'] = render_html_text(work_data['description'].get('value', ''))
                                else:
                                    metadata['description'] = render_html_text(work_data['description'])
                            
                            if work_data.get('subjects'):
                                metadata['subjects'] = work_data['subjects'][:5]
                                
                        except Exception as e:
                            print(f"Error fetching work details: {e}")
                    
                    return metadata
                        
            except Exception as e:
                print(f"Search strategy failed: {e}")
                continue
        
        return None
        
    except Exception as e:
        print(f"Error fetching Open Library metadata: {e}")
        return None

def download_and_save_cover(cover_url: str, book_folder: Path, author: str, title: str) -> Optional[Path]:
    """Download cover from external URL and save it locally as cover.jpg"""
    try:
        if not cover_url or not cover_url.startswith('http'):
            return None
            
        print(f"Downloading cover for '{title}' by {author} from: {cover_url}")
        
        # Download the cover image
        response = requests.get(cover_url, timeout=10)
        response.raise_for_status()
        
        # Save as cover.jpg in the book folder
        cover_path = book_folder / "cover.jpg"
        with open(cover_path, "wb") as f:
            f.write(response.content)
        
        print(f"Cover saved to: {cover_path}")
        return cover_path
        
    except Exception as e:
        print(f"Error downloading cover for '{title}': {e}")
        return None

def fetch_and_cache_metadata(title: str, author: str, db: Session, book_folder: Path = None) -> Optional[dict]:
    """Fetch metadata from APIs and cache the result"""
    # Check cache first
    cached = get_cached_metadata(title, author, db)
    if cached:
        print(f"📋 Using cached metadata for: {title} by {author}")
        return cached
    
    print(f"🌐 Fetching fresh metadata for: {title} by {author}")
    
    # Try Open Library first
    metadata = fetch_openlibrary_metadata(title, author)
    
    # If no description, try Google Books
    if not metadata or not metadata.get('description'):
        google_metadata = fetch_google_books_metadata(title, author)
        if google_metadata:
            if metadata:
                # Merge data
                metadata.update(google_metadata)
            else:
                metadata = google_metadata
    
    # If we have a cover URL and a book folder, download and save the cover
    if metadata and metadata.get('cover_url') and book_folder:
        cover_path = download_and_save_cover(metadata['cover_url'], book_folder, author, title)
        if cover_path:
            # Update the metadata to include the local cover path
            metadata['local_cover_path'] = str(cover_path)
            # Remove the external URL since we now have a local copy
            metadata.pop('cover_url', None)
    
    # Cache the result
    if metadata:
        cache_metadata(title, author, metadata, db)
    
    return metadata

def extract_author_from_filename(filename: str) -> tuple[str, str]:
    """Extract author and title from filename like 'Title - Author.ext'"""
    # Remove file extension
    name_without_ext = Path(filename).stem
    
    # Split by ' - ' (common format)
    if ' - ' in name_without_ext:
        parts = name_without_ext.split(' - ')
        if len(parts) >= 2:
            title = parts[0].strip()
            author = parts[1].strip()
            return title, author
    
    # If no separator found, assume the whole name is the title
    return name_without_ext.strip(), "Unknown Author"

def clean_filename_for_folder(filename: str) -> str:
    """Clean filename to be safe for folder names"""
    # Remove or replace invalid characters
    cleaned = re.sub(r'[<>:"/\\|?*]', '_', filename)
    # Remove extra spaces and underscores
    cleaned = re.sub(r'[\s_]+', '_', cleaned)
    # Remove leading/trailing underscores
    cleaned = cleaned.strip('_')
    return cleaned

def render_html_text(text: str) -> str:
    """Convert HTML tags and entities to readable text with proper formatting"""
    if not text:
        return text
    
    # Convert HTML entities to readable characters
    html_entities = {
        '&amp;': '&',
        '&lt;': '<',
        '&gt;': '>',
        '&quot;': '"',
        '&apos;': "'",
        '&nbsp;': ' ',
        '&hellip;': '...',
        '&mdash;': '—',
        '&ndash;': '–',
        '&ldquo;': '"',
        '&rdquo;': '"',
        '&lsquo;': ''',
        '&rsquo;': ''',
        '&hellip;': '...',
        '&mdash;': '—',
        '&ndash;': '–'
    }
    
    # Replace HTML entities
    for entity, replacement in html_entities.items():
        text = text.replace(entity, replacement)
    
    # Convert common HTML tags to readable formatting
    # Bold text
    text = re.sub(r'<b>(.*?)</b>', r'**\1**', text)
    text = re.sub(r'<strong>(.*?)</strong>', r'**\1**', text)
    
    # Italic text
    text = re.sub(r'<i>(.*?)</i>', r'*\1*', text)
    text = re.sub(r'<em>(.*?)</em>', r'*\1*', text)
    
    # Underlined text
    text = re.sub(r'<u>(.*?)</u>', r'__\1__', text)
    
    # Line breaks
    text = re.sub(r'<br\s*/?>', '\n', text)
    text = re.sub(r'<p>(.*?)</p>', r'\1\n\n', text)
    
    # Headers
    text = re.sub(r'<h[1-6]>(.*?)</h[1-6]>', r'**\1**\n', text)
    
    # Lists
    text = re.sub(r'<li>(.*?)</li>', r'• \1', text)
    text = re.sub(r'<ul>(.*?)</ul>', r'\1\n', text, flags=re.DOTALL)
    text = re.sub(r'<ol>(.*?)</ol>', r'\1\n', text, flags=re.DOTALL)
    
    # Remove any remaining HTML tags
    text = re.sub(r'<[^>]+>', '', text)
    
    # Clean up extra whitespace
    text = re.sub(r'\s+', ' ', text)
    text = text.strip()
    
    return text



def process_uploaded_book(file: UploadFile, db: Session) -> dict:
    """Process an uploaded book file and add it to the library with proper metadata extraction"""
    try:
        print(f"Processing uploaded book: {file.filename}")
        
        # Validate file format
        file_extension = Path(file.filename).suffix.lower()
        supported_formats = ['.epub', '.pdf', '.mobi', '.azw3']
        
        if file_extension not in supported_formats:
            raise HTTPException(status_code=400, detail=f"Unsupported file format: {file_extension}")
        
        # Extract author and title from filename as fallback
        title, author = extract_author_from_filename(file.filename)
        print(f"Extracted from filename - Title: {title}, Author: {author}")
        
        # Clean names for folder creation - always use underscores for consistency
        clean_title = title.replace(' ', '_')
        clean_author = author.replace(' ', '_')
        
        # Create hierarchical folder structure
        author_folder = Path(LIBRARY_PATH) / clean_author
        book_folder = author_folder / clean_title
        
        # Create folders if they don't exist
        author_folder.mkdir(parents=True, exist_ok=True)
        book_folder.mkdir(parents=True, exist_ok=True)
        
        # Save the book file
        book_file_path = book_folder / file.filename
        with open(book_file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        print(f"Book file saved to: {book_file_path}")
        
        # Extract metadata and cover from the actual book file
        extracted_metadata = {}
        cover_path = None
        
        try:
            if file_extension == '.epub':
                extracted_metadata, cover_path = extract_epub_metadata_and_cover(book_file_path, book_folder)
            elif file_extension == '.pdf':
                extracted_metadata, cover_path = extract_pdf_metadata_and_cover(book_file_path, book_folder)
            elif file_extension == '.mobi':
                extracted_metadata, cover_path = extract_mobi_metadata_and_cover(book_file_path, book_folder)
            elif file_extension == '.azw3':
                extracted_metadata, cover_path = extract_azw3_metadata_and_cover(book_file_path, book_folder)
            
            print(f"Extracted metadata: {extracted_metadata}")
            if cover_path:
                print(f"Cover extracted to: {cover_path}")
            
        except Exception as e:
            print(f"Warning: Could not extract metadata from file: {e}")
            # Continue with filename-based metadata
        
        # Use extracted metadata if available, otherwise use filename-based
        if extracted_metadata.get('title'):
            title = extracted_metadata['title']
        if extracted_metadata.get('author'):
            author = extracted_metadata['author']
            clean_author = clean_filename_for_folder(author)
            # Update folder structure if author changed
            if clean_author != clean_filename_for_folder(extract_author_from_filename(file.filename)[1]):
                # Move to new author folder
                new_author_folder = Path(LIBRARY_PATH) / clean_author
                new_book_folder = new_author_folder / clean_title
                new_author_folder.mkdir(parents=True, exist_ok=True)
                new_book_folder.mkdir(parents=True, exist_ok=True)
                
                # Move files
                shutil.move(str(book_folder), str(new_book_folder))
                book_folder = new_book_folder
                book_file_path = book_folder / file.filename
                if cover_path:
                    cover_path = book_folder / "cover.jpg"
        
        # Check if author exists, create if not
        db_author = db.query(Author).filter(Author.name == author).first()
        if not db_author:
            db_author = Author(name=author, folder_path=str(author_folder))
            db.add(db_author)
            db.flush()
            print(f"Created new author: {author}")
        
        # Create book record
        db_book = Book(
            title=title,
            author_id=db_author.id,
            file_format=file_extension[1:],
            file_size=book_file_path.stat().st_size,
            folder_path=str(book_folder),
            file_path=str(book_file_path),
            cover_path=str(cover_path) if cover_path else None
        )
        db.add(db_book)
        db.flush()
        print(f"Created book record: {title}")
        
        # Create metadata record with extracted data
        db_metadata = BookMetadata(
            book_id=db_book.id,
            description=extracted_metadata.get('description', ''),
            publisher=extracted_metadata.get('publisher', ''),
            publication_year=extracted_metadata.get('publication_year'),
            page_count=extracted_metadata.get('page_count'),
            isbn=extracted_metadata.get('isbn', ''),
            language=extracted_metadata.get('language', 'en'),
            subjects=extracted_metadata.get('subjects', []),
            external_cover_url="",
            rating=None,
            rating_count=None
        )
        db.add(db_metadata)
        db.commit()
        print(f"Created metadata record for: {title}")
        
        # Fetch additional external metadata if we don't have enough
        if not db_metadata.description or not db_metadata.publisher:
            print(f"Fetching external metadata for: {title}")
            external_metadata = fetch_and_cache_metadata(title, author, db, book_folder)
            if external_metadata:
                # Update metadata in database
                if not db_metadata.description:
                    db_metadata.description = external_metadata.get('description', '')
                if not db_metadata.publisher:
                    db_metadata.publisher = external_metadata.get('publisher', '')
                if not db_metadata.publication_year:
                    db_metadata.publication_year = external_metadata.get('publication_year')
                if not db_metadata.page_count:
                    db_metadata.page_count = external_metadata.get('page_count')
                if not db_metadata.isbn:
                    db_metadata.isbn = external_metadata.get('isbn', '')
                if not db_metadata.subjects:
                    db_metadata.subjects = external_metadata.get('subjects', [])
                
                # Update external cover URL (will be empty since we download covers locally)
                db_metadata.external_cover_url = ""
                db_metadata.rating = external_metadata.get('rating')
                db_metadata.rating_count = external_metadata.get('rating_count')
                db_metadata.last_api_update = datetime.utcnow()
                
                # If we downloaded a cover, update the book record
                if external_metadata.get('local_cover_path'):
                    db_book.cover_path = external_metadata['local_cover_path']
                    cover_path = Path(external_metadata['local_cover_path'])
                
                db.commit()
                print(f"Updated with external metadata: {title}")
        
        # Generate cover URL for frontend
        cover_url = None
        if cover_path:
            # Convert to relative URL
            library_path_str = str(Path(LIBRARY_PATH).resolve())
            relative_path = str(cover_path).replace(library_path_str, '').replace('\\', '/')
            cover_url = relative_path
        
        return {
            "success": True,
            "message": f"Book '{title}' by {author} added successfully",
            "book_id": db_book.id,
            "title": title,
            "author": author,
            "file_path": str(book_file_path),
            "cover_path": str(cover_path) if cover_path else None,
            "cover_url": cover_url,
            "extracted_metadata": extracted_metadata
        }
        
    except Exception as e:
        db.rollback()
        print(f"Error processing book: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Error processing book: {str(e)}")

def extract_epub_metadata_and_cover(book_path: Path, book_folder: Path) -> tuple[dict, Path]:
    """Extract metadata and cover from EPUB file"""
    try:
        import ebooklib
        from ebooklib import epub
        
        book = epub.read_epub(book_path)
        metadata = {}
        cover_path = None
        
        # Extract metadata from EPUB
        if book.get_metadata('DC', 'title'):
            metadata['title'] = book.get_metadata('DC', 'title')[0][0]
        if book.get_metadata('DC', 'creator'):
            metadata['author'] = book.get_metadata('DC', 'creator')[0][0]
        if book.get_metadata('DC', 'description'):
            metadata['description'] = book.get_metadata('DC', 'description')[0][0]
        if book.get_metadata('DC', 'publisher'):
            metadata['publisher'] = book.get_metadata('DC', 'publisher')[0][0]
        if book.get_metadata('DC', 'date'):
            date_str = book.get_metadata('DC', 'date')[0][0]
            try:
                # Try to extract year from date string
                import re
                year_match = re.search(r'\b(19|20)\d{2}\b', date_str)
                if year_match:
                    metadata['publication_year'] = int(year_match.group())
            except:
                pass
        if book.get_metadata('DC', 'language'):
            metadata['language'] = book.get_metadata('DC', 'language')[0][0]
        if book.get_metadata('DC', 'identifier'):
            # Look for ISBN
            for identifier in book.get_metadata('DC', 'identifier'):
                id_value = identifier[0]
                if len(id_value) in [10, 13] and id_value.replace('-', '').isdigit():
                    metadata['isbn'] = id_value
                    break
        
        # Extract cover image
        for item in book.get_items():
            if item.get_type() == ebooklib.ITEM_COVER:
                cover_data = item.get_content()
                cover_path = book_folder / "cover.jpg"
                with open(cover_path, "wb") as f:
                    f.write(cover_data)
                break
        
        # If no cover found, try to find cover in manifest
        if not cover_path:
            for item in book.get_items():
                if 'cover' in item.get_name().lower() or 'cover' in item.get_type():
                    try:
                        cover_data = item.get_content()
                        cover_path = book_folder / "cover.jpg"
                        with open(cover_path, "wb") as f:
                            f.write(cover_data)
                        break
                    except:
                        continue
        
        print(f"EPUB metadata extracted: {metadata}")
        return metadata, cover_path
        
    except Exception as e:
        print(f"Error extracting EPUB metadata: {e}")
        return {}, None

def extract_pdf_metadata_and_cover(book_path: Path, book_folder: Path) -> tuple[dict, Path]:
    """Extract metadata and cover from PDF file"""
    try:
        import PyPDF2
        from PIL import Image
        import io
        
        metadata = {}
        cover_path = None
        
        with open(book_path, 'rb') as file:
            pdf_reader = PyPDF2.PdfReader(file)
            
            # Extract metadata
            if pdf_reader.metadata:
                info = pdf_reader.metadata
                if info.get('/Title'):
                    metadata['title'] = info['/Title']
                if info.get('/Author'):
                    metadata['author'] = info['/Author']
                if info.get('/Subject'):
                    metadata['description'] = info['/Subject']
                if info.get('/Creator'):
                    metadata['publisher'] = info['/Creator']
                if info.get('/CreationDate'):
                    date_str = info['/CreationDate']
                    try:
                        import re
                        year_match = re.search(r'\b(19|20)\d{2}\b', date_str)
                        if year_match:
                            metadata['publication_year'] = int(year_match.group())
                    except:
                        pass
            
            # Try to extract cover from first page
            try:
                first_page = pdf_reader.pages[0]
                # This is a simplified approach - PDF cover extraction is complex
                # For now, we'll just note that we have a PDF
                metadata['page_count'] = len(pdf_reader.pages)
            except:
                pass
        
        print(f"PDF metadata extracted: {metadata}")
        return metadata, cover_path
        
    except Exception as e:
        print(f"Error extracting PDF metadata: {e}")
        return {}, None

def extract_mobi_metadata_and_cover(book_path: Path, book_folder: Path) -> tuple[dict, Path]:
    """Extract metadata and cover from MOBI file"""
    try:
        # MOBI parsing is complex and requires specialized libraries
        # For now, return basic info
        metadata = {
            'file_format': 'MOBI',
            'note': 'MOBI metadata extraction not yet implemented'
        }
        
        print(f"MOBI metadata extracted: {metadata}")
        return metadata, None
        
    except Exception as e:
        print(f"Error extracting MOBI metadata: {e}")
        return {}, None

def extract_azw3_metadata_and_cover(book_path: Path, book_folder: Path) -> tuple[dict, Path]:
    """Extract metadata and cover from AZW3 file"""
    try:
        # AZW3 is Amazon's format, similar to MOBI
        # For now, return basic info
        metadata = {
            'file_format': 'AZW3',
            'note': 'AZW3 metadata extraction not yet implemented'
        }
        
        print(f"AZW3 metadata extracted: {metadata}")
        return metadata, None
        
    except Exception as e:
        print(f"Error extracting AZW3 metadata: {e}")
        return {}, None

def scan_library_from_database(db: Session) -> List[Dict]:
    """Retrieve books from database and fetch/update metadata if missing"""
    from pathlib import Path
    
    print("DEBUG: scan_library_from_database called")
    
    try:
        # Get all books with their authors and metadata
        books = db.query(Book).join(Author).join(BookMetadata).all()
        print(f"DEBUG: Found {len(books)} books in database")
        
        if not books:
            print("DEBUG: No books found in database query")
            return []
        
        result = []
        for book in books:
            print(f"DEBUG: Processing book: {book.title} by {book.author.name}")
            
            # Check if we need to fetch external metadata or download covers
            should_fetch_metadata = (not book.book_metadata.description or not book.book_metadata.publisher)
            should_fetch_cover = (not book.cover_path or not Path(book.cover_path).exists())
            
            if should_fetch_metadata or should_fetch_cover:
                print(f"DEBUG: Fetching external metadata for {book.title} (metadata: {should_fetch_metadata}, cover: {should_fetch_cover})")
                external_metadata = fetch_and_cache_metadata(book.title, book.author.name, db, Path(book.folder_path))
                if external_metadata:
                    # Update the metadata in the database
                    if should_fetch_metadata:
                        book.book_metadata.description = external_metadata.get('description', '')
                        book.book_metadata.publisher = external_metadata.get('publisher', '')
                        book.book_metadata.publication_year = external_metadata.get('publication_year')
                        book.book_metadata.page_count = external_metadata.get('page_count')
                        book.book_metadata.isbn = external_metadata.get('isbn', '')
                        book.book_metadata.language = external_metadata.get('language', 'en')
                        book.book_metadata.subjects = external_metadata.get('subjects', [])
                        book.book_metadata.rating = external_metadata.get('rating')
                        book.book_metadata.rating_count = external_metadata.get('rating_count')
                        book.book_metadata.last_api_update = datetime.utcnow()
                    
                    book.book_metadata.external_cover_url = ""  # No external URLs, only local covers
                    
                    # If we downloaded a cover, update the book record
                    if external_metadata.get('local_cover_path'):
                        book.cover_path = external_metadata['local_cover_path']
                        print(f"DEBUG: Updated cover path for {book.title}: {book.cover_path}")
                    
                    db.commit()
                    print(f"DEBUG: Updated metadata for {book.title}")
            
            # Format book data for frontend
            book_data = {
                'id': book.id,
                'title': book.title,
                'subtitle': None,  # Not implemented yet
                'author': {
                    'name': book.author.name,
                    'id': book.author.id
                },
                'series': None,  # Not implemented yet
                'series_order': None,  # Not implemented yet
                'cover_path': book.cover_path,
                'cover_url': None,  # Will be set below based on cover existence
                'is_read': False,  # Not implemented yet
                'reading_progress': 0,  # Not implemented yet
                'file_format': book.file_format.upper(),
                'file_size': book.file_size,
                'publication_year': book.book_metadata.publication_year,
                'publisher': book.book_metadata.publisher,
                'language': book.book_metadata.language,
                'page_count': book.book_metadata.page_count,
                'description': render_html_text(book.book_metadata.description),
                'date_added': book.created_at.isoformat() + "Z",
                'date_read': None,  # Not implemented yet
                'subjects': book.book_metadata.subjects,
                'isbn': book.book_metadata.isbn,
                'openlibrary_id': None,  # Not implemented yet
                'rating': book.book_metadata.rating,
                'rating_count': book.book_metadata.rating_count
            }
            
            # Convert absolute cover_path to relative URL for frontend
            if book.cover_path:
                # Remove the absolute path prefix and convert to relative URL
                library_path_str = str(Path(LIBRARY_PATH).resolve())
                relative_path = book.cover_path.replace(library_path_str, '').replace('\\', '/')
                book_data['cover_url'] = relative_path
            else:
                book_data['cover_url'] = None
            
            result.append(book_data)
            print(f"DEBUG: Added book {book.title} to result")
        
        print(f"DEBUG: Returning {len(result)} books")
        return result
        
    except Exception as e:
        print(f"DEBUG: Error in scan_library_from_database: {e}")
        import traceback
        traceback.print_exc()
        raise

@app.get("/")
async def root():
    return {"message": "BookHub API is running!", "status": "success"}

@app.get("/health")
async def health_check():
    return {"status": "healthy", "service": "BookHub API"}

@app.post("/api/upload")
async def upload_book(file: UploadFile = File(...), db: Session = Depends(get_db)):
    """Upload a new book to the library"""
    return process_uploaded_book(file, db)

@app.get("/api/books")
async def get_books(
    page: int = Query(1, ge=1),
    per_page: int = Query(10, ge=1, le=100),
    search: str = None,
    format_filter: str = None,
    year_filter: str = None,
    author_filter: str = None,
    sort_by: str = "title",
    sort_order: str = "asc"
):
    """Get all books with pagination, filtering, and sorting"""
    try:
        # TEMPORARY: Bypass dependency injection to debug the issue
        from database import SessionLocal
        db = SessionLocal()
        
        try:
            books = scan_library_from_database(db)
            
            # Apply search filter
            if search:
                search_lower = search.lower()
                books = [book for book in books if 
                        search_lower in book['title'].lower() or 
                        search_lower in book['author']['name'].lower()]
            
            # Apply format filter
            if format_filter:
                books = [book for book in books if book['file_format'].lower() == format_filter.lower()]
            
            # Apply year filter
            if year_filter:
                try:
                    year = int(year_filter)
                    books = [book for book in books if book.get('publication_year') == year]
                except ValueError:
                    pass
            
            # Apply author filter
            if author_filter:
                books = [book for book in books if author_filter.lower() in book['author']['name'].lower()]
            
            # Apply sorting
            reverse_sort = sort_order.lower() == 'desc'
            if sort_by == 'title':
                books.sort(key=lambda x: x['title'].lower(), reverse=reverse_sort)
            elif sort_by == 'author':
                books.sort(key=lambda x: x['author']['name'].lower(), reverse=reverse_sort)
            elif sort_by == 'date_added':
                books.sort(key=lambda x: x['date_added'], reverse=reverse_sort)
            elif sort_by == 'publication_year':
                books.sort(key=lambda x: x.get('publication_year', 0) or 0, reverse=reverse_sort)
            
            # Apply pagination
            total = len(books)
            start_idx = (page - 1) * per_page
            end_idx = start_idx + per_page
            paginated_books = books[start_idx:end_idx]
            
            return {
                "books": paginated_books,
                "total": total,
                "page": page,
                "per_page": per_page,
                "total_pages": (total + per_page - 1) // per_page
            }
        finally:
            db.close()
            
    except Exception as e:
        print(f"Error in get_books endpoint: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")

@app.get("/api/books/{book_id}")
async def get_book(book_id: int, db: Session = Depends(get_db)):
    """Get a specific book by ID"""
    from urllib.parse import quote
    from pathlib import Path
    
    db_book = db.query(Book).filter(Book.id == book_id).first()
    
    if not db_book:
        raise HTTPException(status_code=404, detail="Book not found")
    
    # Convert to frontend format
    book_data = {
        "id": db_book.id,
        "title": db_book.title,
        "subtitle": None,
        "author": {"name": db_book.author.name},
        "series": None,
        "series_order": None,
        "cover_path": None,  # We'll use cover_url instead
        "cover_url": db_book.cover_path.replace(str(Path(LIBRARY_PATH).resolve()), '').replace('\\', '/') if db_book.cover_path else None,
        "is_read": False,
        "reading_progress": 0,
        "file_format": db_book.file_format,
        "file_size": db_book.file_size,
        "publication_year": db_book.book_metadata.publication_year,
        "publisher": db_book.book_metadata.publisher,
        "language": db_book.book_metadata.language,
        "page_count": db_book.book_metadata.page_count,
        "description": render_html_text(db_book.book_metadata.description),
        "date_added": db_book.created_at.isoformat() + "Z",
        "date_read": None,
        "subjects": db_book.book_metadata.subjects or [],
        "isbn": db_book.book_metadata.isbn,
        "openlibrary_id": None,
        "rating": db_book.book_metadata.rating,
        "rating_count": db_book.book_metadata.rating_count
    }
    
    return book_data

@app.get("/api/stats/overview")
async def get_stats(db: Session = Depends(get_db)):
    """Get library statistics"""
    total_books = db.query(Book).count()
    total_authors = db.query(Author).count()
    
    # Count formats
    formats = {}
    for book in db.query(Book).all():
        format_type = book.file_format
        formats[format_type] = formats.get(format_type, 0) + 1
    
    # Get recent additions
    recent_books = db.query(Book).order_by(Book.created_at.desc()).limit(5).all()
    recent_additions = []
    for book in recent_books:
        recent_additions.append({
            "id": book.id,
            "title": book.title,
            "author": {"name": book.author.name},
            "file_format": book.file_format,
            "date_added": book.created_at.isoformat() + "Z"
        })
    
    return {
        "total_books": total_books,
        "total_authors": total_authors,
        "total_series": 0,
        "total_genres": 0,
        "books_by_format": formats,
        "books_by_year": {},
        "recent_additions": recent_additions
    }

@app.post("/api/scan")
async def scan_library(db: Session = Depends(get_db)):
    """Scan the library and update metadata"""
    books = scan_library_from_database(db)
    return {"message": "Library scan completed", "books_found": len(books)}

@app.get("/api/authors")
async def get_authors(db: Session = Depends(get_db)):
    """Get all authors"""
    authors = db.query(Author).all()
    return [{"id": author.id, "name": author.name, "book_count": len(author.books)} for author in authors]

if __name__ == "__main__":
    print("Starting BookHub API server with hierarchical library...")
    print(f"Library path: {LIBRARY_PATH}")
    print("Server will be available at: http://localhost:8000")
    print("API docs will be available at: http://localhost:8000/docs")
    
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True
    )
