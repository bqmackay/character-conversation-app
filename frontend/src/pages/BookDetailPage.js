import React, { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import axios from 'axios';

function BookDetailPage({ onBooksChange }) {
  const { bookId } = useParams();
  const navigate = useNavigate();
  const [book, setBook] = useState(null);
  const [loading, setLoading] = useState(true);
  const [deleting, setDeleting] = useState(false);

  const loadBook = async () => {
    try {
      const res = await axios.get(`/books/${bookId}`);
      setBook(res.data);
    } catch (err) {
      console.error('Error loading book:', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadBook();
  }, [bookId]); // eslint-disable-line react-hooks/exhaustive-deps

  // Poll while extraction or portrait generation is in progress
  useEffect(() => {
    if (!book) return;
    const stillWorking =
      book.status === 'processing' ||
      book.status === 'unknown' ||
      book.portrait_status === 'generating';
    if (!stillWorking) return;
    const interval = setInterval(loadBook, 2000);
    return () => clearInterval(interval);
  }, [book?.status, book?.portrait_status]); // eslint-disable-line react-hooks/exhaustive-deps

  const handleDelete = async () => {
    if (!window.confirm(`Delete "${book.title}"? This will remove all characters, portraits, and conversations. This cannot be undone.`)) return;
    setDeleting(true);
    try {
      await axios.delete(`/books/${bookId}`);
      await onBooksChange();
      navigate('/books');
    } catch (err) {
      alert('Failed to delete book: ' + err.message);
      setDeleting(false);
    }
  };

  if (loading) return <div className="page"><p className="loading-text">Loading...</p></div>;
  if (!book) return <div className="page"><p>Book not found.</p></div>;

  const isComplete = book.status === 'complete' || book.status === 'completed';
  const isProcessing = book.status === 'processing';
  const pct = book.total_chapters > 0
    ? Math.round((book.processed_chapters / book.total_chapters) * 100)
    : 0;
  const isGeneratingPortraits = book.portrait_status === 'generating';
  const portraitPct = book.portrait_total > 0
    ? Math.round((book.portrait_completed / book.portrait_total) * 100)
    : 0;

  return (
    <div className="page">
      <div className="page-header">
        <button className="back-btn" onClick={() => navigate('/books')}>‹ Books</button>
        <h1>{book.title}</h1>
        {isComplete && (
          <button className="primary-btn" onClick={() => navigate(`/conversations/new?bookId=${bookId}`)}>
            + New conversation
          </button>
        )}
        <button className="delete-btn" onClick={handleDelete} disabled={deleting}>
          {deleting ? 'Deleting...' : 'Delete book'}
        </button>
      </div>

      {/* Extraction status banner */}
      <div className={`status-banner status-${book.status}`}>
        {isComplete && !isGeneratingPortraits && <span>✅ Extraction complete — {book.characters?.length} characters, {book.chapters?.length} chapters</span>}
        {isComplete && isGeneratingPortraits && <span>✅ Extraction complete — generating portraits...</span>}
        {isProcessing && (
          <div className="status-processing">
            <span>⚙️ Extracting... {book.processed_chapters} / {book.total_chapters} chapters</span>
            <div className="progress-bar" style={{ marginTop: '0.5rem' }}>
              <div className="progress-fill" style={{ width: `${pct}%` }} />
            </div>
          </div>
        )}
        {book.status === 'failed' && <span>❌ Extraction failed</span>}
        {book.status === 'unknown' && <span>⏳ Waiting to start...</span>}
      </div>

      {/* Portrait generation progress */}
      {(isGeneratingPortraits || book.portrait_status === 'complete') && (
        <div className={`status-banner ${isGeneratingPortraits ? 'status-processing' : 'status-complete'}`}>
          {isGeneratingPortraits ? (
            <div className="status-processing">
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <span>🎨 Generating portraits — {book.portrait_completed} / {book.portrait_total}</span>
                <span style={{ fontSize: '0.8rem', opacity: 0.7 }}>{portraitPct}%</span>
              </div>
              {book.portrait_current && (
                <div style={{ fontSize: '0.85rem', opacity: 0.8, marginTop: '0.25rem' }}>
                  {book.portrait_current}
                </div>
              )}
              <div className="progress-bar" style={{ marginTop: '0.5rem' }}>
                <div className="progress-fill" style={{ width: `${portraitPct}%` }} />
              </div>
            </div>
          ) : (
            <span>🎨 Portraits complete — {book.portrait_completed} generated
              {book.portrait_errors?.length > 0 && ` (${book.portrait_errors.length} failed)`}
            </span>
          )}
          {book.portrait_errors?.length > 0 && (
            <div style={{ marginTop: '0.5rem' }}>
              {book.portrait_errors.map((err, i) => (
                <div key={i} style={{ fontSize: '0.8rem', color: '#e57373', marginTop: '0.2rem' }}>
                  ⚠️ {err}
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Characters */}
      {book.characters?.length > 0 && (
        <section className="detail-section">
          <h2>Characters <span className="count-badge">{book.characters.length}</span></h2>
          <div className="characters-grid">
            {book.characters.map(char => (
              <div
                key={char.id}
                className="character-card"
                onClick={() => navigate(`/books/${bookId}/characters/${char.id}`)}
              >
                <div className="character-avatar">{char.name.charAt(0)}</div>
                <h3>{char.name}</h3>
                {char.base_description && (
                  <p className="description">{char.base_description.substring(0, 100)}...</p>
                )}
              </div>
            ))}
          </div>
        </section>
      )}

      {/* Chapters */}
      {book.chapters?.length > 0 && (
        <section className="detail-section">
          <h2>Chapters <span className="count-badge">{book.chapters.length}</span></h2>
          <div className="chapters-list">
            {book.chapters.map(ch => (
              <div
                key={ch.id}
                className="chapter-item chapter-item--clickable"
                onClick={() => navigate(`/books/${bookId}/chapters/${ch.id}`)}
              >
                <span className="chapter-num">{ch.chapter_number}</span>
                <span className="chapter-title">{ch.title || `Chapter ${ch.chapter_number}`}</span>
                <span className="chapter-arrow">›</span>
              </div>
            ))}
          </div>
        </section>
      )}

      {!isComplete && book.characters?.length === 0 && !isProcessing && (
        <div className="empty-state">
          <p>Characters will appear here once extraction completes.</p>
        </div>
      )}
    </div>
  );
}

export default BookDetailPage;
