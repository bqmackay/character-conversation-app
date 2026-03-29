import React from 'react';
import { NavLink, useNavigate, useLocation } from 'react-router-dom';

function Sidebar({ conversations, books }) {
  const navigate = useNavigate();
  const location = useLocation();

  return (
    <aside className="sidebar">
      <div className="sidebar-logo">
        <h1>📚 Book App</h1>
        <p>Character conversations</p>
      </div>

      <nav className="sidebar-nav">
        <NavLink
          to="/books"
          className={({ isActive }) => `sidebar-nav-link${isActive ? ' active' : ''}`}
        >
          📚 Books
        </NavLink>
      </nav>

      <div className="sidebar-section">
        <div className="sidebar-section-header">
          <span className="sidebar-section-label">Conversations</span>
          <button
            className="sidebar-new-btn"
            onClick={() => navigate('/conversations/new')}
            title="New conversation"
          >
            +
          </button>
        </div>

        {conversations.length === 0 ? (
          <p className="sidebar-empty">No conversations yet</p>
        ) : (
          conversations.map(conv => {
            const book = books.find(b => b.id === conv.book_id);
            const isActive = location.pathname === `/conversations/${conv.id}`;
            return (
              <div
                key={conv.id}
                className={`sidebar-conv-item${isActive ? ' active' : ''}`}
                onClick={() => navigate(`/conversations/${conv.id}`)}
                title={book?.title || 'Conversation'}
              >
                <span className="conv-icon">💬</span>
                <span className="conv-label">{book?.title || 'Conversation'}</span>
              </div>
            );
          })
        )}
      </div>
    </aside>
  );
}

export default Sidebar;
