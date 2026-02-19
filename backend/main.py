from fastapi import FastAPI, Depends, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from typing import List, Optional
import os
from dotenv import load_dotenv
import uuid

from database import engine, get_db, Base
from models import Book, Chapter, Character, CharacterProfile, CharacterPortrait, Session as ConversationSession, Message, SpeakerType
from schemas import (
    BookCreate, ExtractionProgress, CharacterResponse,
    ProfileResponse, ConversationCreate, UserMessageCreate
)
from extraction_service import ExtractionService
from image_service import ImageGenerationService
from voice_service import VoiceService
from conversation_service import ConversationService

load_dotenv()

# Create tables
Base.metadata.create_all(bind=engine)

app = FastAPI(title="Character Conversation App API")

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Services
extraction_service = ExtractionService(api_key=os.getenv("ANTHROPIC_API_KEY"))
image_service = ImageGenerationService(api_token=os.getenv("REPLICATE_API_TOKEN"))
voice_service = VoiceService(api_key=os.getenv("ELEVENLABS_API_KEY"))
conversation_service = ConversationService(api_key=os.getenv("ANTHROPIC_API_KEY"))

# In-memory progress tracking (replace with Redis for production)
extraction_jobs = {}

@app.get("/")
async def root():
    return {
        "message": "Character Conversation App API",
        "version": "1.0.0",
        "status": "running"
    }

