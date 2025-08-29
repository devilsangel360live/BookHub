from pydantic_settings import BaseSettings
from typing import Optional
import os

class Settings(BaseSettings):
    # Database
    database_url: str = "postgresql://user:password@localhost/bookhub"
    database_url_test: str = "postgresql://user:password@localhost/bookhub_test"
    
    # File Storage
    library_path: str = "./library"
    covers_path: str = "./covers"
    max_file_size: int = 100 * 1024 * 1024  # 100MB
    
    # API Settings
    api_prefix: str = "/api/v1"
    title: str = "BookHub API"
    version: str = "1.0.0"
    
    # Security
    secret_key: str = "your-secret-key-here"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    
    # External APIs
    open_library_api: str = "https://openlibrary.org/api"
    google_books_api: str = "https://www.googleapis.com/books/v1"
    
    # File Processing
    supported_formats: list = [".epub", ".pdf", ".mobi", ".azw3"]
    batch_size: int = 100
    
    # UI Settings
    books_per_page: int = 24
    max_cover_size: int = 500
    
    class Config:
        env_file = ".env"
        case_sensitive = False

settings = Settings()
