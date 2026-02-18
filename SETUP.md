# Setup Instructions

## Prerequisites

1. Docker (for PostgreSQL)
2. Python 3.9+ (for backend)
3. Node.js 16+ (for frontend)
4. API Keys:
   - Anthropic Claude API key
   - ElevenLabs API key (for Phase 4)
   - Replicate or fal.ai API key (for Phase 2)

## Quick Start

### 1. Set Up Environment

```bash
cd character-conversation-app

# Copy and edit environment file
cp .env.example .env
# Edit .env and add your ANTHROPIC_API_KEY
```

### 2. Start Database

```bash
docker-compose up -d
```

Wait a few seconds for PostgreSQL to initialize.

### 3. Install Backend Dependencies

```bash
cd backend
pip install -r requirements.txt
```

### 4. Start Backend Server

```bash
cd backend
python main.py
```

The API will be running at `http://localhost:8000`
API docs at `http://localhost:8000/docs`

### 5. Start Frontend (Optional - in a new terminal)

```bash
cd frontend
npm install
npm start
```

The frontend will open at `http://localhost:3000`

## Testing the Extraction Pipeline

### Option 1: Use the Frontend

1. Open `http://localhost:3000`
2. Fill in the form:
   - Title: "A Sherlock Holmes Mystery"
   - Character Names: "Sherlock Holmes, Dr. Watson, Inspector Lestrade"
   - Full Text: (paste the content from `sample-book.txt`)
3. Click "Upload & Extract Characters"
4. Watch the progress as it processes each chapter

### Option 2: Use curl

```bash
# Upload book
curl -X POST http://localhost:8000/books \
  -H "Content-Type: application/json" \
  -d @- << 'EOF'
{
  "title": "A Sherlock Holmes Mystery",
  "full_text": "YOUR_BOOK_TEXT_HERE",
  "character_names": ["Sherlock Holmes", "Dr. Watson", "Inspector Lestrade"]
}
EOF

# Check progress (use the book_id from the response)
curl http://localhost:8000/books/{book_id}/progress

# Get characters
curl http://localhost:8000/books/{book_id}/characters

# Get character profiles
curl http://localhost:8000/characters/{character_id}/profiles
```

## What to Expect

The extraction pipeline will:
1. Automatically split your book into chapters
2. Process each chapter sequentially for each character
3. Build cumulative character profiles that evolve chapter by chapter
4. Extract speech patterns, personality traits, and character knowledge

Processing time depends on:
- Number of chapters
- Number of characters
- Length of each chapter
- Claude API response time

A 3-chapter book with 3 characters will make 9 API calls (one per character per chapter).

## Next Steps

Phase 1 is now complete! Next phases:

- **Phase 2**: Portrait generation with expression variants
- **Phase 3**: Conversation orchestrator with narrator
- **Phase 4**: Voice synthesis with ElevenLabs
- **Phase 5**: Polish and refinements

## Troubleshooting

**Database connection errors:**
- Make sure Docker is running
- Check that PostgreSQL container is healthy: `docker ps`
- Verify port 5434 is not in use

**API errors:**
- Verify your `ANTHROPIC_API_KEY` is set correctly in `.env`
- Check the backend logs for detailed error messages

**Frontend can't connect:**
- Make sure backend is running on port 8000
- Check browser console for CORS errors
