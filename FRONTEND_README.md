# 🎨 Frontend Guide

A beautiful, interactive web interface for the Character Conversation App.

## ✨ Features

### 📚 Library View
- **Upload books** with an intuitive form
- **Track extraction progress** with real-time updates
- **Browse characters** with their profiles
- **Generate portraits** for any character
- **View conversation history** and resume past sessions

### 🖼️ Portrait Gallery
- **Browse character portraits** in a beautiful gallery layout
- **Generate new portraits** with different expressions
- **View character profiles** alongside their images
- High-quality AI-generated artwork using Flux 1.1 Pro

### 💬 Chat Interface
- **Natural conversations** with book characters
- **Live narrator** orchestrating the story
- **Character portraits** in the sidebar
- **Audio playback** for character dialogue (with ElevenLabs integration)
- **Auto-scroll** to latest messages
- **Continue conversation** button for narrator-driven storytelling

## 🚀 Getting Started

### Prerequisites
```bash
# Node.js 16+ and npm
node --version  # Should be 16.x or higher
npm --version
```

### Installation

1. **Install dependencies:**
```bash
cd frontend
npm install
```

2. **Configure API endpoint** (optional):

By default, the frontend expects the backend at `http://localhost:8000`.

If your backend runs elsewhere, create a proxy in `frontend/package.json`:

```json
{
  "proxy": "http://your-backend-url:8000"
}
```

### Running

**Option 1: Use the convenience script (from project root):**
```bash
./start-dev.sh
```

This starts both backend and frontend automatically.

**Option 2: Run manually:**
```bash
# Terminal 1 - Backend
cd backend
python3 main.py

# Terminal 2 - Frontend
cd frontend
npm start
```

The app will open at **http://localhost:3000**

## 📖 How to Use

### 1. Upload a Book

1. Navigate to **Library** view (default)
2. Fill in:
   - **Book Title**: e.g., "The Adventures of Sherlock Holmes"
   - **Character Names**: comma-separated, e.g., "Sherlock Holmes, Dr. Watson"
   - **Full Text**: paste the complete book text
3. Click **Upload & Extract Characters**
4. Watch the progress bar as AI extracts character profiles

### 2. Generate Portraits

Once extraction is complete:
1. Click on a **character card**
2. Switch to **Portraits** view
3. Click **Generate New Portrait**
4. Wait ~10 seconds for AI art generation
5. View your character's portrait!

### 3. Start a Conversation

1. Select a book with completed extraction
2. Click **Start Conversation** button
3. Switch to **Chat** view
4. Type your message and hit send
5. Characters respond in-character!
6. Click 🔈 icon to hear them speak (requires ElevenLabs credits)

### 4. Continue Without User Input

Want the story to unfold on its own?
- Click **Continue Conversation** in the sidebar
- The narrator will orchestrate the next scene
- Characters may speak to each other
- Perfect for watching the story develop!

### 5. Browse History

- All conversations are saved automatically
- View past conversations in the **Library** view
- Click any conversation to resume it

## 🎨 UI Components

### Navigation
- **📚 Library** - Browse books, characters, and upload new content
- **🎨 Portraits** - Gallery view of character artwork
- **💬 Chat** - Active conversation interface

### Character Cards
- Avatar with first letter of name
- Character description preview
- Quick portrait generation button

### Message Bubbles
- **User messages** - Purple gradient, right-aligned
- **Character messages** - Light blue, left-aligned with avatar
- **Narrator messages** - Warm orange, italicized, scene-setting

### Progress Indicators
- Real-time extraction progress bar
- Status badges (processing, complete)
- Chapter counts

## 🎭 Tips & Tricks

### For Better Conversations
- **Be specific** in your messages
- **Ask questions** to engage characters
- **Use the narrator** to set scenes (via continue button)
- **Let characters talk** to each other occasionally

### For Better Portraits
- Upload books with detailed character descriptions
- The AI extracts appearance from the text automatically
- Generate multiple portraits for variety

### For Audio
- Voices are auto-assigned based on character personality
- Click the 🔈 button on any character message
- Requires ElevenLabs API credits
- Audio plays inline in the chat

## 🛠️ Development

### Project Structure
```
frontend/
├── public/
│   └── index.html          # HTML template
├── src/
│   ├── App.js              # Main React component
│   ├── App.css             # Styles
│   ├── index.js            # Entry point
│   └── index.css           # Global styles
└── package.json            # Dependencies
```

### Key Dependencies
- **React 18** - UI framework
- **Axios** - API client
- **CSS Grid & Flexbox** - Layout
- **Web Audio API** - Audio playback

### Customization

**Change Colors:**
Edit the gradient in `App.css`:
```css
.App {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
}
```

**Adjust Layout:**
Modify grid templates in `App.css`:
```css
.chat-view {
  grid-template-columns: 300px 1fr;  /* Sidebar width */
}
```

**Add New Features:**
The app is structured around three main views:
- Library (`library-view`)
- Portraits (`portraits-view`)
- Chat (`chat-view`)

Add new sections or modify existing ones in `App.js`.

## 📱 Responsive Design

The UI adapts to different screen sizes:
- **Desktop** (1200px+): Full layout with sidebar
- **Tablet** (768px-1200px): Stacked views
- **Mobile** (<768px): Single-column, touch-optimized

## 🐛 Troubleshooting

### "Cannot connect to backend"
- Check backend is running on port 8000
- Look for CORS errors in browser console
- Verify proxy settings in `package.json`

### "Portraits not loading"
- Check Replicate API token is set
- Verify image URLs in network tab
- Images hosted by Replicate CDN

### "Audio not playing"
- Requires ElevenLabs API credits
- Check browser console for errors
- Ensure character has a voice assigned

### "Blank screen"
- Check browser console for errors
- Clear npm cache: `npm cache clean --force`
- Delete `node_modules` and reinstall

## 🎯 Performance Tips

- **Use production build** for deployment:
  ```bash
  npm run build
  ```

- **Lazy load** portraits (already implemented)

- **Debounce** real-time updates (already implemented with 2s interval)

## 🚀 Deployment

### Build for Production
```bash
cd frontend
npm run build
```

This creates an optimized build in `frontend/build/`.

### Serve with a Static Host
```bash
# Using serve
npx serve -s build

# Or copy to your web server
cp -r build/* /var/www/html/
```

### Configure Backend URL
For production, update the API base URL:

In `App.js`, replace axios calls:
```javascript
axios.get('/books')  // Development (uses proxy)

// to

axios.get('https://your-api.com/books')  // Production
```

Or use environment variables:
```javascript
const API_BASE = process.env.REACT_APP_API_URL || '';
axios.get(`${API_BASE}/books`);
```

## 🤝 Contributing

This frontend is part of the Character Conversation App project.

**To add features:**
1. Create a new branch
2. Make your changes in `src/`
3. Test thoroughly
4. Submit a pull request

## 📄 License

See main project LICENSE file.

---

**Built with ❤️ using React, Claude AI, and modern web technologies**
