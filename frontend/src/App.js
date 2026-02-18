import React, { useState, useEffect } from 'react';
import axios from 'axios';
import './App.css';

function App() {
  const [books, setBooks] = useState([]);
  const [selectedBook, setSelectedBook] = useState(null);
  const [progress, setProgress] = useState(null);
  const [characters, setCharacters] = useState([]);
  const [selectedCharacter, setSelectedCharacter] = useState(null);
  const [profiles, setProfiles] = useState([]);
  
  // Upload form state
  const [title, setTitle] = useState('');
  const [fullText, setFullText] = useState('');
  const [characterNames, setCharacterNames] = useState('');
  const [uploading, setUploading] = useState(false);

  useEffect(() => {
    loadBooks();
  }, []);

  useEffect(() => {
    if (selectedBook) {
      const interval = setInterval(() => {
        loadProgress(selectedBook.id);
      }, 2000);
      return () => clearInterval(interval);
    }
  }, [selectedBook]);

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

  const loadCharacterProfiles = async (characterId) => {
    try {
      const response = await axios.get(`/characters/${characterId}/profiles`);
      setProfiles(response.data);
    } catch (error) {
      console.error('Error loading profiles:', error);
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
      
      alert(`Book uploaded! ID: ${response.data.book_id}`);
      setTitle('');
      setFullText('');
      setCharacterNames('');
      loadBooks();
    } catch (error) {
      console.error('Error uploading book:', error);
      alert('Upload failed: ' + error.message);
    } finally {
      setUploading(false);
    }
  };

  return (
    <div className="App">
      <header className="App-header">
        <h1>📚 Character Conversation App</h1>
        <p>Extract character profiles and have conversations with book characters</p>
      </header>

      <div className="container">
        {/* Upload Section */}
        <section className="upload-section">
          <h2>Upload a Book</h2>
          <form onSubmit={handleUpload}>
            <div className="form-group">
              <label>Book Title:</label>
              <input
                type="text"
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                required
              />
            </div>
            
            <div className="form-group">
              <label>Character Names (comma-separated):</label>
              <input
                type="text"
                value={characterNames}
                onChange={(e) => setCharacterNames(e.target.value)}
                placeholder="Gandalf, Frodo, Aragorn"
                required
              />
            </div>
            
            <div className="form-group">
              <label>Full Text:</label>
              <textarea
                value={fullText}
                onChange={(e) => setFullText(e.target.value)}
                rows="10"
                placeholder="Paste the full book text here..."
                required
              />
            </div>
            
            <button type="submit" disabled={uploading}>
              {uploading ? 'Uploading...' : 'Upload & Extract Characters'}
            </button>
          </form>
        </section>

        {/* Books List */}
        <section className="books-section">
          <h2>Books</h2>
          <div className="books-list">
            {books.map(book => (
              <div
                key={book.id}
                className={`book-item ${selectedBook?.id === book.id ? 'selected' : ''}`}
                onClick={() => {
                  setSelectedBook(book);
                  loadProgress(book.id);
                }}
              >
                <h3>{book.title}</h3>
                <small>{new Date(book.created_at).toLocaleString()}</small>
              </div>
            ))}
          </div>
        </section>

        {/* Progress Section */}
        {selectedBook && progress && (
          <section className="progress-section">
            <h2>Extraction Progress: {selectedBook.title}</h2>
            <div className="progress-info">
              <p><strong>Status:</strong> {progress.status}</p>
              <p><strong>Chapters:</strong> {progress.processed_chapters} / {progress.total_chapters}</p>
              {progress.current_chapter && (
                <p><strong>Current:</strong> Chapter {progress.current_chapter}</p>
              )}
              
              <div className="progress-bar">
                <div
                  className="progress-fill"
                  style={{
                    width: `${(progress.processed_chapters / Math.max(progress.total_chapters, 1)) * 100}%`
                  }}
                />
              </div>
            </div>
          </section>
        )}

        {/* Characters Section */}
        {characters.length > 0 && (
          <section className="characters-section">
            <h2>Characters</h2>
            <div className="characters-list">
              {characters.map(char => (
                <div
                  key={char.id}
                  className={`character-item ${selectedCharacter?.id === char.id ? 'selected' : ''}`}
                  onClick={() => {
                    setSelectedCharacter(char);
                    loadCharacterProfiles(char.id);
                  }}
                >
                  <h3>{char.name}</h3>
                  {char.base_description && (
                    <p className="description">{char.base_description.substring(0, 100)}...</p>
                  )}
                </div>
              ))}
            </div>
          </section>
        )}

        {/* Character Profiles */}
        {selectedCharacter && profiles.length > 0 && (
          <section className="profiles-section">
            <h2>Profile Evolution: {selectedCharacter.name}</h2>
            <div className="profiles-list">
              {profiles.map((profile, idx) => (
                <details key={profile.id} open={idx === profiles.length - 1}>
                  <summary>
                    <strong>Chapter {profile.chapter_number}</strong>
                  </summary>
                  <pre>{JSON.stringify(profile.cumulative_profile, null, 2)}</pre>
                </details>
              ))}
            </div>
          </section>
        )}
      </div>
    </div>
  );
}

export default App;