@app.post("/books", response_model=dict)
async def create_book(
    book_data: BookCreate,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    """
    Create a new book and start character extraction process.
    """
    # Create book record
    book = Book(title=book_data.title)
    db.add(book)
    db.commit()
    db.refresh(book)
    
    book_id = str(book.id)
    
    # Initialize progress tracking
    extraction_jobs[book_id] = {
        "status": "processing",
        "total_chapters": 0,
        "processed_chapters": 0,
        "current_chapter": None,
        "current_character": None
    }
    
    # Start extraction in background
    async def process_callback(processed, total, chapter_num, char_name):
        extraction_jobs[book_id]["processed_chapters"] = processed
        extraction_jobs[book_id]["total_chapters"] = total
        extraction_jobs[book_id]["current_chapter"] = chapter_num
        extraction_jobs[book_id]["current_character"] = char_name
    
    async def run_extraction():
        try:
            await extraction_service.process_book(
                db,
                book_id,
                book_data.full_text,
                book_data.character_names,
                progress_callback=process_callback
            )
            extraction_jobs[book_id]["status"] = "completed"
        except Exception as e:
            import traceback
            error_msg = f"{str(e)}\n{traceback.format_exc()}"
            print(f"Extraction failed for book {book_id}: {error_msg}")
            extraction_jobs[book_id]["status"] = "failed"
            extraction_jobs[book_id]["error"] = error_msg
    
    background_tasks.add_task(run_extraction)
    
    return {
        "book_id": book_id,
        "title": book.title,
        "status": "extraction_started"
    }

@app.get("/books/{book_id}/progress", response_model=ExtractionProgress)
async def get_extraction_progress(book_id: str, db: Session = Depends(get_db)):
    """
    Get the current progress of character extraction for a book.
    """
    book = db.query(Book).filter(Book.id == book_id).first()
    if not book:
        raise HTTPException(status_code=404, detail="Book not found")
    
    progress = extraction_jobs.get(book_id, {
        "status": "unknown",
        "total_chapters": 0,
        "processed_chapters": 0,
        "current_chapter": None
    })
    
    characters = db.query(Character).filter(Character.book_id == book_id).all()
    
    return ExtractionProgress(
        book_id=uuid.UUID(book_id),
        total_chapters=progress.get("total_chapters", 0),
        processed_chapters=progress.get("processed_chapters", 0),
        current_chapter=progress.get("current_chapter"),
        status=progress.get("status", "unknown"),
        characters=[CharacterResponse.model_validate(c) for c in characters],
        error=progress.get("error")
    )

@app.get("/books", response_model=List[dict])
async def list_books(db: Session = Depends(get_db)):
    """List all books."""
    books = db.query(Book).all()
    return [{"id": str(b.id), "title": b.title, "created_at": b.created_at} for b in books]

@app.get("/books/{book_id}/characters", response_model=List[CharacterResponse])
async def get_book_characters(book_id: str, db: Session = Depends(get_db)):
    """Get all characters from a book."""
    characters = db.query(Character).filter(Character.book_id == book_id).all()
    return [CharacterResponse.model_validate(c) for c in characters]

@app.get("/characters/{character_id}/profiles", response_model=List[ProfileResponse])
async def get_character_profiles(character_id: str, db: Session = Depends(get_db)):
    """Get all chapter profiles for a character."""
    profiles = db.query(CharacterProfile).filter(
        CharacterProfile.character_id == character_id
    ).order_by(CharacterProfile.chapter_number).all()
    return [ProfileResponse.model_validate(p) for p in profiles]

@app.get("/characters/{character_id}/profile/{chapter_number}", response_model=ProfileResponse)
async def get_character_profile_at_chapter(
    character_id: str,
    chapter_number: int,
    db: Session = Depends(get_db)
):
    """Get a character's profile at a specific chapter."""
    profile = db.query(CharacterProfile).filter(
        CharacterProfile.character_id == character_id,
        CharacterProfile.chapter_number == chapter_number
    ).first()
    
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found")
    
    return ProfileResponse.model_validate(profile)

@app.post("/characters/{character_id}/portrait")
async def generate_character_portrait(
    character_id: str,
    expression: str = "neutral",
    db: Session = Depends(get_db)
):
    """Generate a portrait for a character with the specified expression."""
    try:
        image_url = image_service.generate_character_portrait(
            db, character_id, expression
        )
        return {
            "character_id": character_id,
            "expression": expression,
            "image_url": image_url
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/characters/{character_id}/portraits")
async def get_character_portraits(
    character_id: str,
    db: Session = Depends(get_db)
):
    """Get all portraits for a character."""
    portraits = db.query(CharacterPortrait).filter(
        CharacterPortrait.character_id == character_id
    ).all()
    return [
        {
            "id": str(p.id),
            "expression": p.expression,
            "image_url": p.image_path,
            "prompt": p.generation_prompt
        }
        for p in portraits
    ]

@app.post("/characters/{character_id}/voice")
async def create_character_voice(
    character_id: str,
    voice_description: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """Create or assign a voice for a character."""
    try:
        voice_id = voice_service.create_character_voice(
            db, character_id, voice_description
        )
        character = db.query(Character).filter(Character.id == character_id).first()
        return {
            "character_id": character_id,
            "character_name": character.name,
            "voice_id": voice_id,
            "voice_description": character.voice_description
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/characters/{character_id}/voice/test")
async def test_character_voice(
    character_id: str,
    test_text: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """Generate a test audio sample for a character's voice."""
    from fastapi.responses import Response
    try:
        audio_bytes = voice_service.test_voice(db, character_id, test_text)
        return Response(
            content=audio_bytes,
            media_type="audio/mpeg",
            headers={
                "Content-Disposition": f"attachment; filename=test_voice.mp3"
            }
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/characters/{character_id}/speak")
async def character_speak(
    character_id: str,
    text: str,
    db: Session = Depends(get_db)
):
    """Generate speech audio for character dialogue."""
    from fastapi.responses import Response
    try:
        audio_bytes = voice_service.generate_speech(db, character_id, text)
        return Response(
            content=audio_bytes,
            media_type="audio/mpeg",
            headers={
                "Content-Disposition": f"attachment; filename=speech.mp3"
            }
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# ============================================================================
# CONVERSATION ENDPOINTS
# ============================================================================

@app.post("/conversations")
async def create_conversation(
    conversation: ConversationCreate,
    db: Session = Depends(get_db)
):
    """Create a new conversation session."""
    try:
        session_id = conversation_service.create_session(
            db, 
            conversation.book_id, 
            conversation.scenario, 
            conversation.character_ids, 
            conversation.max_chapter
        )
        return {
            "session_id": session_id,
            "book_id": conversation.book_id,
            "scenario": conversation.scenario,
            "character_ids": conversation.character_ids,
            "max_chapter": conversation.max_chapter
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/conversations")
async def list_conversations(db: Session = Depends(get_db)):
    """List all conversation sessions."""
    sessions = db.query(ConversationSession).order_by(ConversationSession.created_at.desc()).all()
    
    result = []
    for session in sessions:
        message_count = db.query(Message).filter(Message.session_id == session.id).count()
        result.append({
            "id": str(session.id),
            "book_id": str(session.book_id),
            "created_at": session.created_at.isoformat() if session.created_at else None,
            "message_count": message_count
        })
    
    return result

@app.get("/conversations/{session_id}")
async def get_conversation(
    session_id: str,
    db: Session = Depends(get_db)
):
    """Get conversation session details and message history."""
    session = db.query(ConversationSession).filter(ConversationSession.id == session_id).first()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    messages = db.query(Message).filter(
        Message.session_id == session_id
    ).order_by(Message.sequence_number).all()
    
    # Get character IDs from the session state
    character_ids = session.state.get("character_ids", []) if session.state else []
    
    return {
        "id": str(session.id),
        "book_id": str(session.book_id),
        "scenario": session.scenario_description,
        "max_chapter": session.max_chapter,
        "character_ids": character_ids,
        "state": session.state,
        "messages": [
            {
                "id": str(m.id),
                "role": "narrator" if m.speaker_type == SpeakerType.NARRATOR else (
                    "user" if m.speaker_type == SpeakerType.USER else "character"
                ),
                "character_id": str(m.speaker_id) if m.speaker_id else None,
                "content": m.content,
                "emotion": m.emotion,
                "sequence": m.sequence_number,
                "timestamp": m.created_at.isoformat() if m.created_at else None
            }
            for m in messages
        ],
        "created_at": session.created_at.isoformat() if session.created_at else None
    }

@app.post("/conversations/{session_id}/messages")
async def send_user_message(
    session_id: str,
    user_message: UserMessageCreate,
    db: Session = Depends(get_db)
):
    """Send a user message and get the next turn(s) in the conversation."""
    try:
        # Add user message
        user_msg = conversation_service.add_message(
            db, session_id, SpeakerType.USER, user_message.message
        )
        
        # Get narrator's decision on what happens next
        decision = conversation_service.get_next_turn(db, session_id)
        
        # Execute the decision
        if decision["action"] == "narrator_speaks":
            conversation_service.add_message(
                db, session_id, SpeakerType.NARRATOR, decision["content"]
            )
        
        elif decision["action"] == "character_speaks":
            char_id = decision["character_id"]
            prompt_hint = decision.get("prompt_hint")
            
            # Generate character response
            char_response = conversation_service.generate_character_response(
                db, session_id, char_id, prompt_hint
            )
            
            # Add to conversation
            conversation_service.add_message(
                db, session_id, SpeakerType.CHARACTER, char_response, speaker_id=char_id
            )
        
        # Return full message history
        messages = db.query(Message).filter(
            Message.session_id == session_id
        ).order_by(Message.sequence_number).all()
        
        return {
            "messages": [
                {
                    "id": str(m.id),
                    "role": "narrator" if m.speaker_type == SpeakerType.NARRATOR else (
                        "user" if m.speaker_type == SpeakerType.USER else "character"
                    ),
                    "character_id": str(m.speaker_id) if m.speaker_id else None,
                    "content": m.content,
                    "emotion": m.emotion,
                    "timestamp": m.created_at.isoformat() if m.created_at else None
                }
                for m in messages
            ]
        }
    
    except Exception as e:
        import traceback
        raise HTTPException(status_code=500, detail=f"{str(e)}\n{traceback.format_exc()}")

@app.post("/conversations/{session_id}/continue")
async def continue_conversation(
    session_id: str,
    db: Session = Depends(get_db)
):
    """Have the narrator orchestrate the next turn without user input."""
    try:
        decision = conversation_service.get_next_turn(db, session_id)
        
        # Execute the decision
        if decision["action"] == "narrator_speaks":
            conversation_service.add_message(
                db, session_id, SpeakerType.NARRATOR, decision["content"]
            )
        
        elif decision["action"] == "character_speaks":
            char_id = decision["character_id"]
            prompt_hint = decision.get("prompt_hint")
            
            char_response = conversation_service.generate_character_response(
                db, session_id, char_id, prompt_hint
            )
            
            conversation_service.add_message(
                db, session_id, SpeakerType.CHARACTER, char_response, speaker_id=char_id
            )
        
        # Return full message history
        messages = db.query(Message).filter(
            Message.session_id == session_id
        ).order_by(Message.sequence_number).all()
        
        return {
            "messages": [
                {
                    "id": str(m.id),
                    "role": "narrator" if m.speaker_type == SpeakerType.NARRATOR else (
                        "user" if m.speaker_type == SpeakerType.USER else "character"
                    ),
                    "character_id": str(m.speaker_id) if m.speaker_id else None,
                    "content": m.content,
                    "emotion": m.emotion,
                    "timestamp": m.created_at.isoformat() if m.created_at else None
                }
                for m in messages
            ]
        }
    
    except Exception as e:
        import traceback
        raise HTTPException(status_code=500, detail=f"{str(e)}\n{traceback.format_exc()}")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
