from sqlalchemy import create_engine, Column, Integer, String, Text, DateTime, Float, JSON, ForeignKey, UniqueConstraint
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
from datetime import datetime
import os
from pathlib import Path

# Database configuration - use absolute path to prevent working directory issues
current_dir = Path(__file__).parent
DATABASE_URL = f"sqlite:///{current_dir}/bookhub.db"
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# Database Models
class Author(Base):
    __tablename__ = "authors"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, index=True, nullable=False)
    folder_path = Column(String, unique=True, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    books = relationship("Book", back_populates="author")

class Book(Base):
    __tablename__ = "books"
    
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, nullable=False, index=True)
    author_id = Column(Integer, ForeignKey("authors.id"), nullable=False)
    folder_path = Column(String, unique=True, nullable=False)
    file_path = Column(String, unique=True, nullable=False)
    cover_path = Column(String)
    file_format = Column(String, nullable=False)
    file_size = Column(Integer, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    author = relationship("Author", back_populates="books")
    book_metadata = relationship("BookMetadata", back_populates="book", uselist=False)

class BookMetadata(Base):
    __tablename__ = "book_metadata"
    
    id = Column(Integer, primary_key=True, index=True)
    book_id = Column(Integer, ForeignKey("books.id"), nullable=False, unique=True)
    description = Column(Text)
    publisher = Column(String)
    publication_year = Column(Integer)
    page_count = Column(Integer)
    isbn = Column(String)
    language = Column(String, default="en")
    subjects = Column(JSON)
    external_cover_url = Column(String)
    rating = Column(Float)
    rating_count = Column(Integer)
    last_api_update = Column(DateTime)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    book = relationship("Book", back_populates="book_metadata")

class APICache(Base):
    __tablename__ = "api_cache"
    
    id = Column(Integer, primary_key=True, index=True)
    search_key = Column(String, unique=True, nullable=False, index=True)
    cached_metadata = Column(JSON, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    expires_at = Column(DateTime, nullable=False)

# Database functions
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def init_db():
    """Initialize the database with all tables"""
    Base.metadata.create_all(bind=engine)

def create_tables():
    """Create all tables if they don't exist"""
    init_db()
    print("Database tables created successfully!")

if __name__ == "__main__":
    # Only create tables when explicitly called, not when imported
    pass
