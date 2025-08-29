from sqlalchemy import Column, Integer, String, Text, DateTime, Boolean, ForeignKey, Float, Index
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from database import Base
import uuid

class Author(Base):
    __tablename__ = "authors"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False, index=True)
    biography = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    books = relationship("Book", back_populates="author")
    
    __table_args__ = (
        Index('idx_author_name', 'name'),
    )

class Series(Base):
    __tablename__ = "series"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False, index=True)
    description = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    books = relationship("Book", back_populates="series")
    
    __table_args__ = (
        Index('idx_series_name', 'name'),
    )

class Genre(Base):
    __tablename__ = "genres"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False, unique=True, index=True)
    description = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    books = relationship("Book", back_populates="genre")
    
    __table_args__ = (
        Index('idx_genre_name', 'name'),
    )

class Book(Base):
    __tablename__ = "books"
    
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(500), nullable=False, index=True)
    subtitle = Column(String(500), nullable=True)
    file_path = Column(String(1000), nullable=False, unique=True, index=True)
    file_name = Column(String(255), nullable=False)
    file_size = Column(Integer, nullable=False)
    file_format = Column(String(10), nullable=False, index=True)
    
    # Metadata
    isbn = Column(String(20), nullable=True, index=True)
    publication_year = Column(Integer, nullable=True, index=True)
    publisher = Column(String(255), nullable=True)
    language = Column(String(10), nullable=True, default='en')
    page_count = Column(Integer, nullable=True)
    
    # Cover and content
    cover_path = Column(String(1000), nullable=True)
    cover_url = Column(String(1000), nullable=True)
    description = Column(Text, nullable=True)
    
    # Reading state
    is_read = Column(Boolean, default=False, index=True)
    reading_progress = Column(Float, default=0.0)  # 0.0 to 1.0
    date_added = Column(DateTime(timezone=True), server_default=func.now(), index=True)
    date_read = Column(DateTime(timezone=True), nullable=True)
    
    # Foreign keys
    author_id = Column(Integer, ForeignKey("authors.id"), nullable=True, index=True)
    series_id = Column(Integer, ForeignKey("series.id"), nullable=True, index=True)
    series_order = Column(Integer, nullable=True)
    genre_id = Column(Integer, ForeignKey("genres.id"), nullable=True, index=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    author = relationship("Author", back_populates="books")
    series = relationship("Series", back_populates="books")
    genre = relationship("Genre", back_populates="books")
    
    __table_args__ = (
        Index('idx_book_title', 'title'),
        Index('idx_book_author', 'author_id'),
        Index('idx_book_series', 'series_id'),
        Index('idx_book_genre', 'genre_id'),
        Index('idx_book_format', 'file_format'),
        Index('idx_book_year', 'publication_year'),
        Index('idx_book_read', 'is_read'),
        Index('idx_book_date_added', 'date_added'),
    )

class BookTag(Base):
    __tablename__ = "book_tags"
    
    id = Column(Integer, primary_key=True, index=True)
    book_id = Column(Integer, ForeignKey("books.id"), nullable=False, index=True)
    tag_name = Column(String(100), nullable=False, index=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    __table_args__ = (
        Index('idx_book_tag_book', 'book_id'),
        Index('idx_book_tag_name', 'tag_name'),
    )
