import React, { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import axios from 'axios';

function listToText(arr) {
  return Array.isArray(arr) ? arr.join('\n') : (arr || '');
}

function textToList(text) {
  return text.split('\n').map(s => s.trim()).filter(Boolean);
}

function CharacterPage() {
  const { bookId, characterId } = useParams();
  const navigate = useNavigate();
  const [character, setCharacter] = useState(null);
  const [portraits, setPortraits] = useState([]);
  const [loading, setLoading] = useState(true);
  const [voiceConfigOpen, setVoiceConfigOpen] = useState(false);
  const [selectedVoiceName, setSelectedVoiceName] = useState('');
  const [creatingVoice, setCreatingVoice] = useState(false);
  const [kokoroVoices, setKokoroVoices] = useState([]);
  const [generatingPortrait, setGeneratingPortrait] = useState(false);
  const [editMode, setEditMode] = useState(false);
  const [editData, setEditData] = useState(null);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    loadAll();
    axios.get('/kokoro/voices').then(r => setKokoroVoices(r.data.voices || [])).catch(() => {});
  }, [characterId]); // eslint-disable-line react-hooks/exhaustive-deps

  const loadAll = async () => {
    try {
      const [charRes, portraitsRes] = await Promise.all([
        axios.get(`/characters/${characterId}`),
        axios.get(`/characters/${characterId}/portraits`),
      ]);
      setCharacter(charRes.data);
      setPortraits(portraitsRes.data);
    } catch (err) {
      console.error('Error loading character:', err);
    } finally {
      setLoading(false);
    }
  };

  const openEdit = () => {
    const p = character.latest_profile || {};
    setEditData({
      name: character.name || '',
      base_description: character.base_description || '',
      physical_description: p.physical_description || '',
      personality_traits: listToText(p.personality_traits),
      emotional_state: p.emotional_state || '',
      motivations: listToText(p.motivations),
      goals: listToText(p.goals),
      key_knowledge: listToText(p.key_knowledge),
      narrative_arc_position: p.narrative_arc_position || '',
      notable_quotes: listToText(p.notable_quotes),
    });
    setEditMode(true);
  };

  const cancelEdit = () => {
    setEditMode(false);
    setEditData(null);
  };

  const saveEdit = async () => {
    setSaving(true);
    try {
      const profileFields = {};
      if (editData.physical_description) profileFields.physical_description = editData.physical_description;
      if (editData.personality_traits) profileFields.personality_traits = textToList(editData.personality_traits);
      if (editData.emotional_state) profileFields.emotional_state = editData.emotional_state;
      if (editData.motivations) profileFields.motivations = textToList(editData.motivations);
      if (editData.goals) profileFields.goals = textToList(editData.goals);
      if (editData.key_knowledge) profileFields.key_knowledge = textToList(editData.key_knowledge);
      if (editData.narrative_arc_position) profileFields.narrative_arc_position = editData.narrative_arc_position;
      if (editData.notable_quotes) profileFields.notable_quotes = textToList(editData.notable_quotes);

      const payload = {
        name: editData.name,
        base_description: editData.base_description,
      };
      if (Object.keys(profileFields).length > 0) payload.profile = profileFields;

      const res = await axios.patch(`/characters/${characterId}`, payload);
      setCharacter(res.data);
      setEditMode(false);
      setEditData(null);
    } catch (err) {
      alert('Failed to save: ' + (err.response?.data?.detail || err.message));
    } finally {
      setSaving(false);
    }
  };

  const generatePortrait = async () => {
    setGeneratingPortrait(true);
    try {
      await axios.post(`/characters/${characterId}/portraits/generate-all`);
      const res = await axios.get(`/characters/${characterId}/portraits`);
      setPortraits(res.data);
    } catch (err) {
      alert('Failed to generate portraits: ' + err.message);
    } finally {
      setGeneratingPortrait(false);
    }
  };

  const openVoiceConfig = () => {
    setSelectedVoiceName('');
    setVoiceConfigOpen(true);
  };

  const assignVoice = async () => {
    setCreatingVoice(true);
    try {
      const body = selectedVoiceName ? { voice_name: selectedVoiceName } : {};
      const res = await axios.post(`/characters/${characterId}/voice`, body);
      setCharacter(prev => ({ ...prev, voice_id: res.data.voice_id }));
      setVoiceConfigOpen(false);
    } catch (err) {
      alert('Failed to assign voice: ' + (err.response?.data?.detail || err.message));
    } finally {
      setCreatingVoice(false);
    }
  };

  const groupedVoices = {
    'American Female': kokoroVoices.filter(v => v.voice_id.startsWith('af_')),
    'American Male':   kokoroVoices.filter(v => v.voice_id.startsWith('am_')),
    'British Female':  kokoroVoices.filter(v => v.voice_id.startsWith('bf_')),
    'British Male':    kokoroVoices.filter(v => v.voice_id.startsWith('bm_')),
  };

  if (loading) return <div className="page"><p className="loading-text">Loading...</p></div>;
  if (!character) return <div className="page"><p>Character not found.</p></div>;

  const profile = character.latest_profile || {};

  return (
    <div className="page">
      <div className="page-header">
        <button className="back-btn" onClick={() => navigate(`/books/${bookId}`)}>‹ Book</button>
        <h1>{character.name}</h1>
        <div className="header-actions">
          {!editMode && (
            <button className="secondary-btn" onClick={openEdit}>✏️ Edit profile</button>
          )}
        </div>
      </div>

      {/* Edit form */}
      {editMode && editData && (
        <section className="detail-section edit-panel">
          <div className="section-row">
            <h2>Edit Character Profile</h2>
            <div className="section-actions">
              <button className="secondary-btn" onClick={cancelEdit} disabled={saving}>Cancel</button>
              <button className="primary-btn" onClick={saveEdit} disabled={saving}>
                {saving ? '⏳ Saving...' : '✓ Save changes'}
              </button>
            </div>
          </div>

          <div className="edit-grid">
            <div className="edit-field">
              <label>Name</label>
              <input
                type="text"
                value={editData.name}
                onChange={e => setEditData(p => ({ ...p, name: e.target.value }))}
              />
            </div>

            <div className="edit-field edit-field--full">
              <label>Base description</label>
              <textarea
                rows={3}
                value={editData.base_description}
                onChange={e => setEditData(p => ({ ...p, base_description: e.target.value }))}
              />
            </div>

            <div className="edit-field edit-field--full">
              <label>Physical description</label>
              <textarea
                rows={3}
                value={editData.physical_description}
                onChange={e => setEditData(p => ({ ...p, physical_description: e.target.value }))}
              />
            </div>

            <div className="edit-field">
              <label>Emotional state</label>
              <input
                type="text"
                value={editData.emotional_state}
                onChange={e => setEditData(p => ({ ...p, emotional_state: e.target.value }))}
              />
            </div>

            <div className="edit-field">
              <label>Narrative arc position</label>
              <input
                type="text"
                value={editData.narrative_arc_position}
                onChange={e => setEditData(p => ({ ...p, narrative_arc_position: e.target.value }))}
              />
            </div>

            <div className="edit-field">
              <label>Personality traits <small>(one per line)</small></label>
              <textarea
                rows={5}
                value={editData.personality_traits}
                onChange={e => setEditData(p => ({ ...p, personality_traits: e.target.value }))}
              />
            </div>

            <div className="edit-field">
              <label>Motivations <small>(one per line)</small></label>
              <textarea
                rows={5}
                value={editData.motivations}
                onChange={e => setEditData(p => ({ ...p, motivations: e.target.value }))}
              />
            </div>

            <div className="edit-field">
              <label>Goals <small>(one per line)</small></label>
              <textarea
                rows={5}
                value={editData.goals}
                onChange={e => setEditData(p => ({ ...p, goals: e.target.value }))}
              />
            </div>

            <div className="edit-field">
              <label>Key knowledge <small>(one per line)</small></label>
              <textarea
                rows={5}
                value={editData.key_knowledge}
                onChange={e => setEditData(p => ({ ...p, key_knowledge: e.target.value }))}
              />
            </div>

            <div className="edit-field edit-field--full">
              <label>Notable quotes <small>(one per line)</small></label>
              <textarea
                rows={4}
                value={editData.notable_quotes}
                onChange={e => setEditData(p => ({ ...p, notable_quotes: e.target.value }))}
              />
            </div>
          </div>
        </section>
      )}

      {/* Portraits section */}
      <section className="detail-section">
        <div className="section-row">
          <h2>Portraits <span className="count-badge">{portraits.length}</span></h2>
          <div className="section-actions">
            <button
              className="secondary-btn"
              onClick={generatePortrait}
              disabled={generatingPortrait}
            >
              {generatingPortrait ? '⏳ Generating all portraits...' : '🎨 Generate portraits'}
            </button>
            <button
              className={`secondary-btn${voiceConfigOpen ? ' active' : ''}`}
              onClick={() => voiceConfigOpen ? setVoiceConfigOpen(false) : openVoiceConfig()}
            >
              🔊 {character.voice_id ? 'Change voice' : 'Set up voice'}
            </button>
            {character.voice_id && !voiceConfigOpen && (
              <span className="voice-status">✅ Voice assigned</span>
            )}
          </div>
        </div>

        {voiceConfigOpen && (
          <div className="voice-config-panel">
            <h3>Configure Kokoro voice for {character.name}</h3>
            <div className="form-group">
              <label>Voice</label>
              <select
                value={selectedVoiceName}
                onChange={e => setSelectedVoiceName(e.target.value)}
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
              <small>Leave on "Auto-select" to pick the best match based on the character's personality and speech patterns.</small>
            </div>

            <div className="voice-config-actions">
              <button className="secondary-btn" onClick={() => setVoiceConfigOpen(false)}>Cancel</button>
              <button
                className="primary-btn"
                onClick={assignVoice}
                disabled={creatingVoice}
              >
                {creatingVoice ? '⏳ Assigning...' : '✓ Assign voice'}
              </button>
            </div>
          </div>
        )}

        {portraits.length === 0 ? (
          <div className="empty-state">
            <p>No portraits yet.</p>
            <p>Click "Generate portrait" to create one.</p>
          </div>
        ) : (
          <div className="portraits-gallery">
            {portraits.map(portrait => (
              <div key={portrait.id} className="portrait-item">
                <img
                  src={portrait.image_url}
                  alt={`${character.name} - ${portrait.expression}`}
                />
                <div className="portrait-info">
                  <h4>{portrait.expression}</h4>
                </div>
              </div>
            ))}
          </div>
        )}
      </section>

      {/* Character profile (view mode) */}
      {!editMode && (
        <section className="detail-section">
          <h2>Profile</h2>
          <div className="character-details">
            {character.base_description && (
              <p className="description">{character.base_description}</p>
            )}
            {character.latest_profile_chapter != null && (
              <p className="profile-chapter-note">Profile as of chapter {character.latest_profile_chapter}</p>
            )}
            {profile.physical_description && (
              <div className="profile-field">
                <strong>Physical description</strong>
                <p>{profile.physical_description}</p>
              </div>
            )}
            {profile.emotional_state && (
              <div className="profile-field">
                <strong>Emotional state</strong>
                <p>{profile.emotional_state}</p>
              </div>
            )}
            {profile.narrative_arc_position && (
              <div className="profile-field">
                <strong>Narrative arc</strong>
                <p>{profile.narrative_arc_position}</p>
              </div>
            )}
            {profile.personality_traits?.length > 0 && (
              <div className="profile-field">
                <strong>Personality traits</strong>
                <ul>{profile.personality_traits.map((t, i) => <li key={i}>{t}</li>)}</ul>
              </div>
            )}
            {profile.motivations?.length > 0 && (
              <div className="profile-field">
                <strong>Motivations</strong>
                <ul>{profile.motivations.map((m, i) => <li key={i}>{m}</li>)}</ul>
              </div>
            )}
            {profile.goals?.length > 0 && (
              <div className="profile-field">
                <strong>Goals</strong>
                <ul>{profile.goals.map((g, i) => <li key={i}>{g}</li>)}</ul>
              </div>
            )}
            {profile.key_knowledge?.length > 0 && (
              <div className="profile-field">
                <strong>Key knowledge</strong>
                <ul>{profile.key_knowledge.map((k, i) => <li key={i}>{k}</li>)}</ul>
              </div>
            )}
            {profile.notable_quotes?.length > 0 && (
              <div className="profile-field">
                <strong>Notable quotes</strong>
                <ul>{profile.notable_quotes.map((q, i) => <li key={i}>"{q}"</li>)}</ul>
              </div>
            )}
          </div>
        </section>
      )}
    </div>
  );
}

export default CharacterPage;
