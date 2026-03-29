from fastapi import FastAPI, Depends, HTTPException, BackgroundTasks, Body
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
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
from kokoro_voice_service import KokoroVoiceService, KOKORO_VOICES, KOKORO_PREFIX
from conversation_service import ConversationService

load_dotenv()

# Create tables
Base.metadata.create_all(bind=engine)

app = FastAPI(title="Character Conversation App API")

# Serve locally-saved portrait images
import os
from fastapi.responses import FileResponse
_portraits_dir = os.getenv("PORTRAITS_DIR", os.path.join(os.path.dirname(__file__), "portraits"))
os.makedirs(_portraits_dir, exist_ok=True)

_frontend_build = os.path.join(os.path.dirname(__file__), "frontend_build")

@app.get("/portraits/{filename}")
async def serve_portrait(filename: str):
    path = os.path.join(_portraits_dir, filename)
    if not os.path.isfile(path):
        raise HTTPException(status_code=404, detail="Portrait not found")
    return FileResponse(path)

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
kokoro_service = KokoroVoiceService()
conversation_service = ConversationService(api_key=os.getenv("ANTHROPIC_API_KEY"))

# Pre-load Kokoro TTS pipelines in the background so first speech request is fast
kokoro_service.warmup()

# In-memory progress tracking (replace with Redis for production)
extraction_jobs = {}

@app.get("/")
async def root():
    if os.path.isdir(_frontend_build):
        return FileResponse(os.path.join(_frontend_build, "index.html"))
    return {"message": "Character Conversation App API", "version": "1.0.0", "status": "running"}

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

            # Auto-generate portraits for each character × emotion after extraction
            characters_for_portraits = db.query(Character).filter(Character.book_id == book_id).all()
            emotions = ["neutral", "happy", "sad", "angry", "surprised"]
            total_portraits = len(characters_for_portraits) * len(emotions)

            extraction_jobs[book_id]["portrait_status"] = "generating"
            extraction_jobs[book_id]["portrait_total"] = total_portraits
            extraction_jobs[book_id]["portrait_completed"] = 0
            extraction_jobs[book_id]["portrait_current"] = None
            extraction_jobs[book_id]["portrait_errors"] = []

            for char in characters_for_portraits:
                for emotion in emotions:
                    extraction_jobs[book_id]["portrait_current"] = f"{char.name} — {emotion}"
                    try:
                        existing = db.query(CharacterPortrait).filter(
                            CharacterPortrait.character_id == char.id,
                            CharacterPortrait.expression == emotion
                        ).first()
                        if not existing:
                            image_service.generate_character_portrait(db, str(char.id), emotion)
                    except Exception as portrait_err:
                        err_msg = f"{char.name} / {emotion}: {str(portrait_err)[:120]}"
                        print(f"Portrait generation failed: {err_msg}")
                        extraction_jobs[book_id]["portrait_errors"].append(err_msg)
                    finally:
                        extraction_jobs[book_id]["portrait_completed"] += 1

            extraction_jobs[book_id]["portrait_status"] = "complete"
            extraction_jobs[book_id]["portrait_current"] = None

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

