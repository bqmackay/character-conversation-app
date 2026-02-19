# Book Character Conversation App

An AI-powered application that brings book characters to life through interactive conversations.

## ✨ What It Does

1. **Extracts Character Profiles** - Analyzes books chapter-by-chapter to build detailed character profiles
2. **Generates Visual Portraits** - Creates character images based on descriptions and personality
3. **Assigns Unique Voices** - Matches each character with an appropriate voice for text-to-speech
4. **Orchestrates Conversations** - Enables natural group conversations between you and book characters

## 🚀 Quick Start

### Prerequisites
- Python 3.14+
- Docker (for PostgreSQL)
- API Keys:
  - Anthropic (Claude)
  - Replicate
  - ElevenLabs

### Setup

1. **Install Dependencies**
```bash
cd backend
pip install -r requirements.txt
```

2. **Configure Environment**
```bash
cp .env.example .env
# Edit .env and add your API keys
```

3. **Start Application**
```bash
cd ..
./start-backend.sh
```

The API will be available at `http://localhost:8000`

### API Documentation
Visit `http://localhost:8000/docs` for interactive API documentation.

## 📖 Usage Example

### 1. Extract Characters from a Book
```bash
curl -X POST http://localhost:8000/books \
  -H "Content-Type: application/json" \
  -d '{
    "title": "My Book",
    "full_text": "Chapter 1\n\n...",
    "character_names": ["Character A", "Character B"]
  }'
```

### 2. Generate Portraits
```bash
curl -X POST "http://localhost:8000/characters/{character_id}/portrait?expression=neutral"
```

### 3. Assign Voices
```bash
curl -X POST "http://localhost:8000/characters/{character_id}/voice"
```

### 4. Start a Conversation
```bash
curl -X POST http://localhost:8000/conversations \
  -H "Content-Type: application/json" \
  -d '{
    "book_id": "{book_id}",
    "scenario": "Describe the scenario here",
    "character_ids": ["{char1_id}", "{char2_id}"]
  }'
```

### 5. Chat with Characters
```bash
curl -X POST "http://localhost:8000/conversations/{session_id}/messages" \
  -H "Content-Type: application/json" \
  -d '{"message": "Hello! What can you tell me?"}'
```

## 🧪 Full Flow Test

Run the included test script to see all phases in action:

```bash
./test_full_flow.sh
```

This will:
1. Create a book and extract characters
2. Generate portraits for each character
3. Assign voices
4. Start an interactive conversation
5. Demonstrate the complete system

## 📚 Documentation

- **[IMPLEMENTATION_COMPLETE.md](./IMPLEMENTATION_COMPLETE.md)** - Detailed implementation guide
- **[character-conversation-app-architecture.md](../character-conversation-app-architecture.md)** - Original architecture plan

## 🏗️ Architecture

### Backend Services
- **ExtractionService** - Character profile extraction from books
- **ImageService** - Portrait generation via Replicate Flux
- **VoiceService** - Voice assignment via ElevenLabs
- **ConversationService** - AI narrator and conversation orchestration

### Database
- PostgreSQL with tables for books, chapters, characters, profiles, portraits, conversations, and messages

### API Endpoints

**Books & Characters:**
- `POST /books` - Create and extract
- `GET /books` - List books
- `GET /books/{id}/characters` - List characters
- `GET /characters/{id}/profiles` - Get profiles

**Portraits:**
- `POST /characters/{id}/portrait` - Generate portrait
- `GET /characters/{id}/portraits` - List portraits

**Voices:**
- `POST /characters/{id}/voice` - Assign voice
- `POST /characters/{id}/speak` - Generate speech

**Conversations:**
- `POST /conversations` - Create session
- `GET /conversations/{id}` - Get conversation
- `POST /conversations/{id}/messages` - Send message
- `POST /conversations/{id}/continue` - Auto-advance

## ✅ Completed Features

### Phase 1: Character Extraction ✅
- Chapter-by-chapter analysis
- Detailed personality and speech pattern extraction
- Relationship and knowledge tracking
- Chapter-scoped profiles for time-travel conversations

### Phase 2: Image Generation ✅
- High-quality portrait generation
- Personality-driven prompt building
- Multiple expression support
- Prompt tracking for reproducibility

### Phase 3: Voice Synthesis ✅
- Automatic voice matching based on personality
- Text-to-speech generation
- Consistent character voices
- ElevenLabs integration

### Phase 4: Conversation Orchestrator ✅
- AI narrator managing conversation flow
- In-character dialogue generation
- Natural turn-taking
- Scene-setting and atmospheric descriptions
- Dynamic response to user input

## 🎯 Example Conversation

```
[NARRATOR]: The sitting room at 221B Baker Street glows with gaslight...

[USER]: Mr. Holmes, I need your help with a locked room mystery.

[Sherlock Holmes]: *looks up sharply* A locked room, you say? 
Most intriguing. Tell me every detail - the slightest observation 
might unlock this entire puzzle.

[Dr. Watson]: *sets down his journal* Holmes has been studying 
similar cases all week. I'm certain we can assist you.

[USER]: A valuable diamond vanished from a completely sealed study.

[Sherlock Holmes]: Fascinating! The Kensington Diamond case presents 
a most elegant problem. I've been examining the architectural plans...
```

## 🔧 Technologies

- **Python 3.14** - Backend runtime
- **FastAPI** - Web framework
- **SQLAlchemy** - ORM
- **PostgreSQL** - Database
- **Anthropic Claude Sonnet 4** - Character extraction & conversation
- **Replicate Flux 1.1 Pro** - Image generation
- **ElevenLabs** - Voice synthesis

## 📊 Performance

- **Character Extraction:** 30-60s per character per chapter
- **Portrait Generation:** 5-10s per image
- **Conversation Response:** 3-8s per turn
- **Voice Generation:** 1-3s for short phrases

## 🚧 Known Limitations

- Voice generation requires ElevenLabs API credits
- Large books may take several minutes to process
- Conversation context limited to ~200k tokens

## 🔮 Future Enhancements

- React frontend with chat UI
- Real-time audio playback
- Character animation
- Multi-book crossover conversations
- Save/load conversation states
- Branching narrative paths

## 📝 License

MIT License - See LICENSE file for details

## 🤝 Contributing

Contributions welcome! Please open an issue or PR.

## 💡 Credits

Built with ❤️ using Claude, Replicate, and ElevenLabs APIs.

---

**Status:** ✅ All 4 phases complete and functional!

For detailed implementation notes, see [IMPLEMENTATION_COMPLETE.md](./IMPLEMENTATION_COMPLETE.md)
