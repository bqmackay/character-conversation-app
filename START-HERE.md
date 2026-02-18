# 🚀 START HERE - Character Conversation App

## What I Just Built For You

A complete **Phase 1: Character Extraction Pipeline** that:
- Takes a book as input
- Automatically splits it into chapters  
- Extracts detailed character profiles using Claude AI
- Tracks how characters evolve throughout the story
- Builds speech patterns for future voice simulation
- Provides both API and web interface

This is **Phase 1 of 5** from your architecture spec. The foundation is solid and ready to expand!

---

## 📋 What You Need

### 1. API Keys (REQUIRED)

You need **one API key** to start testing Phase 1:

**Anthropic Claude API**
- Go to: https://console.anthropic.com/
- Sign up and create an API key
- Copy the key (starts with `sk-ant-...`)

**Cost:** ~$1-3 to process a small book, ~$5-15 for a medium book

### 2. Software (Already Have)

- ✅ Docker (already running)
- ✅ Python 3.9+
- ✅ Node.js (if you want the web UI)

---

## 🎯 Quick Start (3 Steps)

### Step 1: Add Your API Key

```bash
cd character-conversation-app
cp .env.example .env
nano .env  # or use any editor
```

Change this line:
```
ANTHROPIC_API_KEY=your_anthropic_api_key_here
```

To your actual key:
```
ANTHROPIC_API_KEY=sk-ant-api03-YOUR_REAL_KEY_HERE
```

### Step 2: Install & Start Backend

```bash
# Install Python dependencies
cd backend
pip install -r requirements.txt
cd ..

# Start everything (database + backend)
./start-backend.sh
```

You should see:
```
🐘 Starting PostgreSQL...
✓ Container started
🚀 Starting FastAPI backend...
INFO:     Uvicorn running on http://0.0.0.0:8000
```

### Step 3: Test It!

**Option A: API Test**
```bash
# In a new terminal
curl -X POST http://localhost:8000/books \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Sherlock Holmes Mystery",
    "full_text": "'"$(cat sample-book.txt)"'",
    "character_names": ["Sherlock Holmes", "Dr. Watson", "Inspector Lestrade"]
  }'
```
```
python3 -c "import json; import sys; print(json.dumps({'title': 'Sherlock Holmes Mystery', 'full_text':
  open('sample-book.txt').read(), 'character_names': ['Sherlock Holmes', 'Dr. Watson', 'Inspector Lestrade']}))" | \
  curl -X POST http://localhost:8000/books \
    -H "Content-Type: application/json" \
    -d @-
```

This will process 3 chapters × 3 characters = 9 API calls to Claude (~$1-2).

**Option B: Web UI Test**
```bash
# In a new terminal
cd frontend
npm install
npm start
```

Then:
1. Open http://localhost:3000
2. Paste the sample book (or any book text)
3. List the character names
4. Click "Upload & Extract Characters"
5. Watch the real-time progress!

---

## 📖 What to Try

### Test Books

I've included `sample-book.txt` - a 3-chapter Sherlock Holmes pastiche perfect for testing.

Or try any book:
- Paste full text from Project Gutenberg
- Any chapter-structured book
- Even your own writing!

**Character names:** List the main characters you want to track, separated by commas.

### What You'll Get

