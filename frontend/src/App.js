import React, { useState, useEffect, useRef } from 'react';
import axios from 'axios';
import './App.css';

function App() {
  const [books, setBooks] = useState([]);
  const [selectedBook, setSelectedBook] = useState(null);
  const [progress, setProgress] = useState(null);
  const [characters, setCharacters] = useState([]);
  const [selectedCharacter, setSelectedCharacter] = useState(null);
  const [portraits, setPortraits] = useState([]);
  
  // Conversation state
  const [conversations, setConversations] = useState([]);
  const [currentConversation, setCurrentConversation] = useState(null);
  const [messages, setMessages] = useState([]);
  const [userMessage, setUserMessage] = useState('');
  const [sendingMessage, setSendingMessage] = useState(false);
  
  // Audio playback state
  const [currentAudio, setCurrentAudio] = useState(null);
  const [playingMessageId, setPlayingMessageId] = useState(null);
  const audioRef = useRef(new Audio());
  
  // View mode
  const [view, setView] = useState('library'); // library, portraits, chat
  
  // Upload form state
  const [title, setTitle] = useState('');
  const [fullText, setFullText] = useState('');
  const [characterNames, setCharacterNames] = useState('');
  const [uploading, setUploading] = useState(false);
  
  const messagesEndRef = useRef(null);

  useEffect(() => {
    loadBooks();
    loadConversations();
  }, []);

  useEffect(() => {
    if (selectedBook) {
      const interval = setInterval(() => {
        loadProgress(selectedBook.id);
      }, 2000);
      return () => clearInterval(interval);
    }
  }, [selectedBook]);

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  const loadBooks = async () => {
    try {
      const response = await axios.get('/books');
      setBooks(response.data);
    } catch (error) {
      console.error('Error loading books:', error);
    }
  };

  const loadProgress = async (bookId) => {
    try {
      const response = await axios.get(`/books/${bookId}/progress`);
      setProgress(response.data);
      setCharacters(response.data.characters);
    } catch (error) {
      console.error('Error loading progress:', error);
    }
  };

  const loadCharacterPortraits = async (characterId) => {
    try {
      const response = await axios.get(`/characters/${characterId}/portraits`);
      setPortraits(response.data);
    } catch (error) {
      console.error('Error loading portraits:', error);
    }
  };

  const loadConversations = async () => {
    try {
      const response = await axios.get('/conversations');
      setConversations(response.data || []);
    } catch (error) {
      console.error('Error loading conversations:', error);
    }
  };

  const loadConversation = async (conversationId) => {
    try {
      const response = await axios.get(`/conversations/${conversationId}`);
      setCurrentConversation(response.data);
      setMessages(response.data.messages || []);
      setView('chat');
    } catch (error) {
      console.error('Error loading conversation:', error);
    }
  };

  const generatePortrait = async (characterId) => {
    try {
      await axios.post(`/characters/${characterId}/portrait`, {
        expression: 'neutral'
      });
      loadCharacterPortraits(characterId);
      alert('Portrait generated! Check the portrait gallery.');
    } catch (error) {
      console.error('Error generating portrait:', error);
      alert('Failed to generate portrait: ' + error.message);
    }
  };

  const startNewConversation = async () => {
    if (!selectedBook) {
      alert('Please select a book first!');
      return;
    }

    try {
      const response = await axios.post('/conversations', {
        book_id: selectedBook.id
      });
      setCurrentConversation(response.data);
      setMessages([]);
      setView('chat');
      loadConversations();
    } catch (error) {
      console.error('Error starting conversation:', error);
      alert('Failed to start conversation: ' + error.message);
    }
  };

  const sendMessage = async (e) => {
    e.preventDefault();
    if (!userMessage.trim() || !currentConversation) return;

    setSendingMessage(true);
    const messageText = userMessage;
    setUserMessage('');

    try {
      const response = await axios.post(
        `/conversations/${currentConversation.id}/messages`,
        { message: messageText }
      );
      setMessages(response.data.messages);
    } catch (error) {
      console.error('Error sending message:', error);
      alert('Failed to send message: ' + error.message);
    } finally {
      setSendingMessage(false);
    }
  };

  const continueConversation = async () => {
    if (!currentConversation) return;

    setSendingMessage(true);
    try {
      const response = await axios.post(
        `/conversations/${currentConversation.id}/continue`
      );
      setMessages(response.data.messages);
    } catch (error) {
      console.error('Error continuing conversation:', error);
      alert('Failed to continue conversation: ' + error.message);
    } finally {
      setSendingMessage(false);
    }
  };

  const playAudio = async (characterId, text, messageId) => {
    try {
      // Stop current audio if playing
      if (currentAudio) {
        audioRef.current.pause();
        setPlayingMessageId(null);
      }

      // Generate audio
      const response = await axios.post(`/characters/${characterId}/speak`, {
        text: text
      }, {
        responseType: 'blob'
      });

      const audioUrl = URL.createObjectURL(response.data);
      audioRef.current.src = audioUrl;
      audioRef.current.play();
      
      setCurrentAudio(audioUrl);
      setPlayingMessageId(messageId);

      audioRef.current.onended = () => {
        setPlayingMessageId(null);
        URL.revokeObjectURL(audioUrl);
      };
    } catch (error) {
      console.error('Error playing audio:', error);
      alert('Audio generation requires ElevenLabs API credits');
    }
  };

  const handleUpload = async (e) => {
    e.preventDefault();
    setUploading(true);
    
    try {
      const response = await axios.post('/books', {
        title,
        full_text: fullText,
        character_names: characterNames.split(',').map(name => name.trim())
      });
      
      alert(`Book uploaded! Extracting character profiles...`);
      setTitle('');
      setFullText('');
      setCharacterNames('');
      loadBooks();
      
      // Auto-select the uploaded book
      const newBook = { id: response.data.book_id, title };
      setSelectedBook(newBook);
      loadProgress(newBook.id);
    } catch (error) {
      console.error('Error uploading book:', error);
      alert('Upload failed: ' + error.message);
    } finally {
      setUploading(false);
    }
  };

  const getCharacterById = (characterId) => {
    return characters.find(c => c.id === characterId);
  };

  const formatTimestamp = (timestamp) => {
    return new Date(timestamp).toLocaleTimeString([], {
      hour: '2-digit',
      minute: '2-digit'
    });
  };

  return (
    <div className="App">
      <header className="App-header">
        <h1>📚 Character Conversation App</h1>
        <p>Talk to your favorite book characters</p>
        
        <nav className="main-nav">
          <button
            className={view === 'library' ? 'active' : ''}
            onClick={() => setView('library')}
          >
            📚 Library
          </button>
          <button
            className={view === 'portraits' ? 'active' : ''}
            onClick={() => setView('portraits')}
            disabled={characters.length === 0}
          >
            🎨 Portraits
          </button>
          <button
            className={view === 'chat' ? 'active' : ''}
            onClick={() => setView('chat')}
            disabled={!currentConversation}
          >
            💬 Chat
          </button>
        </nav>
      </header>

      <div className="main-container">
        {/* LIBRARY VIEW */}
        {view === 'library' && (
          <div className="library-view">
            {/* Upload Section */}
            <section className="upload-section card">
              <h2>📖 Upload a Book</h2>
              <form onSubmit={handleUpload}>
                <div className="form-group">
                  <label>Book Title:</label>
                  <input
                    type="text"
                    value={title}
                    onChange={(e) => setTitle(e.target.value)}
                    placeholder="The Adventures of Sherlock Holmes"
                    required
                  />
                </div>
                
                <div className="form-group">
                  <label>Character Names (comma-separated):</label>
                  <input
                    type="text"
                    value={characterNames}
                    onChange={(e) => setCharacterNames(e.target.value)}
                    placeholder="Sherlock Holmes, Dr. Watson"
                    required
                  />
                </div>
                
                <div className="form-group">
                  <label>Full Text:</label>
                  <textarea
                    value={fullText}
                    onChange={(e) => setFullText(e.target.value)}
                    rows="8"
                    placeholder="Paste the full book text here..."
                    required
                  />
                </div>
                
                <button type="submit" disabled={uploading} className="primary-btn">
                  {uploading ? '⏳ Uploading...' : '📤 Upload & Extract Characters'}
                </button>
              </form>
            </section>

            <div className="library-grid">
              {/* Books List */}
              <section className="card">
                <h2>📚 Your Books</h2>
                <div className="books-list">
                  {books.length === 0 ? (
                    <p className="empty-state">No books uploaded yet. Upload one above!</p>
                  ) : (
                    books.map(book => (
                      <div
                        key={book.id}
                        className={`book-item ${selectedBook?.id === book.id ? 'selected' : ''}`}
                        onClick={() => {
                          setSelectedBook(book);
                          loadProgress(book.id);
                        }}
                      >
                        <h3>📕 {book.title}</h3>
                        <small>{new Date(book.created_at).toLocaleDateString()}</small>
                      </div>
                    ))
                  )}
                </div>
              </section>

              {/* Characters Section */}
              {characters.length > 0 && (
                <section className="card">
                  <h2>👥 Characters</h2>
                  <div className="characters-grid">
                    {characters.map(char => (
                      <div
                        key={char.id}
                        className="character-card"
                        onClick={() => {
                          setSelectedCharacter(char);
                          loadCharacterPortraits(char.id);
                          setView('portraits');
                        }}
                      >
                        <div className="character-avatar">
                          {char.name.charAt(0)}
                        </div>
                        <h3>{char.name}</h3>
                        {char.base_description && (
                          <p className="description">
                            {char.base_description.substring(0, 80)}...
                          </p>
                        )}
                        <button
                          className="secondary-btn small"
                          onClick={(e) => {
                            e.stopPropagation();
                            generatePortrait(char.id);
                          }}
                        >
                          🎨 Generate Portrait
                        </button>
                      </div>
                    ))}
                  </div>
                </section>
              )}
            </div>

            {/* Progress Section */}
            {selectedBook && progress && (
              <section className="card progress-card">
                <h2>⚙️ Extraction Progress: {selectedBook.title}</h2>
                <div className="progress-info">
                  <div className="progress-stats">
                    <div className="stat">
                      <span className="stat-label">Status:</span>
                      <span className={`stat-value status-${progress.status}`}>
                        {progress.status}
                      </span>
                    </div>
                    <div className="stat">
                      <span className="stat-label">Chapters:</span>
                      <span className="stat-value">
                        {progress.processed_chapters} / {progress.total_chapters}
                      </span>
                    </div>
                    {progress.current_chapter && (
                      <div className="stat">
                        <span className="stat-label">Current:</span>
                        <span className="stat-value">Chapter {progress.current_chapter}</span>
                      </div>
                    )}
                  </div>
                  
                  <div className="progress-bar">
                    <div
                      className="progress-fill"
                      style={{
                        width: `${(progress.processed_chapters / Math.max(progress.total_chapters, 1)) * 100}%`
                      }}
                    />
                  </div>

                  {progress.status === 'complete' && (
                    <button
                      className="primary-btn"
                      onClick={startNewConversation}
                      style={{ marginTop: '1rem' }}
                    >
                      💬 Start Conversation
                    </button>
                  )}
                </div>
              </section>
            )}

            {/* Conversation History */}
            {conversations.length > 0 && (
              <section className="card">
                <h2>📜 Conversation History</h2>
                <div className="conversations-list">
                  {conversations.map(conv => (
                    <div
                      key={conv.id}
                      className="conversation-item"
                      onClick={() => loadConversation(conv.id)}
                    >
                      <div className="conv-header">
                        <h4>
                          {books.find(b => b.id === conv.book_id)?.title || 'Unknown Book'}
                        </h4>
                        <small>{new Date(conv.created_at).toLocaleString()}</small>
                      </div>
                      <p className="conv-preview">
                        {conv.messages?.length || 0} messages
                      </p>
                    </div>
                  ))}
                </div>
              </section>
            )}
          </div>
        )}

        {/* PORTRAITS VIEW */}
        {view === 'portraits' && selectedCharacter && (
          <div className="portraits-view">
            <section className="card">
              <div className="portrait-header">
                <h2>🎨 {selectedCharacter.name}'s Portraits</h2>
                <button
                  className="secondary-btn"
                  onClick={() => generatePortrait(selectedCharacter.id)}
                >
                  🎨 Generate New Portrait
                </button>
              </div>

              {portraits.length === 0 ? (
                <div className="empty-state">
                  <p>No portraits generated yet.</p>
                  <p>Click "Generate Portrait" to create one!</p>
                </div>
              ) : (
                <div className="portraits-gallery">
                  {portraits.map(portrait => (
                    <div key={portrait.id} className="portrait-item">
                      <img
                        src={portrait.image_url}
                        alt={`${selectedCharacter.name} - ${portrait.expression}`}
                      />
                      <div className="portrait-info">
                        <h4>{portrait.expression}</h4>
                        <small>{new Date(portrait.created_at).toLocaleDateString()}</small>
                      </div>
                    </div>
                  ))}
                </div>
              )}

              <div className="character-details">
                <h3>Character Profile</h3>
                {selectedCharacter.base_description && (
                  <p className="description">{selectedCharacter.base_description}</p>
                )}
              </div>
            </section>
          </div>
        )}

        {/* CHAT VIEW */}
        {view === 'chat' && currentConversation && (
          <div className="chat-view">
            <div className="chat-sidebar card">
              <h3>💬 Active Conversation</h3>
              <p className="book-title">
                {books.find(b => b.id === currentConversation.book_id)?.title}
              </p>
              
              <div className="participants">
                <h4>Participants:</h4>
                {currentConversation.character_ids.map(charId => {
                  const char = getCharacterById(charId);
                  return char ? (
                    <div key={charId} className="participant">
                      <div className="participant-avatar">
                        {char.name.charAt(0)}
                      </div>
                      <span>{char.name}</span>
                    </div>
                  ) : null;
                })}
              </div>

              <button
                className="secondary-btn"
                onClick={continueConversation}
                disabled={sendingMessage}
              >
                ⏩ Continue Conversation
              </button>

              <button
                className="secondary-btn"
                onClick={startNewConversation}
              >
                ➕ New Conversation
              </button>
            </div>

            <div className="chat-main card">
              <div className="messages-container">
                {messages.map((msg, idx) => {
                  const isUser = msg.role === 'user';
                  const isNarrator = msg.role === 'narrator';
                  const character = isUser || isNarrator ? null : getCharacterById(msg.character_id);

                  return (
                    <div
                      key={msg.id || idx}
                      className={`message ${isUser ? 'user-message' : ''} ${isNarrator ? 'narrator-message' : ''}`}
                    >
                      <div className="message-header">
                        <div className="message-author">
                          {isUser ? (
                            <>
                              <div className="avatar user-avatar">You</div>
                              <strong>You</strong>
                            </>
                          ) : isNarrator ? (
                            <>
                              <div className="avatar narrator-avatar">📖</div>
                              <strong>Narrator</strong>
                            </>
                          ) : character ? (
                            <>
                              <div className="avatar character-avatar">
                                {character.name.charAt(0)}
                              </div>
                              <strong>{character.name}</strong>
                            </>
                          ) : (
                            <strong>Unknown</strong>
                          )}
                        </div>
                        <span className="message-time">
                          {formatTimestamp(msg.timestamp)}
                        </span>
                      </div>
                      
                      <div className="message-content">
                        {msg.content}
                      </div>

                      {!isUser && !isNarrator && character && (
                        <div className="message-actions">
                          <button
                            className="icon-btn"
                            onClick={() => playAudio(character.id, msg.content, msg.id)}
                            disabled={playingMessageId === msg.id}
                          >
                            {playingMessageId === msg.id ? '🔊' : '🔈'}
                          </button>
                        </div>
                      )}
                    </div>
                  );
                })}
                <div ref={messagesEndRef} />
              </div>

              <form className="message-input" onSubmit={sendMessage}>
                <input
                  type="text"
                  value={userMessage}
                  onChange={(e) => setUserMessage(e.target.value)}
                  placeholder="Type your message..."
                  disabled={sendingMessage}
                />
                <button
                  type="submit"
                  disabled={sendingMessage || !userMessage.trim()}
                  className="primary-btn"
                >
                  {sendingMessage ? '⏳' : '📤'}
                </button>
              </form>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

export default App;
