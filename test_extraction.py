#!/usr/bin/env python3
"""Test script to debug extraction"""
import asyncio
import sys
sys.path.insert(0, 'backend')

from extraction_service import ExtractionService
from database import SessionLocal
from models import Book, Character
import os
from dotenv import load_dotenv

load_dotenv()

async def main():
    # Simple test text
    test_text = """
Chapter 1

Sherlock Holmes sat in his armchair, deep in thought. His friend Dr. Watson entered the room.

"Good morning, Holmes," said Watson cheerfully.

"Watson, my dear fellow," Holmes replied, "I have been pondering this case all night."
    """
    
    db = SessionLocal()
    
    # Create test book
    book = Book(title="Test Book")
    db.add(book)
    db.commit()
    db.refresh(book)
    
    print(f"Created book: {book.id}")
    
    # Test extraction
    service = ExtractionService(api_key=os.getenv("ANTHROPIC_API_KEY"))
    
    try:
        result = await service.process_book(
            db,
            str(book.id),
            test_text,
            ["Sherlock Holmes", "Dr. Watson"]
        )
        print(f"Success! Result: {result}")
    except Exception as e:
        import traceback
        print(f"ERROR: {e}")
        traceback.print_exc()
    
    db.close()

if __name__ == "__main__":
    asyncio.run(main())