@app.get("/books/{book_id}", response_model=dict)
async def get_book(book_id: str, db: Session = Depends(get_db)):
    """Get a single book with extraction status, characters, and chapters."""
    book = db.query(Book).filter(Book.id == book_id).first()
    if not book:
        raise HTTPException(status_code=404, detail="Book not found")

    characters = db.query(Character).filter(Character.book_id == book_id).all()
    chapters = db.query(Chapter).filter(Chapter.book_id == book_id).order_by(Chapter.chapter_number).all()

    progress = extraction_jobs.get(book_id)
    if progress is None:
        chapter_count = len(chapters)
        if chapter_count > 0 and characters:
            profile_count = db.query(CharacterProfile).join(Character).filter(
                Character.book_id == book_id
            ).count()
            expected = chapter_count * len(characters)
            if profile_count >= expected and profile_count > 0:
                status = "complete"
                processed = chapter_count
            else:
                status = "processing"
                processed = profile_count // max(len(characters), 1)
        else:
            status = "unknown"
            chapter_count = 0
            processed = 0
        progress = {"status": status, "total_chapters": chapter_count, "processed_chapters": processed}

    return {
        "id": str(book.id),
        "title": book.title,
        "created_at": book.created_at,
        "status": progress.get("status", "unknown"),
        "total_chapters": progress.get("total_chapters", 0),
        "processed_chapters": progress.get("processed_chapters", 0),
        "portrait_status": progress.get("portrait_status"),
        "portrait_total": progress.get("portrait_total", 0),
        "portrait_completed": progress.get("portrait_completed", 0),
        "portrait_current": progress.get("portrait_current"),
        "portrait_errors": progress.get("portrait_errors", []),
        "characters": [
            {"id": str(c.id), "name": c.name, "base_description": c.base_description, "voice_id": c.voice_id}
            for c in characters
        ],
        "chapters": [
            {"id": str(ch.id), "chapter_number": ch.chapter_number, "title": ch.title}
            for ch in chapters
        ],
    }

@app.get("/books/{book_id}/chapters/{chapter_id}", response_model=dict)
async def get_chapter(book_id: str, chapter_id: str, db: Session = Depends(get_db)):
    """Get a chapter's text and each character's developments in that chapter."""
    chapter = db.query(Chapter).filter(
        Chapter.id == chapter_id,
        Chapter.book_id == book_id
    ).first()
    if not chapter:
        raise HTTPException(status_code=404, detail="Chapter not found")

    # Fetch character deltas for this chapter number
    profiles = (
        db.query(CharacterProfile, Character)
        .join(Character, CharacterProfile.character_id == Character.id)
        .filter(
            Character.book_id == book_id,
            CharacterProfile.chapter_number == chapter.chapter_number,
        )
        .all()
    )

    character_summaries = []
    for profile, character in profiles:
        delta = profile.chapter_delta or {}
        changes_summary = delta.get("changes_summary") if isinstance(delta, dict) else None
        if changes_summary:
            character_summaries.append({
                "character_id": str(character.id),
                "character_name": character.name,
                "changes_summary": changes_summary,
            })

    return {
        "id": str(chapter.id),
        "book_id": str(chapter.book_id),
        "chapter_number": chapter.chapter_number,
        "title": chapter.title,
        "text": chapter.text,
        "character_summaries": character_summaries,
    }

@app.delete("/books/{book_id}", response_model=dict)
async def delete_book(book_id: str, db: Session = Depends(get_db)):
    """Delete a book and all its associated data (chapters, characters, portraits, conversations)."""
    book = db.query(Book).filter(Book.id == book_id).first()
    if not book:
        raise HTTPException(status_code=404, detail="Book not found")
    db.delete(book)
    db.commit()
    # Clean up in-memory extraction job if present
    extraction_jobs.pop(book_id, None)
    return {"deleted": True, "book_id": book_id}

@app.get("/books/{book_id}/progress", response_model=ExtractionProgress)
async def get_extraction_progress(book_id: str, db: Session = Depends(get_db)):
    """
    Get the current progress of character extraction for a book.
    """
    book = db.query(Book).filter(Book.id == book_id).first()
    if not book:
        raise HTTPException(status_code=404, detail="Book not found")

    # Check if we have in-memory progress
    progress = extraction_jobs.get(book_id)

    characters = db.query(Character).filter(Character.book_id == book_id).all()

    # If no in-memory progress, check the database to determine actual status
    if progress is None:
        # Count chapters and profiles in database
        chapter_count = db.query(Chapter).filter(Chapter.book_id == book_id).count()

        if chapter_count > 0 and characters:
            # Check if profiles exist for all characters in all chapters
            profile_count = db.query(CharacterProfile).join(Character).filter(
                Character.book_id == book_id
            ).count()

            expected_profiles = chapter_count * len(characters)

            if profile_count == expected_profiles and profile_count > 0:
                # Extraction is complete
                progress = {
                    "status": "complete",
                    "total_chapters": chapter_count,
                    "processed_chapters": chapter_count,
                    "current_chapter": None
                }
            else:
                # Extraction is incomplete or in progress
                progress = {
                    "status": "processing",
                    "total_chapters": chapter_count,
                    "processed_chapters": profile_count // max(len(characters), 1),
                    "current_chapter": None
                }
        else:
            # No chapters or characters found, truly unknown status
            progress = {
                "status": "unknown",
                "total_chapters": 0,
                "processed_chapters": 0,
                "current_chapter": None
            }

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

