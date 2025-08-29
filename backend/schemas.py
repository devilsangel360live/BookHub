from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime

# Base schemas
class AuthorBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    biography: Optional[str] = None

class AuthorCreate(AuthorBase):
    pass

class Author(AuthorBase):
    id: int
    created_at: datetime
    updated_at: Optional[datetime] = None
    
    class Config:
        from_attributes = True

class SeriesBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None

class SeriesCreate(SeriesBase):
    pass

class Series(SeriesBase):
    id: int
    created_at: datetime
    updated_at: Optional[datetime] = None
    
    class Config:
        from_attributes = True

class GenreBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = None

class GenreCreate(GenreBase):
    pass

class Genre(GenreBase):
    id: int
    created_at: datetime
    
    class Config:
        from_attributes = True

class BookBase(BaseModel):
    title: str = Field(..., min_length=1, max_length=500)
    subtitle: Optional[str] = None
    isbn: Optional[str] = None
    publication_year: Optional[int] = Field(None, ge=1800, le=2030)
    publisher: Optional[str] = None
    language: str = Field(default='en', min_length=2, max_length=2)
    page_count: Optional[int] = Field(None, ge=1)
    description: Optional[str] = None

class BookCreate(BookBase):
    file_path: str
    file_name: str
    file_size: int = Field(..., ge=1)
    file_format: str = Field(..., min_length=1, max_length=10)
    author_id: Optional[int] = None
    series_id: Optional[int] = None
    series_order: Optional[int] = None
    genre_id: Optional[int] = None

class BookUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=1, max_length=500)
    subtitle: Optional[str] = None
    isbn: Optional[str] = None
    publication_year: Optional[int] = Field(None, ge=1800, le=2030)
    publisher: Optional[str] = None
    language: Optional[str] = Field(None, min_length=2, max_length=2)
    page_count: Optional[int] = Field(None, ge=1)
    description: Optional[str] = None
    author_id: Optional[int] = None
    series_id: Optional[int] = None
    series_order: Optional[int] = None
    genre_id: Optional[int] = None
    is_read: Optional[bool] = None
    reading_progress: Optional[float] = Field(None, ge=0.0, le=1.0)

class Book(BookBase):
    id: int
    file_path: str
    file_name: str
    file_size: int
    file_format: str
    cover_path: Optional[str] = None
    cover_url: Optional[str] = None
    is_read: bool = False
    reading_progress: float = 0.0
    date_added: datetime
    date_read: Optional[datetime] = None
    author_id: Optional[int] = None
    series_id: Optional[int] = None
    series_order: Optional[int] = None
    genre_id: Optional[int] = None
    created_at: datetime
    updated_at: Optional[datetime] = None
    
    # Relationships
    author: Optional[Author] = None
    series: Optional[Series] = None
    genre: Optional[Genre] = None
    
    class Config:
        from_attributes = True

# Response schemas
class BookListResponse(BaseModel):
    books: List[Book]
    total: int
    page: int
    per_page: int
    total_pages: int

class LibraryStatsResponse(BaseModel):
    total_books: int
    total_authors: int
    total_series: int
    total_genres: int
    books_by_format: dict
    books_by_year: dict
    recent_additions: List[Book]

class ScanResponse(BaseModel):
    success: bool
    message: str
    stats: Optional[dict] = None
    error: Optional[str] = None

# Search and filter schemas
class BookFilter(BaseModel):
    title: Optional[str] = None
    author: Optional[str] = None
    series: Optional[str] = None
    genre: Optional[str] = None
    format: Optional[str] = None
    year_from: Optional[int] = Field(None, ge=1800, le=2030)
    year_to: Optional[int] = Field(None, ge=1800, le=2030)
    is_read: Optional[bool] = None
    language: Optional[str] = None

class BookSort(BaseModel):
    field: str = Field(default="title", regex="^(title|author|date_added|publication_year|file_size)$")
    order: str = Field(default="asc", regex="^(asc|desc)$")

class PaginationParams(BaseModel):
    page: int = Field(default=1, ge=1)
    per_page: int = Field(default=24, ge=1, le=100)

# API Response wrapper
class APIResponse(BaseModel):
    success: bool
    message: str
    data: Optional[dict] = None
    error: Optional[str] = None
