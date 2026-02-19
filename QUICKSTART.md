# 🚀 Quick Start Guide

Get up and running in 2 minutes!

## Prerequisites

✅ Python 3.8+ installed  
✅ Node.js 16+ and npm installed  
✅ API keys for:
   - Anthropic (Claude)
   - Replicate (image generation)
   - ElevenLabs (optional, for voice)

## Step 1: Configure API Keys

```bash
cd character-conversation-app

# Create .env file
cat > .env << EOF
ANTHROPIC_API_KEY=your_anthropic_key_here
REPLICATE_API_TOKEN=your_replicate_token_here
ELEVENLABS_API_KEY=your_elevenlabs_key_here  # Optional
EOF
```

## Step 2: Install Dependencies

```bash
# Backend dependencies
cd backend
pip install -r requirements.txt
cd ..

# Frontend dependencies (if not already installed)
cd frontend
npm install
cd ..
```

## Step 3: Start the App

### Option A: One Command (Recommended)
```bash
./start-dev.sh
```

### Option B: Manual
```bash
# Terminal 1 - Backend
cd backend
python3 main.py

# Terminal 2 - Frontend  
cd frontend
npm start
```

## Step 4: Use the App

1. **Open** http://localhost:3000 in your browser

2. **Upload a book:**
   - Book Title: "A Study in Scarlet"
   - Characters: "Sherlock Holmes, Dr. Watson"  
   - Text: [Paste the book text from Project Gutenberg]
   - Click "Upload & Extract Characters"

3. **Wait** for extraction to complete (~30-60 seconds per character)

4. **Generate portraits:**
   - Click on a character
   - Switch to "Portraits" view
   - Click "Generate New Portrait"

5. **Start chatting:**
   - Click "Start Conversation"
   - Switch to "Chat" view
   - Type your message!

## 🎯 Example Conversation Starters

**Detective Mystery:**
```
You: "Mr. Holmes, I've come about the Kensington Diamond case."
```

**Fantasy Adventure:**
```
You: "Gandalf, the Dark Lord's forces are gathering. What should we do?"
```

**Classic Literature:**
```
You: "Elizabeth, I heard Mr. Darcy proposed to you. Is it true?"
```

## 🎨 Features to Try

### In the Chat:
- 💬 **Send messages** - Characters respond in-character
- ⏩ **Continue button** - Let the narrator drive the story
- 🔈 **Audio button** - Hear characters speak (needs ElevenLabs)

### In Portraits:
- 🎨 **Generate portraits** - AI creates character artwork
- 🖼️ **Gallery view** - See all portraits for a character

### In Library:
- 📚 **Upload books** - Process new books automatically
- 👥 **Browse characters** - See all extracted profiles
- 📜 **Conversation history** - Resume past chats

## 🐛 Common Issues

**"Cannot connect to backend"**
- Check backend is running on port 8000
- Visit http://localhost:8000 - you should see API docs

**"No API key found"**
- Make sure `.env` file exists in the project root
- Check API keys are correct

**"Extraction stuck"**
- Check backend terminal for errors
- Anthropic API must be valid
- Book text must be properly formatted

**"Portraits not generating"**
- Check Replicate token is valid
- Wait ~10 seconds for generation
- Check browser console for errors

## 📊 System Requirements

**Minimum:**
- 4GB RAM
- Internet connection for API calls
- Modern browser (Chrome, Firefox, Safari, Edge)

**Recommended:**
- 8GB+ RAM
- Good internet (for image/audio downloads)
- Desktop browser for best experience

## 💡 Tips

### For Best Results:
- Use books with **detailed character descriptions**
- Include **2-4 main characters** per book
- Provide **clean text** (remove formatting issues)
- Upload **complete chapters** not fragments

### Performance:
- **Extraction** takes ~1-2 minutes per character
- **Portraits** generate in ~10 seconds each
- **Chat responses** take 2-5 seconds
- **Voice generation** takes 3-5 seconds (if enabled)

### Cost Optimization:
- ElevenLabs is **optional** - skip for text-only
- Portraits cost ~$0.01 each via Replicate
- Chat uses Claude Sonnet 4 (affordable)
- Extraction is one-time cost per book

## 🎓 Learning Path

**Day 1: Basic Upload**
1. Upload a short story (5-10 chapters)
2. Extract 2 characters
3. Generate 1 portrait per character

**Day 2: Conversations**
1. Start a conversation
2. Chat for 5-10 messages
3. Try the "Continue" button

**Day 3: Advanced**
1. Upload a full novel
2. Generate multiple expressions per character
3. Use voice features
4. Create branching conversations

## 📖 Sample Books to Try

**Available on Project Gutenberg (free):**
- *Sherlock Holmes stories* - Great characters, detective genre
- *Pride and Prejudice* - Complex relationships
- *The Great Gatsby* - Rich descriptions
- *Dracula* - Horror, multiple perspectives
- *Alice in Wonderland* - Whimsical characters

## 🚀 Next Steps

Once comfortable with the basics:
1. Read the **FRONTEND_README.md** for UI customization
2. Check **README.md** for backend details
3. Explore **STATUS.md** for implementation notes
4. Build your own features!

## 🆘 Getting Help

**Backend logs:**
```bash
cd backend
python3 main.py  # Watch for errors here
```

**Frontend logs:**
- Open browser DevTools (F12)
- Check Console tab for errors

**Database reset:**
```bash
cd backend
rm character_conversations.db  # Delete database
python3 main.py  # Fresh start
```

---

**Happy character chatting! 🎭📚**