@app.get("/characters/{character_id}", response_model=dict)
async def get_character(character_id: str, db: Session = Depends(get_db)):
    """Get a single character's details including their latest cumulative profile."""
    character = db.query(Character).filter(Character.id == character_id).first()
    if not character:
        raise HTTPException(status_code=404, detail="Character not found")
    latest_profile = (
        db.query(CharacterProfile)
        .filter(CharacterProfile.character_id == character_id)
        .order_by(CharacterProfile.chapter_number.desc())
        .first()
    )
    return {
        "id": str(character.id),
        "book_id": str(character.book_id),
        "name": character.name,
        "base_description": character.base_description,
        "voice_id": character.voice_id,
        "voice_description": character.voice_description,
        "latest_profile": latest_profile.cumulative_profile if latest_profile else None,
        "latest_profile_chapter": latest_profile.chapter_number if latest_profile else None,
    }

@app.patch("/characters/{character_id}", response_model=dict)
async def update_character(
    character_id: str,
    body: dict = Body(default={}),
    db: Session = Depends(get_db)
):
    """Update a character's name, base_description, and/or latest cumulative profile fields."""
    character = db.query(Character).filter(Character.id == character_id).first()
    if not character:
        raise HTTPException(status_code=404, detail="Character not found")

    if "name" in body:
        character.name = body["name"]
    if "base_description" in body:
        character.base_description = body["base_description"]

    if "profile" in body:
        latest_profile = (
            db.query(CharacterProfile)
            .filter(CharacterProfile.character_id == character_id)
            .order_by(CharacterProfile.chapter_number.desc())
            .first()
        )
        if latest_profile:
            current = dict(latest_profile.cumulative_profile or {})
            current.update(body["profile"])
            latest_profile.cumulative_profile = current

    db.commit()
    db.refresh(character)

    latest_profile = (
        db.query(CharacterProfile)
        .filter(CharacterProfile.character_id == character_id)
        .order_by(CharacterProfile.chapter_number.desc())
        .first()
    )
    return {
        "id": str(character.id),
        "book_id": str(character.book_id),
        "name": character.name,
        "base_description": character.base_description,
        "voice_id": character.voice_id,
        "voice_description": character.voice_description,
        "latest_profile": latest_profile.cumulative_profile if latest_profile else None,
        "latest_profile_chapter": latest_profile.chapter_number if latest_profile else None,
    }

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

