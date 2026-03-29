import React, { useState, useEffect } from 'react';
import { Routes, Route, Navigate } from 'react-router-dom';
import axios from 'axios';
import './App.css';

import Sidebar from './Sidebar';
import BooksPage from './pages/BooksPage';
import BookDetailPage from './pages/BookDetailPage';
import CharacterPage from './pages/CharacterPage';
import ChapterPage from './pages/ChapterPage';
import NewConversationPage from './pages/NewConversationPage';
import ChatPage from './pages/ChatPage';

function App() {
  const [books, setBooks] = useState([]);
  const [conversations, setConversations] = useState([]);

  useEffect(() => {
    loadBooks();
    loadConversations();
  }, []);

  const loadBooks = async () => {
    try {
      const res = await axios.get('/books');
      setBooks(res.data);
    } catch (err) {
      console.error('Error loading books:', err);
    }
  };

  const loadConversations = async () => {
    try {
      const res = await axios.get('/conversations');
      setConversations(res.data || []);
    } catch (err) {
      console.error('Error loading conversations:', err);
    }
  };

  return (
    <div className="app-shell">
      <Sidebar conversations={conversations} books={books} />
      <main className="main-content">
        <Routes>
          <Route path="/" element={<Navigate to="/books" replace />} />
          <Route path="/books" element={<BooksPage books={books} onBooksChange={loadBooks} />} />
          <Route path="/books/:bookId" element={<BookDetailPage onBooksChange={loadBooks} />} />
          <Route
            path="/books/:bookId/characters/:characterId"
            element={<CharacterPage />}
          />
          <Route
            path="/books/:bookId/chapters/:chapterId"
            element={<ChapterPage />}
          />
          <Route
            path="/conversations/new"
            element={
              <NewConversationPage
                books={books}
                onConversationsChange={loadConversations}
              />
            }
          />
          <Route
            path="/conversations/:conversationId"
            element={<ChatPage books={books} />}
          />
        </Routes>
      </main>
    </div>
  );
}

export default App;