For each character, at each chapter, you'll see:
- Physical description
- Personality traits
- Emotional state at that point
- Relationships with other characters
- What they know (and don't know)
- How they speak (vocabulary, verbal tics, catchphrases)
- Character arc position
- Motivations and goals

---

## 📊 Viewing Results

### Via Web UI
- Real-time progress tracking
- Character list with descriptions
- Chapter-by-chapter profile evolution
- JSON profile viewer

### Via API
```bash
# List all books
curl http://localhost:8000/books

# Check extraction progress
curl http://localhost:8000/books/{book_id}/progress

# Get characters
curl http://localhost:8000/books/{book_id}/characters

# Get character profiles
curl http://localhost:8000/characters/{character_id}/profiles
```

### Via API Docs
Open http://localhost:8000/docs for interactive API documentation!

---

## 🎨 What's Next (Future Phases)

### Phase 2: Character Portraits *(Next)*
Generate 10 expression variants for each character using AI image generation
- **Needs:** Replicate or fal.ai API key (~$0.10 per character)
- **Gets you:** Dynamic portraits that change based on emotion

### Phase 3: Conversation Engine
Interactive group conversations with characters and a narrator
- **Needs:** Nothing new! (uses Anthropic)
- **Gets you:** Chat with your book characters!

### Phase 4: Voice Synthesis
Each character gets a unique voice based on their speech patterns
- **Needs:** ElevenLabs API key (~$5/month for testing)
- **Gets you:** Hear characters speak in their own voices

### Phase 5: Polish
UI improvements, session management, scenarios, export features

---

## 🗂️ Project Files

```
character-conversation-app/
├── START-HERE.md              ← You are here!
├── API-KEYS-NEEDED.md         ← Detailed key guide
├── SETUP.md                   ← Full setup instructions
├── PROJECT-STATUS.md          ← What's built, what's next
├── README.md                  ← Overview
│
├── sample-book.txt            ← Test book
├── start-backend.sh           ← Quick start script
├── docker-compose.yml         ← Database setup
├── .env.example               ← Environment template
│
├── backend/                   ← FastAPI server
│   ├── main.py               ← API endpoints
│   ├── extraction_service.py ← Claude integration
│   ├── models.py             ← Database models
│   ├── schemas.py            ← Data schemas
│   └── database.py           ← DB connection
│
└── frontend/                  ← React web UI
    ├── src/App.js            ← Main app
    └── package.json          ← Dependencies
```

---

## 🐛 Troubleshooting

**"Port 5434 already in use"**
- Edit `docker-compose.yml` and change `5434:5432` to another port
- Update `DATABASE_URL` in `.env` to match

**"API key error"**
- Make sure your `.env` has the real Anthropic key
- No quotes around the key value
- Restart the backend after editing `.env`

**"Database connection failed"**
- Make sure Docker is running: `docker ps`
- Database might need a few more seconds to start
- Try: `docker-compose restart`

**"Module not found"**
- Run `pip install -r requirements.txt` in the `backend` folder
- Or for frontend: `npm install` in the `frontend` folder

---

## 💡 Tips

1. **Start small:** Try the sample book first (3 chapters = cheap!)
2. **Watch the logs:** Backend shows each API call in real-time
3. **Check the docs:** http://localhost:8000/docs has all endpoints
4. **Explore profiles:** The JSON has tons of detail about each character
5. **Speech patterns:** These will be used for voice synthesis in Phase 4

---

## 🎯 Your First Test

**Recommended first run:**

1. Start backend: `./start-backend.sh`
2. Upload sample book via API or web UI
3. Watch it process 9 API calls (3 chapters × 3 characters)
4. Check the results:
   - See Sherlock's brilliant observations
   - See Watson's loyal courage
   - See Lestrade's defensive incompetence
   - Watch relationships evolve across chapters
5. Cost: ~$1-2 total

**This proves the system works!** Then you can try larger books.

---

## 📞 Need Help?

Check these docs in order:
1. **START-HERE.md** ← You are here
2. **API-KEYS-NEEDED.md** ← Detailed key guide  
3. **SETUP.md** ← Full setup instructions
4. **PROJECT-STATUS.md** ← Technical details
5. **character-conversation-app-architecture.md** ← Original spec

---

## ✅ Success Looks Like

When working correctly, you'll see:

**Backend logs:**
```
Processing chapter 1 for Sherlock Holmes...
Processing chapter 1 for Dr. Watson...
Processing chapter 1 for Inspector Lestrade...
Processing chapter 2 for Sherlock Holmes...
...
Extraction complete!
```

**Web UI:**
- Progress bar advancing
- Characters appearing
- Profiles building chapter by chapter

**Result:**
Detailed, evolving character profiles that capture personality, knowledge, and speech patterns at each point in the story.

---

## 🚀 Ready? Let's Go!

```bash
cd character-conversation-app
./start-backend.sh
```

Then upload the sample book and watch the magic happen! 🎭📚