@app.post("/characters/{character_id}/portraits/generate-all")
async def generate_all_character_portraits(
    character_id: str,
    db: Session = Depends(get_db)
):
    """Generate portraits for all five expressions for a character."""
    expressions = ["neutral", "happy", "sad", "angry", "surprised"]
    results = []
    errors = []
    for expression in expressions:
        try:
            image_url = image_service.generate_character_portrait(db, character_id, expression)
            results.append({"expression": expression, "image_url": image_url})
        except Exception as e:
            errors.append({"expression": expression, "error": str(e)})
    return {"generated": results, "errors": errors}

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
    body: dict = Body(default={}),
    db: Session = Depends(get_db)
):
    """Assign a Kokoro voice to a character.
    Supply voice_name (e.g. 'bm_george') to pick a specific voice,
    or omit it to auto-select from the character's profile.
    """
    voice_name = body.get("voice_name") or None
    try:
        assigned = kokoro_service.create_character_voice(db, character_id, voice_name)
        character = db.query(Character).filter(Character.id == character_id).first()
        return {
            "character_id": character_id,
            "character_name": character.name,
            "voice_id": character.voice_id,
            "kokoro_voice": assigned,
            "voice_description": character.voice_description,
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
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

@app.post("/narrator/speak")
async def narrator_speak(request: dict):
    """Generate speech audio for narrator text using Kokoro TTS."""
    import traceback
    from fastapi.responses import Response
    try:
        text = request.get("text", "").strip()
        if not text:
            raise HTTPException(status_code=400, detail="'text' is required")
        speed = float(request.get("speed", 0.95))
        audio_bytes = kokoro_service.generate_narrator_speech(text, speed=speed)
        return Response(
            content=audio_bytes,
            media_type="audio/wav",
            headers={"Content-Disposition": "attachment; filename=narrator.wav"}
        )
    except Exception as e:
        tb = traceback.format_exc()
        print(f"Narrator speech error:\n{tb}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/characters/{character_id}/speak")
async def character_speak(
    character_id: str,
    request: dict,
    db: Session = Depends(get_db)
):
    """Generate speech audio for character dialogue using Kokoro TTS."""
    import traceback
    from fastapi.responses import Response
    try:
        text = request.get("text", "").strip()
        if not text:
            raise HTTPException(status_code=400, detail="'text' is required")
        speed = float(request.get("speed", 1.0))
        audio_bytes = kokoro_service.generate_speech(db, character_id, text, speed=speed)
        return Response(
            content=audio_bytes,
            media_type="audio/wav",
            headers={"Content-Disposition": "attachment; filename=speech.wav"}
        )
    except Exception as e:
        tb = traceback.format_exc()
        print(f"Speech generation error:\n{tb}")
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
        scenario = conversation.scenario
        if conversation.player_character_description:
            scenario = f"{scenario}\n\nPlayer character: {conversation.player_character_description}"
        session_id = conversation_service.create_session(
            db,
            conversation.book_id,
            scenario,
            conversation.character_ids,
            conversation.max_chapter
        )
        return {
            "id": session_id,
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

def _execute_turns(db, session_id: str, max_turns: int = 6):
    """
    Run narrator-orchestrated turns until the narrator signals user_prompt or
    max_turns is reached. Each call to get_next_turn may produce multiple
    stored messages (narrator + character segments from a single character turn).
    """
    for _ in range(max_turns):
        decision = conversation_service.get_next_turn(db, session_id)
        action = decision.get("action")

        if action == "user_prompt" or action not in ("narrator_speaks", "character_speaks"):
            break

        if action == "narrator_speaks":
            conversation_service.add_message(
                db, session_id, SpeakerType.NARRATOR, decision["content"]
            )

        elif action == "character_speaks":
            char_id = decision["character_id"]
            prompt_hint = decision.get("prompt_hint")

            segments = conversation_service.generate_character_response(
                db, session_id, char_id, prompt_hint
            )

            for segment in segments:
                if segment["type"] == "narrator":
                    conversation_service.add_message(
                        db, session_id, SpeakerType.NARRATOR, segment["content"]
                    )
                else:
                    conversation_service.add_message(
                        db, session_id, SpeakerType.CHARACTER, segment["content"],
                        speaker_id=segment["character_id"],
                        emotion=segment.get("emotion", "neutral")
                    )


def _serialize_messages(messages):
    return [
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


@app.put("/conversations/{session_id}/mode")
async def set_conversation_mode(
    session_id: str,
    body: dict = Body(...),
    db: Session = Depends(get_db)
):
    """Set the conversation mode for a session (dialogue or narration)."""
    mode = body.get("mode", "dialogue")
    if mode not in ("dialogue", "narration"):
        raise HTTPException(status_code=400, detail="mode must be 'dialogue' or 'narration'")
    session = db.query(ConversationSession).filter(ConversationSession.id == session_id).first()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    state = session.state or {}
    state["conversation_mode"] = mode
    session.state = state
    db.commit()
    return {"mode": mode}


@app.post("/conversations/{session_id}/messages")
async def send_user_message(
    session_id: str,
    user_message: UserMessageCreate,
    db: Session = Depends(get_db)
):
    """Send a user message and run narrator turns until user_prompt or turn cap."""
    try:
        mode = user_message.mode
        # Persist mode in session state
        session = db.query(ConversationSession).filter(ConversationSession.id == session_id).first()
        if session:
            state = session.state or {}
            state["conversation_mode"] = mode
            session.state = state
            db.commit()

        conversation_service.add_message(
            db, session_id, SpeakerType.USER, user_message.message,
            emotion=mode  # tag each user message with its mode for formatting
        )

        _execute_turns(db, session_id)

        messages = db.query(Message).filter(
            Message.session_id == session_id
        ).order_by(Message.sequence_number).all()

        return {"messages": _serialize_messages(messages)}

    except Exception as e:
        import traceback
        raise HTTPException(status_code=500, detail=f"{str(e)}\n{traceback.format_exc()}")

@app.post("/conversations/{session_id}/continue")
async def continue_conversation(
    session_id: str,
    db: Session = Depends(get_db)
):
    """Run narrator turns without user input until user_prompt or turn cap."""
    try:
        _execute_turns(db, session_id)

        messages = db.query(Message).filter(
            Message.session_id == session_id
        ).order_by(Message.sequence_number).all()

        return {"messages": _serialize_messages(messages)}

    except Exception as e:
        import traceback
        raise HTTPException(status_code=500, detail=f"{str(e)}\n{traceback.format_exc()}")

# ============================================================================
# STREAMING TTS ENDPOINTS
# Each endpoint streams SSE events: "data: <base64-WAV>\n\n" per sentence,
# then "data: [DONE]\n\n".  The frontend decodes and schedules chunks with
# the Web Audio API so playback starts after the first sentence.
# ============================================================================

def _sse_generator(wav_iter):
    """Wrap a WAV-bytes iterator as an SSE stream."""
    import base64
    try:
        for wav_bytes in wav_iter:
            b64 = base64.b64encode(wav_bytes).decode("utf-8")
            yield f"data: {b64}\n\n"
    except Exception as e:
        yield f"data: [ERROR] {str(e)}\n\n"
    yield "data: [DONE]\n\n"


def _streaming_response(wav_iter):
    from fastapi.responses import StreamingResponse
    return StreamingResponse(
        _sse_generator(wav_iter),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@app.post("/characters/{character_id}/speak/stream")
async def character_speak_stream(
    character_id: str,
    request: dict,
    db: Session = Depends(get_db),
):
    """Stream character speech as SSE WAV chunks (sentence by sentence)."""
    text = request.get("text", "").strip()
    if not text:
        raise HTTPException(status_code=400, detail="'text' is required")
    speed = float(request.get("speed", 1.0))

    # Resolve voice name while the db session is still open
    character = db.query(Character).filter(Character.id == character_id).first()
    if not character:
        raise HTTPException(status_code=404, detail="Character not found")
    voice_id = character.voice_id or ""
    if voice_id.startswith(KOKORO_PREFIX):
        voice_name = voice_id[len(KOKORO_PREFIX):]
    elif voice_id in KOKORO_VOICES:
        voice_name = voice_id
    else:
        voice_name = kokoro_service.create_character_voice(db, character_id)

    return _streaming_response(
        kokoro_service.synthesize_streaming(text, voice=voice_name, speed=speed)
    )


@app.post("/narrator/speak/stream")
async def narrator_speak_stream(request: dict):
    """Stream narrator speech as SSE WAV chunks."""
    text = request.get("text", "").strip()
    if not text:
        raise HTTPException(status_code=400, detail="'text' is required")
    speed = float(request.get("speed", 0.95))
    voice = os.getenv("KOKORO_NARRATOR_VOICE", "bm_george")

    return _streaming_response(
        kokoro_service.synthesize_streaming(text, voice=voice, speed=speed)
    )


# ============================================================================
# KOKORO TTS ENDPOINTS  (local Kokoro-82M — no API key required)
# ============================================================================

@app.get("/kokoro/voices")
async def list_kokoro_voices():
    """List all available Kokoro voices with descriptions."""
    return {"voices": KokoroVoiceService.list_voices()}


@app.post("/kokoro/synthesize")
async def kokoro_synthesize(request: dict):
    """
    Synthesize arbitrary text with a named Kokoro voice.
    Body: { "text": "...", "voice": "am_michael", "speed": 1.0 }
    Returns WAV audio.
    """
    from fastapi.responses import Response
    text = request.get("text", "").strip()
    if not text:
        raise HTTPException(status_code=400, detail="'text' is required")
    voice = request.get("voice", "am_michael")
    speed = float(request.get("speed", 1.0))
    try:
        audio_bytes = kokoro_service.synthesize(text, voice=voice, speed=speed)
        return Response(
            content=audio_bytes,
            media_type="audio/wav",
            headers={"Content-Disposition": "attachment; filename=kokoro.wav"},
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/characters/{character_id}/voice/kokoro")
async def assign_kokoro_voice(
    character_id: str,
    body: dict = Body(default={}),
    db: Session = Depends(get_db),
):
    """
    Assign a Kokoro voice to a character.
    Body: { "voice_name": "bm_george" }  — omit to auto-select from profile.
    """
    voice_name = body.get("voice_name")
    try:
        assigned = kokoro_service.create_character_voice(db, character_id, voice_name)
        character = db.query(Character).filter(Character.id == character_id).first()
        return {
            "character_id": character_id,
            "character_name": character.name,
            "kokoro_voice": assigned,
            "description": KOKORO_VOICES.get(assigned, assigned),
            "voice_id": character.voice_id,
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/characters/{character_id}/speak/kokoro")
async def kokoro_character_speak(
    character_id: str,
    request: dict,
    db: Session = Depends(get_db),
):
    """
    Generate character speech using Kokoro TTS.
    Body: { "text": "...", "speed": 1.0 }
    Returns WAV audio.
    """
    from fastapi.responses import Response
    text = request.get("text", "").strip()
    if not text:
        raise HTTPException(status_code=400, detail="'text' is required")
    speed = float(request.get("speed", 1.0))
    try:
        audio_bytes = kokoro_service.generate_speech(db, character_id, text, speed=speed)
        return Response(
            content=audio_bytes,
            media_type="audio/wav",
            headers={"Content-Disposition": "attachment; filename=speech.wav"},
        )
    except Exception as e:
        import traceback
        print(traceback.format_exc())
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/narrator/speak/kokoro")
async def kokoro_narrator_speak(request: dict):
    """
    Generate narrator speech using Kokoro TTS (voice set via KOKORO_NARRATOR_VOICE env var).
    Body: { "text": "...", "speed": 0.95 }
    Returns WAV audio.
    """
    from fastapi.responses import Response
    text = request.get("text", "").strip()
    if not text:
        raise HTTPException(status_code=400, detail="'text' is required")
    speed = float(request.get("speed", 0.95))
    try:
        audio_bytes = kokoro_service.generate_narrator_speech(text, speed=speed)
        return Response(
            content=audio_bytes,
            media_type="audio/wav",
            headers={"Content-Disposition": "attachment; filename=narrator.wav"},
        )
    except Exception as e:
        import traceback
        print(traceback.format_exc())
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/characters/{character_id}/voice/kokoro/test")
async def kokoro_test_voice(
    character_id: str,
    request: dict = Body(default={}),
    db: Session = Depends(get_db),
):
    """Generate a test clip for a character's assigned Kokoro voice."""
    from fastapi.responses import Response
    test_text = request.get("text")
    try:
        audio_bytes = kokoro_service.test_voice(db, character_id, test_text)
        return Response(
            content=audio_bytes,
            media_type="audio/wav",
            headers={"Content-Disposition": "attachment; filename=test_voice.wav"},
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Serve React frontend in production — static assets at /static,
# catch-all for SPA routing. Must come AFTER all API routes.
if os.path.isdir(_frontend_build):
    app.mount(
        "/static",
        StaticFiles(directory=os.path.join(_frontend_build, "static")),
        name="frontend_static",
    )

    @app.get("/{full_path:path}")
    async def serve_spa(full_path: str = ""):
        return FileResponse(os.path.join(_frontend_build, "index.html"))


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
