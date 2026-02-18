# Book Character Conversation App

An application that extracts character profiles from books chapter by chapter using an LLM, then enables interactive group conversations with those characters — complete with a narrator, turn management, and voice synthesis.

## Architecture

See `character-conversation-app-architecture.md` for the complete technical architecture.

## Current Status

**Phase 1: Extraction Pipeline** ✅ (In Progress)
- ✅ Database models and schema
- ✅ FastAPI backend setup
- ✅ Character extraction service with Claude API
- ✅ Chapter splitting and processing
- ✅ Progress tracking endpoints
- 🚧 Testing with sample book

**Phase 2: Portrait Generation** (Next)
**Phase 3: Conversation Engine** (Planned)
**Phase 4: Voice Synthesis** (Planned)
**Phase 5: Polish** (Planned)

## Setup

### 1. Environment Setup

```bash
# Copy environment template
cp .env.example .env

# Edit .env and add your API keys:
# - ANTHROPIC_API_KEY
# - ELEVENLABS_API_KEY
# - REPLICATE_API_KEY
```

### 2. Start Database

```bash
# Start PostgreSQL with Docker
docker-compose up -d
```

### 3. Install Backend Dependencies

```bash
cd backend
pip install -r requirements.txt
```

### 4. Run Backend

```bash
cd backend
python main.py
```

The API will be available at `http://localhost:8000`

API docs at: `http://localhost:8000/docs`

## API Endpoints

### Book Management

- `POST /books` - Upload a book and start extraction
  ```json
  {
    "title": "The Lord of the Rings",
    "full_text": "...",
    "character_names": ["Gandalf", "Frodo", "Aragorn"]
  }
  ```

- `GET /books` - List all books
- `GET /books/{book_id}/progress` - Check extraction progress
- `GET /books/{book_id}/characters` - Get all characters from a book

### Character Profiles

- `GET /characters/{character_id}/profiles` - Get all chapter profiles for a character
- `GET /characters/{character_id}/profile/{chapter_number}` - Get profile at specific chapter

## Testing

Try with a sample book:

```bash
curl -X POST http://localhost:8000/books \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Test Book",
    "full_text": "Chapter 1\n\nGandalf walked into the room...",
    "character_names": ["Gandalf"]
  }'
```

## Next Steps

1. Test extraction pipeline with a real book
2. Build React frontend for book upload and progress viewing
3. Implement portrait generation (Phase 2)
4. Build conversation orchestrator (Phase 3)
5. Add voice synthesis (Phase 4)

## API Keys Required

- **Anthropic Claude API** - Character extraction and conversation
- **ElevenLabs** - Text-to-speech voice synthesis
- **Replicate or fal.ai** - Character portrait generation
