from database import SessionLocal, Book, Author
from pathlib import Path
import os

def fix_database_paths():
    """Fix the database paths after migration"""
    print("🔧 Fixing database paths...")
    
    db = SessionLocal()
    try:
        # Update author paths
        authors = db.query(Author).all()
        for author in authors:
            old_path = author.folder_path
            new_path = str(Path(old_path).parent / "library" / Path(old_path).name)
            author.folder_path = new_path
            print(f"👥 Updated author path: {author.name} -> {new_path}")
        
        # Update book paths
        books = db.query(Book).all()
        for book in books:
            old_path = book.folder_path
            new_path = str(Path(old_path).parent / "library" / Path(old_path).name)
            book.folder_path = new_path
            
            # Update file path
            old_file_path = book.file_path
            new_file_path = str(Path(old_file_path).parent / "library" / Path(old_file_path).name)
            book.file_path = new_file_path
            
            # Update cover path
            if book.cover_path:
                old_cover_path = book.cover_path
                new_cover_path = str(Path(old_cover_path).parent / "library" / Path(old_cover_path).name)
                book.cover_path = new_cover_path
                print(f"📖 Updated book paths: {book.title} -> {new_path}")
        
        # Commit changes
        db.commit()
        print("✅ Database paths updated successfully!")
        
        # Verify the changes
        print("\n🔍 Verifying updated paths...")
        for book in db.query(Book).all():
            print(f"📚 {book.title} by {book.author.name}")
            print(f"   Folder: {book.folder_path}")
            print(f"   File: {book.file_path}")
            print(f"   Cover: {book.cover_path or 'None'}")
            print()
        
        return True
        
    except Exception as e:
        print(f"❌ Error fixing paths: {e}")
        db.rollback()
        return False
    
    finally:
        db.close()

if __name__ == "__main__":
    print("🚀 BookHub Path Fixer")
    print("=" * 50)
    
    if fix_database_paths():
        print("\n🎉 Paths fixed successfully!")
        print("💡 You can now restart your backend server.")
    else:
        print("\n❌ Failed to fix paths. Please check the error messages above.")
