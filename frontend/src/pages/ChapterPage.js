import React, { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import axios from 'axios';

function ChapterPage() {
  const { bookId, chapterId } = useParams();
  const navigate = useNavigate();
  const [chapter, setChapter] = useState(null);
  const [loading, setLoading] = useState(true);
  const [showFullText, setShowFullText] = useState(false);

  useEffect(() => {
    const load = async () => {
      try {
        const res = await axios.get(`/books/${bookId}/chapters/${chapterId}`);
        setChapter(res.data);
      } catch (err) {
        console.error('Error loading chapter:', err);
      } finally {
        setLoading(false);
      }
    };
    load();
  }, [bookId, chapterId]);

  if (loading) return <div className="page"><p className="loading-text">Loading...</p></div>;
  if (!chapter) return <div className="page"><p>Chapter not found.</p></div>;

  const title = chapter.title
    ? `Chapter ${chapter.chapter_number}: ${chapter.title}`
    : `Chapter ${chapter.chapter_number}`;

  return (
    <div className="page">
      <div className="page-header">
        <button className="back-btn" onClick={() => navigate(`/books/${bookId}`)}>‹ Book</button>
        <h1>{title}</h1>
      </div>

      {/* Character developments */}
      {chapter.character_summaries.length > 0 && (
        <section className="detail-section">
          <h2>Character developments</h2>
          <div className="chapter-summaries">
            {chapter.character_summaries.map(s => (
              <div key={s.character_id} className="chapter-summary-card">
                <div className="chapter-summary-avatar">{s.character_name.charAt(0)}</div>
                <div className="chapter-summary-body">
                  <strong>{s.character_name}</strong>
                  <p>{s.changes_summary}</p>
                </div>
              </div>
            ))}
          </div>
        </section>
      )}

      {chapter.character_summaries.length === 0 && (
        <div className="empty-state" style={{ padding: '1.5rem 0' }}>
          <p>No character summaries extracted for this chapter yet.</p>
        </div>
      )}

      {/* Chapter text */}
      <section className="detail-section">
        <div className="section-row">
          <h2>Chapter text</h2>
          <button className="secondary-btn small" onClick={() => setShowFullText(v => !v)}>
            {showFullText ? 'Collapse' : 'Show full text'}
          </button>
        </div>
        <div className={`chapter-text${showFullText ? ' chapter-text--expanded' : ''}`}>
          {chapter.text}
        </div>
      </section>
    </div>
  );
}

export default ChapterPage;
