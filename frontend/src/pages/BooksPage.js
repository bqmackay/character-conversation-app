import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import axios from 'axios';

function BooksPage({ books, onBooksChange }) {
  const navigate = useNavigate();
  const [showForm, setShowForm] = useState(false);
  const [title, setTitle] = useState('');
  const [fullText, setFullText] = useState('');
  const [characterNames, setCharacterNames] = useState('');
  const [uploading, setUploading] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (fullText.trim().length < 100) {
      alert('Book text is too short (minimum 100 characters).');
      return;
    }
    setUploading(true);
    try {
      const res = await axios.post('/books', {
        title,
        full_text: fullText,
        character_names: characterNames.split(',').map(n => n.trim()).filter(Boolean),
      });
      setTitle('');
      setFullText('');
      setCharacterNames('');
      setShowForm(false);
      await onBooksChange();
      navigate(`/books/${res.data.book_id}`);
    } catch (err) {
      alert('Failed to add book: ' + err.message);
    } finally {
      setUploading(false);
    }
  };

  return (
    <div className="page">
      <div className="page-header">
        <h1>Books</h1>
        <button className="primary-btn" onClick={() => setShowForm(!showForm)}>
          {showForm ? 'Cancel' : '+ Add book'}
        </button>
      </div>

      {showForm && (
        <div className="card add-book-form">
          <h2>Add a book</h2>
          <form onSubmit={handleSubmit}>
            <div className="form-group">
              <label>Title</label>
              <input
                value={title}
                onChange={e => setTitle(e.target.value)}
                placeholder="The Adventures of Sherlock Holmes"
                required
              />
            </div>
            <div className="form-group">
              <label>Character names <span className="hint">(comma-separated)</span></label>
              <input
                value={characterNames}
                onChange={e => setCharacterNames(e.target.value)}
                placeholder="Sherlock Holmes, Dr. Watson"
                required
              />
            </div>
            <div className="form-group">
              <label>Book text</label>
              <textarea
                value={fullText}
                onChange={e => setFullText(e.target.value)}
                rows={10}
                placeholder="Paste the full book text here..."
                required
              />
            </div>
            <div className="form-actions">
              <button type="button" className="secondary-btn" onClick={() => setShowForm(false)}>
                Cancel
              </button>
              <button type="submit" className="primary-btn" disabled={uploading}>
                {uploading ? 'Adding...' : 'Add book'}
              </button>
            </div>
          </form>
        </div>
      )}

      {books.length === 0 && !showForm ? (
        <div className="empty-state">
          <p>No books yet.</p>
          <button className="primary-btn" onClick={() => setShowForm(true)}>
            Add your first book
          </button>
        </div>
      ) : (
        <div className="books-grid">
          {books.map(book => (
            <div
              key={book.id}
              className="book-card"
              onClick={() => navigate(`/books/${book.id}`)}
            >
              <div className="book-card-icon">📕</div>
              <div className="book-card-info">
                <h3>{book.title}</h3>
                <small>{new Date(book.created_at).toLocaleDateString()}</small>
              </div>
              <div className="book-card-arrow">›</div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

export default BooksPage;
