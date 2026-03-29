import React, { useState, useEffect, useRef } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import axios from 'axios';

function ChatPage({ books }) {
  const { conversationId } = useParams();
  const navigate = useNavigate();

  const [conversation, setConversation] = useState(null);
  const [messages, setMessages] = useState([]);
  const [characters, setCharacters] = useState([]);
  const [portraits, setPortraits] = useState({}); // { characterId: { expression: imageUrl } }
  const [userMessage, setUserMessage] = useState('');
  const [sending, setSending] = useState(false);
  const [playingMessageId, setPlayingMessageId] = useState(null);
  const [mode, setMode] = useState('dialogue');
  const [voicePopupCharId, setVoicePopupCharId] = useState(null);
  const [voicePopupVoice, setVoicePopupVoice] = useState('');
  const [savingVoice, setSavingVoice] = useState(false);
  const [kokoroVoices, setKokoroVoices] = useState([]);

  const audioCtxRef = useRef(null);
  const scheduledSourcesRef = useRef([]);
  const playbackIdRef = useRef(0);
  const streamingRef = useRef(false);
  const abortCtrlRef = useRef(null);
  const messagesEndRef = useRef(null);

  useEffect(() => {
    loadConversation();
    axios.get('/kokoro/voices').then(r => setKokoroVoices(r.data.voices || [])).catch(() => {});
    return () => {
      scheduledSourcesRef.current.forEach(s => { try { s.stop(); } catch {} });
      audioCtxRef.current?.close();
    };
  }, [conversationId]); // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  const loadConversation = async () => {
    try {
      const res = await axios.get(`/conversations/${conversationId}`);
      setConversation(res.data);
      setMessages(res.data.messages || []);
      setMode(res.data.state?.conversation_mode || 'dialogue');
      if (res.data.book_id) {
        const charsRes = await axios.get(`/books/${res.data.book_id}/characters`);
        setCharacters(charsRes.data);

        const charIds = res.data.character_ids || [];
        const portraitMap = {};
        await Promise.all(charIds.map(async (charId) => {
          try {
            const pRes = await axios.get(`/characters/${charId}/portraits`);
            portraitMap[charId] = {};
            pRes.data.forEach(p => {
              portraitMap[charId][p.expression] = p.image_url;
            });
          } catch {}
        }));
        setPortraits(portraitMap);
      }
    } catch (err) {
      console.error('Error loading conversation:', err);
    }
  };

  const getCharacterById = (id) => characters.find(c => c.id === id);

  const getPortraitUrl = (characterId, emotion) => {
    const charPortraits = portraits[characterId];
    if (!charPortraits) return null;
    return charPortraits[emotion] || charPortraits['neutral'] || null;
  };

  const toggleMode = async () => {
    const newMode = mode === 'dialogue' ? 'narration' : 'dialogue';
    setMode(newMode);
    try {
      await axios.put(`/conversations/${conversationId}/mode`, { mode: newMode });
    } catch (err) {
      console.error('Failed to update mode:', err);
      setMode(mode); // revert on error
    }
  };

  const sendMessage = async (e) => {
    e.preventDefault();
    if (!userMessage.trim()) return;
    setSending(true);
    const text = userMessage;
    setUserMessage('');

    const tempUser = {
      id: `tmp-u-${Date.now()}`,
      role: 'user',
      content: text,
      timestamp: new Date().toISOString(),
    };
    const tempLoading = {
      id: `tmp-l-${Date.now()}`,
      role: 'loading',
      content: '...',
      timestamp: new Date().toISOString(),
    };
    setMessages(prev => [...prev, tempUser, tempLoading]);

    try {
      const res = await axios.post(`/conversations/${conversationId}/messages`, { message: text, mode });
      setMessages(res.data.messages);
    } catch (err) {
      alert('Failed to send message: ' + err.message);
      setMessages(prev => prev.filter(m => m.id !== tempLoading.id));
    } finally {
      setSending(false);
    }
  };

  const continueConversation = async () => {
    setSending(true);
    const tempLoading = {
      id: `tmp-l-${Date.now()}`,
      role: 'loading',
      content: '...',
      timestamp: new Date().toISOString(),
    };
    setMessages(prev => [...prev, tempLoading]);
    try {
      const res = await axios.post(`/conversations/${conversationId}/continue`);
      setMessages(res.data.messages);
    } catch (err) {
      alert('Failed to continue conversation: ' + err.message);
      setMessages(prev => prev.filter(m => m.id !== tempLoading.id));
    } finally {
      setSending(false);
    }
  };

  const stopCurrentAudio = () => {
    playbackIdRef.current += 1;
    abortCtrlRef.current?.abort();   // cancel any in-flight SSE fetch
    abortCtrlRef.current = null;
    scheduledSourcesRef.current.forEach(s => { try { s.stop(); } catch {} });
    scheduledSourcesRef.current = [];
    streamingRef.current = false;
    setPlayingMessageId(null);
  };

  const getAudioContext = () => {
    if (!audioCtxRef.current) {
      audioCtxRef.current = new (window.AudioContext || window.webkitAudioContext)();
    }
    if (audioCtxRef.current.state === 'suspended') {
      audioCtxRef.current.resume();
    }
    return audioCtxRef.current;
  };

  const playStreamingAudio = async (url, body, messageId) => {
    stopCurrentAudio();
    // Capture ID and unlock AudioContext synchronously inside the click handler
    const myId = playbackIdRef.current;
    const audioCtx = getAudioContext();
    setPlayingMessageId(messageId);

    let nextStartTime = audioCtx.currentTime + 0.05;
    streamingRef.current = true;
    const abort = new AbortController();
    abortCtrlRef.current = abort;

    try {
      const response = await fetch(url, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(body),
        signal: abort.signal,
      });
      if (!response.ok) throw new Error(`HTTP ${response.status}`);

      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let buf = '';

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        if (playbackIdRef.current !== myId) break; // user stopped playback

        buf += decoder.decode(value, { stream: true });
        const lines = buf.split('\n');
        buf = lines.pop(); // keep incomplete last line

        for (const line of lines) {
          if (!line.startsWith('data: ')) continue;
          const data = line.slice(6);
          if (data === '[DONE]') break;
          if (data.startsWith('[ERROR]')) { console.error('TTS error:', data); break; }

          // Decode base64 WAV → ArrayBuffer → AudioBuffer
          const binary = atob(data);
          const bytes = new Uint8Array(binary.length);
          for (let i = 0; i < binary.length; i++) bytes[i] = binary.charCodeAt(i);

          try {
            const audioBuffer = await audioCtx.decodeAudioData(bytes.buffer.slice(0));
            if (playbackIdRef.current !== myId) break;

            const source = audioCtx.createBufferSource();
            source.buffer = audioBuffer;
            source.connect(audioCtx.destination);
            // Schedule to play seamlessly after the previous chunk
            const startAt = Math.max(nextStartTime, audioCtx.currentTime + 0.01);
            source.start(startAt);
            nextStartTime = startAt + audioBuffer.duration;
            scheduledSourcesRef.current.push(source);

            source.onended = () => {
              if (playbackIdRef.current !== myId) return;
              scheduledSourcesRef.current = scheduledSourcesRef.current.filter(s => s !== source);
              if (scheduledSourcesRef.current.length === 0 && !streamingRef.current) {
                setPlayingMessageId(null);
              }
            };
          } catch (e) {
            console.error('Failed to decode audio chunk:', e);
          }
        }
      }
    } catch (err) {
      if (playbackIdRef.current === myId) {
        alert('Failed to generate audio: ' + err.message);
      }
    } finally {
      if (playbackIdRef.current === myId) {
        streamingRef.current = false;
        // If all chunks already finished playing, clear the indicator now
        if (scheduledSourcesRef.current.length === 0) {
          setPlayingMessageId(null);
        }
      }
    }
  };

  const playAudio = (characterId, text, messageId) =>
    playStreamingAudio(`/characters/${characterId}/speak/stream`, { text }, messageId);

  const playNarratorAudio = (text, messageId) =>
    playStreamingAudio('/narrator/speak/stream', { text }, messageId);

  const openVoicePopup = (char) => {
    setVoicePopupCharId(char.id);
    setVoicePopupVoice('');
  };

  const closeVoicePopup = () => {
    setVoicePopupCharId(null);
    setVoicePopupVoice('');
  };

  const saveVoice = async (characterId) => {
    setSavingVoice(true);
    try {
      const body = voicePopupVoice ? { voice_name: voicePopupVoice } : {};
      const res = await axios.post(`/characters/${characterId}/voice`, body);
      setCharacters(prev => prev.map(c =>
        c.id === characterId ? { ...c, voice_id: res.data.voice_id } : c
      ));
      closeVoicePopup();
    } catch (err) {
      alert('Failed to assign voice: ' + (err.response?.data?.detail || err.message));
    } finally {
      setSavingVoice(false);
    }
  };

  const groupedVoices = {
    'American Female': kokoroVoices.filter(v => v.voice_id.startsWith('af_')),
    'American Male':   kokoroVoices.filter(v => v.voice_id.startsWith('am_')),
    'British Female':  kokoroVoices.filter(v => v.voice_id.startsWith('bf_')),
    'British Male':    kokoroVoices.filter(v => v.voice_id.startsWith('bm_')),
  };

  const formatTime = (ts) =>
    new Date(ts).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });

  if (!conversation) {
    return <div className="page"><p className="loading-text">Loading conversation...</p></div>;
  }

  const bookTitle = books.find(b => b.id === conversation.book_id)?.title || 'Conversation';

  return (
    <div className="chat-layout">
      <div className="chat-sidebar card">
        <h3>💬 {bookTitle}</h3>

        {characters.length > 0 && (
          <div className="participants">
            <h4>Participants</h4>
            {(conversation.character_ids || []).map(charId => {
              const char = getCharacterById(charId);
              return char ? (
                <div key={charId} className="participant">
                  <div className="participant-avatar">{char.name.charAt(0)}</div>
                  <span>{char.name}</span>
                </div>
              ) : null;
            })}
          </div>
        )}

        <button className="secondary-btn" onClick={continueConversation} disabled={sending}>
          ⏩ Continue
        </button>

        <button
          className="secondary-btn"
          onClick={() => navigate(`/conversations/new?bookId=${conversation.book_id}`)}
        >
          ➕ New conversation
        </button>
      </div>

      <div className="chat-main card">
        <div className="messages-container">
          {messages.map((msg, idx) => {
            const isUser = msg.role === 'user';
            const isNarrator = msg.role === 'narrator';
            const isLoading = msg.role === 'loading';
            const char = isUser || isNarrator || isLoading ? null : getCharacterById(msg.character_id);

            if (isLoading) {
              return (
                <div key={msg.id || idx} className="message loading-message">
                  <div className="message-header">
                    <div className="message-author">
                      <div className="avatar">⏳</div>
                      <strong>Thinking...</strong>
                    </div>
                  </div>
                  <div className="message-content">
                    <div className="loading-dots">
                      <span>.</span><span>.</span><span>.</span>
                    </div>
                  </div>
                </div>
              );
            }

            const isNarration = isUser && msg.emotion === 'narration';

            // Character message: portrait on the left, text on the right
            if (!isUser && !isNarrator && char) {
              const portraitUrl = getPortraitUrl(char.id, msg.emotion);
              return (
                <div key={msg.id || idx} className="message character-message">
                  <div className="character-message-portrait">
                    {portraitUrl ? (
                      <img
                        src={portraitUrl}
                        alt={`${char.name} - ${msg.emotion || 'neutral'}`}
                      />
                    ) : (
                      <div className="character-portrait-placeholder">{char.name.charAt(0)}</div>
                    )}
                  </div>
                  <div className="message-body">
                    <div className="message-header">
                      <strong className="character-message-name">{char.name}</strong>
                      {msg.timestamp && (
                        <span className="message-time">{formatTime(msg.timestamp)}</span>
                      )}
                    </div>
                    <div className="message-content">{msg.content}</div>
                    <div className="message-actions">
                      <button
                        className={`icon-btn${!char.voice_id ? ' icon-btn--no-voice' : ''}`}
                        title={char.voice_id ? 'Play audio' : `Assign voice to ${char.name}`}
                        onClick={() => char.voice_id
                          ? playAudio(char.id, msg.content, msg.id)
                          : openVoicePopup(char)
                        }
                        disabled={playingMessageId === msg.id}
                      >
                        {playingMessageId === msg.id ? '🔊' : (char.voice_id ? '🔈' : '🔇')}
                      </button>
                    </div>
                    {voicePopupCharId === char.id && (
                      <div className="voice-assign-panel">
                        <p className="voice-assign-title">Select Kokoro voice for {char.name}</p>
                        <div className="voice-assign-field">
                          <select
                            value={voicePopupVoice}
                            onChange={e => setVoicePopupVoice(e.target.value)}
                            autoFocus
                          >
                            <option value="">Auto-select from character profile</option>
                            {Object.entries(groupedVoices).map(([group, voices]) => (
                              <optgroup key={group} label={group}>
                                {voices.map(v => (
                                  <option key={v.voice_id} value={v.voice_id}>
                                    {v.voice_id} — {v.description.split('—')[1]?.trim() || v.description}
                                  </option>
                                ))}
                              </optgroup>
                            ))}
                          </select>
                        </div>
                        <div className="voice-assign-actions">
                          <button type="button" className="secondary-btn" onClick={closeVoicePopup}>Cancel</button>
                          <button
                            type="button"
                            className="primary-btn"
                            onClick={() => saveVoice(char.id)}
                            disabled={savingVoice}
                          >
                            {savingVoice ? '⏳ Saving...' : 'Save voice'}
                          </button>
                        </div>
                      </div>
                    )}
                  </div>
                </div>
              );
            }

            return (
              <div
                key={msg.id || idx}
                className={`message${isUser && !isNarration ? ' user-message' : ''}${isNarration ? ' narration-message' : ''}${isNarrator ? ' narrator-message' : ''}`}
              >
                <div className="message-header">
                  <div className="message-author">
                    {isNarration ? (
                      <>
                        <div className="avatar narration-avatar">✍️</div>
                        <strong>Narration</strong>
                      </>
                    ) : isUser ? (
                      <>
                        <div className="avatar user-avatar">You</div>
                        <strong>You</strong>
                      </>
                    ) : (
                      <>
                        <div className="avatar narrator-avatar">📖</div>
                        <strong>Narrator</strong>
                      </>
                    )}
                  </div>
                  {msg.timestamp && (
                    <span className="message-time">{formatTime(msg.timestamp)}</span>
                  )}
                </div>

                <div className="message-content">{msg.content}</div>

                {isNarrator && (
                  <div className="message-actions">
                    <button
                      className="icon-btn"
                      onClick={() => playNarratorAudio(msg.content, msg.id)}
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

        <div className="input-area">
          <div className="mode-toggle">
            <button
              type="button"
              className={`mode-btn${mode === 'dialogue' ? ' mode-btn--active' : ''}`}
              onClick={() => mode !== 'dialogue' && toggleMode()}
            >
              💬 Dialogue
            </button>
            <button
              type="button"
              className={`mode-btn${mode === 'narration' ? ' mode-btn--active' : ''}`}
              onClick={() => mode !== 'narration' && toggleMode()}
            >
              ✍️ Narration
            </button>
          </div>
          <form className="message-input" onSubmit={sendMessage}>
            <input
              type="text"
              value={userMessage}
              onChange={e => setUserMessage(e.target.value)}
              placeholder={mode === 'narration'
                ? 'Describe a story event or scene change...'
                : 'Type your message...'}
              disabled={sending}
            />
            <button
              type="submit"
              className="primary-btn"
              disabled={sending || !userMessage.trim()}
            >
              {sending ? '⏳' : '📤'}
            </button>
          </form>
        </div>
      </div>
    </div>
  );
}

export default ChatPage;
