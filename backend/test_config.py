import os
from pathlib import Path

# Test configuration for local development
BASE_DIR = Path(__file__).parent

# Use SQLite for testing instead of PostgreSQL
DATABASE_URL = "sqlite:///./test_bookhub.db"

# Library and covers paths
LIBRARY_PATH = str(BASE_DIR / "library")
COVERS_PATH = str(BASE_DIR / "covers")

# Security
SECRET_KEY = "test-secret-key-for-development-only"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

# API settings
API_V1_STR = "/api/v1"
PROJECT_NAME = "BookHub API"

# File processing
MAX_FILE_SIZE = 100 * 1024 * 1024  # 100MB
SUPPORTED_FORMATS = [".pdf", ".epub", ".mobi", ".azw3"]

# External APIs
OPEN_LIBRARY_API = "https://openlibrary.org/api/books"
GOOGLE_BOOKS_API = "https://www.googleapis.com/books/v1/volumes"

# Create directories if they don't exist
os.makedirs(LIBRARY_PATH, exist_ok=True)
os.makedirs(COVERS_PATH, exist_ok=True)
