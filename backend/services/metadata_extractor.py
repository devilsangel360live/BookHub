import os
import hashlib
from typing import Dict, Optional, Tuple
from pathlib import Path
import PyPDF2
import ebooklib
from ebooklib import epub
from PIL import Image
import io
import requests
from config import settings
import logging

logger = logging.getLogger(__name__)

class MetadataExtractor:
    """Extract metadata from various book formats"""
    
    def __init__(self):
        self.supported_formats = settings.supported_formats
        
    def extract_metadata(self, file_path: str) -> Dict:
        """Extract metadata from book file"""
        try:
            file_path = Path(file_path)
            file_format = file_path.suffix.lower()
            
            if file_format not in self.supported_formats:
                raise ValueError(f"Unsupported format: {file_format}")
            
            # Basic file info
            metadata = {
                'file_path': str(file_path),
                'file_name': file_path.name,
                'file_size': file_path.stat().st_size,
                'file_format': file_format,
                'title': file_path.stem,  # Default to filename
                'author': None,
                'series': None,
                'series_order': None,
                'genre': None,
                'isbn': None,
                'publication_year': None,
                'publisher': None,
                'language': 'en',
                'page_count': None,
                'description': None,
                'cover_path': None,
                'cover_url': None
            }
            
            # Extract format-specific metadata
            if file_format == '.epub':
                metadata.update(self._extract_epub_metadata(file_path))
            elif file_format == '.pdf':
                metadata.update(self._extract_pdf_metadata(file_path))
            elif file_format in ['.mobi', '.azw3']:
                metadata.update(self._extract_mobi_metadata(file_path))
            
            # Extract cover image
            cover_data = self._extract_cover(file_path, file_format)
            if cover_data:
                metadata['cover_path'] = cover_data['cover_path']
                metadata['cover_url'] = cover_data['cover_url']
            
            # Fallback to external API if metadata is incomplete
            if not metadata.get('author') or not metadata.get('title'):
                external_metadata = self._fetch_external_metadata(metadata)
                if external_metadata:
                    metadata.update(external_metadata)
            
            return metadata
            
        except Exception as e:
            logger.error(f"Error extracting metadata from {file_path}: {str(e)}")
            return {
                'file_path': str(file_path),
                'file_name': Path(file_path).name,
                'file_size': Path(file_path).stat().st_size if Path(file_path).exists() else 0,
                'file_format': Path(file_path).suffix.lower(),
                'title': Path(file_path).stem,
                'error': str(e)
            }
    
    def _extract_epub_metadata(self, file_path: Path) -> Dict:
        """Extract metadata from EPUB files"""
        try:
            book = epub.read_epub(file_path)
            
            metadata = {}
            
            # Extract Dublin Core metadata
            dc_metadata = book.get_metadata('DC', 'title')
            if dc_metadata:
                metadata['title'] = dc_metadata[0][0]
            
            dc_creator = book.get_metadata('DC', 'creator')
            if dc_creator:
                metadata['author'] = dc_creator[0][0]
            
            dc_identifier = book.get_metadata('DC', 'identifier')
            if dc_identifier:
                for identifier in dc_identifier:
                    if 'isbn' in identifier[1].lower():
                        metadata['isbn'] = identifier[0]
            
            dc_date = book.get_metadata('DC', 'date')
            if dc_date:
                try:
                    year = int(dc_date[0][0][:4])
                    if 1800 <= year <= 2030:
                        metadata['publication_year'] = year
                except (ValueError, IndexError):
                    pass
            
            dc_publisher = book.get_metadata('DC', 'publisher')
            if dc_publisher:
                metadata['publisher'] = dc_publisher[0][0]
            
            dc_language = book.get_metadata('DC', 'language')
            if dc_language:
                metadata['language'] = dc_language[0][0][:2]
            
            dc_description = book.get_metadata('DC', 'description')
            if dc_description:
                metadata['description'] = dc_description[0][0]
            
            # Extract cover
            cover_item = book.get_item_by_id('cover')
            if cover_item:
                metadata['cover_path'] = self._save_cover(cover_item.get_content(), file_path, 'epub')
            
            return metadata
            
        except Exception as e:
            logger.error(f"Error extracting EPUB metadata: {str(e)}")
            return {}
    
    def _extract_pdf_metadata(self, file_path: Path) -> Dict:
        """Extract metadata from PDF files"""
        try:
            metadata = {}
            
            with open(file_path, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)
                
                # Extract document info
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
                
                # Page count
                metadata['page_count'] = len(pdf_reader.pages)
                
                # Try to extract cover from first page
                if len(pdf_reader.pages) > 0:
                    first_page = pdf_reader.pages[0]
                    # Note: PDF cover extraction is complex and would need additional libraries
                    # For now, we'll skip it and rely on external APIs
            
            return metadata
            
        except Exception as e:
            logger.error(f"Error extracting PDF metadata: {str(e)}")
            return {}
    
    def _extract_mobi_metadata(self, file_path: Path) -> Dict:
        """Extract metadata from MOBI/AZW3 files"""
        # MOBI/AZW3 parsing is complex and requires specialized libraries
        # For Phase 1, we'll return basic info and rely on external APIs
        return {}
    
    def _extract_cover(self, file_path: Path, file_format: str) -> Optional[Dict]:
        """Extract cover image from book file"""
        try:
            if file_format == '.epub':
                return self._extract_epub_cover(file_path)
            elif file_format == '.pdf':
                return self._extract_pdf_cover(file_path)
            # Add other format cover extraction methods as needed
            
        except Exception as e:
            logger.error(f"Error extracting cover: {str(e)}")
            return None
    
    def _extract_epub_cover(self, file_path: Path) -> Optional[Dict]:
        """Extract cover from EPUB file"""
        try:
            book = epub.read_epub(file_path)
            
            # Look for cover in manifest
            for item in book.get_items():
                if 'cover' in item.id.lower() or 'cover' in item.file_name.lower():
                    cover_data = item.get_content()
                    cover_path = self._save_cover(cover_data, file_path, 'epub')
                    return {'cover_path': cover_path, 'cover_url': None}
            
            return None
            
        except Exception as e:
            logger.error(f"Error extracting EPUB cover: {str(e)}")
            return None
    
    def _extract_pdf_cover(self, file_path: Path) -> Optional[Dict]:
        """Extract cover from PDF file (first page as image)"""
        # This would require converting PDF pages to images
        # For Phase 1, we'll skip this and rely on external APIs
        return None
    
    def _save_cover(self, cover_data: bytes, book_path: Path, format_type: str) -> str:
        """Save cover image to disk"""
        try:
            # Create covers directory if it doesn't exist
            covers_dir = Path(settings.covers_path)
            covers_dir.mkdir(exist_ok=True)
            
            # Generate unique filename
            book_hash = hashlib.md5(str(book_path).encode()).hexdigest()
            cover_filename = f"{book_hash}_cover.jpg"
            cover_path = covers_dir / cover_filename
            
            # Convert and save image
            image = Image.open(io.BytesIO(cover_data))
            
            # Resize if too large
            max_size = settings.max_cover_size
            if max(image.size) > max_size:
                image.thumbnail((max_size, max_size), Image.Resampling.LANCZOS)
            
            # Convert to RGB if necessary and save as JPEG
            if image.mode in ('RGBA', 'LA', 'P'):
                image = image.convert('RGB')
            
            image.save(cover_path, 'JPEG', quality=85)
            
            return str(cover_path)
            
        except Exception as e:
            logger.error(f"Error saving cover: {str(e)}")
            return None
    
    def _fetch_external_metadata(self, metadata: Dict) -> Optional[Dict]:
        """Fetch metadata from external APIs as fallback"""
        try:
            # Try Open Library API first
            if metadata.get('title'):
                openlib_data = self._fetch_openlibrary_metadata(metadata['title'])
                if openlib_data:
                    return openlib_data
            
            # Try Google Books API as backup
            if metadata.get('title'):
                google_data = self._fetch_google_metadata(metadata['title'])
                if google_data:
                    return google_data
            
            return None
            
        except Exception as e:
            logger.error(f"Error fetching external metadata: {str(e)}")
            return None
    
    def _fetch_openlibrary_metadata(self, title: str) -> Optional[Dict]:
        """Fetch metadata from Open Library API"""
        try:
            url = f"{settings.open_library_api}/books"
            params = {
                'bibkeys': f'ISBN:{title}',
                'format': 'json',
                'jscmd': 'data'
            }
            
            response = requests.get(url, params=params, timeout=10)
            if response.status_code == 200:
                data = response.json()
                if data:
                    book_data = list(data.values())[0]
                    
                    return {
                        'title': book_data.get('title', title),
                        'author': book_data.get('authors', [{}])[0].get('name') if book_data.get('authors') else None,
                        'publication_year': book_data.get('publish_date', '')[:4] if book_data.get('publish_date') else None,
                        'publisher': book_data.get('publishers', [{}])[0].get('name') if book_data.get('publishers') else None,
                        'cover_url': book_data.get('cover', {}).get('large') if book_data.get('cover') else None,
                        'description': book_data.get('description', {}).get('value') if book_data.get('description') else None
                    }
            
            return None
            
        except Exception as e:
            logger.error(f"Error fetching Open Library metadata: {str(e)}")
            return None
    
    def _fetch_google_metadata(self, title: str) -> Optional[Dict]:
        """Fetch metadata from Google Books API"""
        # Implementation would require Google Books API key
        # For Phase 1, we'll skip this and focus on Open Library
        return None
