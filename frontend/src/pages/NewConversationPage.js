import React, { useState, useEffect } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import axios from 'axios';

function NewConversationPage({ books, onConversationsChange }) {
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const preselectedBookId = searchParams.get('bookId');

  const [selectedBookId, setSelectedBookId] = useState(preselectedBookId || '');
  const [bookDetails, setBookDetails] = useState(null);
  const [loadingBook, setLoadingBook] = useState(false);
  const [scenario, setScenario] = useState(
    'You have entered the world of this book and can interact with the characters.'
  );
  const [playerDescription, setPlayerDescription] = useState('');
  const [selectedCharIds, setSelectedCharIds] = useState([]);
  const [maxChapter, setMaxChapter] = useState('');
  const [creating, setCreating] = useState(false);

  // Chapter browser state
  const [selectedChapterId, setSelectedChapterId] = useState(null);
  const [chapterDetails, setChapterDetails] = useState(null);
  const [loadingChapter, setLoadingChapter] = useState(false);

  useEffect(() => {
    if (selectedBookId) {
      loadBookDetails(selectedBookId);
    }
  }, [selectedBookId]); // eslint-disable-line react-hooks/exhaustive-deps

  const loadBookDetails = async (bookId) => {
    setLoadingBook(true);
    setSelectedChapterId(null);
    setChapterDetails(null);
    try {
      const res = await axios.get(`/books/${bookId}`);
      setBookDetails(res.data);
      setSelectedCharIds(res.data.characters.map(c => c.id));
      const chapters = res.data.chapters;
      if (chapters.length > 0) {
        setMaxChapter(String(chapters[chapters.length - 1].chapter_number));
      }
    } catch (err) {
      console.error('Failed to load book details:', err);
    } finally {
      setLoadingBook(false);
    }
  };

  const loadChapterDetails = async (chapterId) => {
    if (selectedChapterId === chapterId) return;
    setSelectedChapterId(chapterId);
    setChapterDetails(null);
    setLoadingChapter(true);
    try {
      const res = await axios.get(`/books/${selectedBookId}/chapters/${chapterId}`);
      setChapterDetails(res.data);
    } catch (err) {
      console.error('Failed to load chapter:', err);
    } finally {
      setLoadingChapter(false);
    }
  };

  const toggleChar = (charId) => {
    setSelectedCharIds(prev =>
      prev.includes(charId) ? prev.filter(id => id !== charId) : [...prev, charId]
    );
  };

  const handleCreate = async () => {
    if (!selectedBookId || selectedCharIds.length === 0) return;
    setCreating(true);
    try {
      const res = await axios.post('/conversations', {
        book_id: selectedBookId,
        scenario,
        character_ids: selectedCharIds,
        max_chapter: maxChapter ? parseInt(maxChapter, 10) : null,
        player_character_description: playerDescription.trim() || null,
      });
      await onConversationsChange();
      navigate(`/conversations/${res.data.id}`);
    } catch (err) {
      alert('Failed to start conversation: ' + err.message);
      setCreating(false);
    }
  };

  // Step 1: Select a book
  if (!selectedBookId || (!bookDetails && !loadingBook)) {
    return (
      <div className="page">
        <div className="page-header">
          <button className="back-btn" onClick={() => navigate('/books')}>‹ Books</button>
          <h1>New Conversation</h1>
        </div>
        <p style={{ color: '#666', marginBottom: '1.5rem' }}>
          Choose a book to start a conversation with its characters.
        </p>
        {books.length === 0 ? (
          <div className="empty-state">
            <p>No books yet.</p>
            <button className="primary-btn" onClick={() => navigate('/books')}>
              Add a book first
            </button>
          </div>
        ) : (
          <div className="books-grid">
            {books.map(book => (
              <div
                key={book.id}
                className="book-card"
                onClick={() => setSelectedBookId(book.id)}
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

  if (loadingBook) {
    return <div className="page"><p className="loading-text">Loading book...</p></div>;
  }

  const isComplete = bookDetails?.status === 'complete' || bookDetails?.status === 'completed';

  // Step 2: Configure conversation
  return (
    <div className="page page--wide">
      <div className="page-header">
        <button className="back-btn" onClick={() => { setSelectedBookId(''); setBookDetails(null); }}>
          ‹ Back
        </button>
        <h1>New Conversation</h1>
      </div>

      {!isComplete && (
        <div className="status-banner status-processing">
          ⚠️ This book's extraction is not complete. Characters may be missing.
        </div>
      )}

      <div className="conv-wizard-layout">
        {/* Left: form */}
        <div className="wizard-card">
          <h2>📕 {bookDetails.title}</h2>

          <div className="form-group">
            <label>Scenario</label>
            <textarea
              rows={3}
              value={scenario}
              onChange={e => setScenario(e.target.value)}
            />
          </div>

          <div className="form-group">
            <label>Your character <span className="hint">(optional)</span></label>
            <textarea
              rows={2}
              value={playerDescription}
              onChange={e => setPlayerDescription(e.target.value)}
              placeholder="Describe yourself or the role you're playing..."
            />
          </div>

          {bookDetails.chapters.length > 0 && (
            <div className="form-group">
              <label>Reveal up to chapter <span className="hint">(spoiler limit)</span></label>
              <select
                value={maxChapter}
                onChange={e => setMaxChapter(e.target.value)}
                className="select-input"
              >
                <option value="">All chapters</option>
                {bookDetails.chapters.map(ch => (
                  <option key={ch.id} value={ch.chapter_number}>
                    Chapter {ch.chapter_number}{ch.title ? `: ${ch.title}` : ''}
                  </option>
                ))}
              </select>
            </div>
          )}

          {bookDetails.characters.length > 0 && (
            <div className="form-group">
              <label>Characters</label>
              <div className="character-checkboxes">
                {bookDetails.characters.map(char => (
                  <label key={char.id} className="character-checkbox">
                    <input
                      type="checkbox"
                      checked={selectedCharIds.includes(char.id)}
                      onChange={() => toggleChar(char.id)}
                    />
                    <span className="character-checkbox-name">{char.name}</span>
                  </label>
                ))}
              </div>
            </div>
          )}

          {bookDetails.characters.length === 0 && (
            <p style={{ color: '#999' }}>No characters found in this book yet.</p>
          )}

          <div className="form-actions">
            <button className="secondary-btn" onClick={() => navigate('/books')}>Cancel</button>
            <button
              className="primary-btn"
              onClick={handleCreate}
              disabled={creating || selectedCharIds.length === 0}
            >
              {creating ? 'Starting...' : 'Start conversation'}
            </button>
          </div>
        </div>

        {/* Right: chapter browser */}
        {bookDetails.chapters.length > 0 && (
          <div className="chapter-browser">
            <div className="chapter-browser-header">Chapters</div>

            <div className="chapter-browser-list">
              {bookDetails.chapters.map(ch => (
                <div
                  key={ch.id}
                  className={`chapter-browser-item${selectedChapterId === ch.id ? ' active' : ''}`}
                  onClick={() => loadChapterDetails(ch.id)}
                >
                  <span className="chapter-num">{ch.chapter_number}</span>
                  <span className="chapter-browser-item-title">
                    {ch.title || `Chapter ${ch.chapter_number}`}
                  </span>
                  <span className="chapter-arrow">›</span>
                </div>
              ))}
            </div>

            <div className="chapter-browser-details">
              {!selectedChapterId && (
                <p className="chapter-browser-hint">
                  Click a chapter to see character developments.
                </p>
              )}

              {loadingChapter && (
                <p className="loading-text" style={{ padding: 0 }}>Loading...</p>
              )}

              {chapterDetails && !loadingChapter && (
                <>
                  <p className="chapter-browser-chapter-title">
                    {chapterDetails.title
                      ? `Chapter ${chapterDetails.chapter_number}: ${chapterDetails.title}`
                      : `Chapter ${chapterDetails.chapter_number}`}
                  </p>

                  {chapterDetails.character_summaries.length === 0 ? (
                    <p className="chapter-browser-hint">No character summaries for this chapter.</p>
                  ) : (
                    <div className="chapter-summaries">
                      {chapterDetails.character_summaries.map(s => (
                        <div key={s.character_id} className="chapter-summary-card">
                          <div className="chapter-summary-avatar">{s.character_name.charAt(0)}</div>
                          <div className="chapter-summary-body">
                            <strong>{s.character_name}</strong>
                            <p>{s.changes_summary}</p>
                          </div>
                        </div>
                      ))}
                    </div>
                  )}

                  {chapterDetails.text && (
                    <div style={{ marginTop: '1.25rem' }}>
                      <p className="chapter-browser-section-label">Chapter text</p>
                      <div className="chapter-text chapter-text--browser">
                        {chapterDetails.text}
                      </div>
                    </div>
                  )}
                </>
              )}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

export default NewConversationPage;
