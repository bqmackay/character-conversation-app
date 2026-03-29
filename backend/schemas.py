from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
from uuid import UUID

# Character Profile Schema
class CharacterProfileSchema(BaseModel):
    name: str
    aliases: List[str] = []
    title: Optional[str] = None
    physical_description: str
    appearance_changes: Optional[str] = None
    personality_traits: List[str]
    emotional_state: str
    relationships: Dict[str, str] = {}
    key_knowledge: List[str]
    speech_patterns: Dict[str, Any] = Field(default_factory=dict)
    notable_quotes: List[str] = []
    narrative_arc_position: str
    motivations: List[str]
    goals: List[str]

class CharacterProfileDelta(BaseModel):
    changes_summary: str
    updated_fields: Dict[str, Any]

# API Request/Response Models
class BookCreate(BaseModel):
    title: str
    full_text: str
    character_names: List[str]

class ChapterCreate(BaseModel):
    chapter_number: int
    title: Optional[str]
    text: str

class CharacterResponse(BaseModel):
    id: UUID
    name: str
    base_description: Optional[str]
    voice_id: Optional[str]
    
    class Config:
        from_attributes = True

class ExtractionProgress(BaseModel):
    book_id: UUID
    total_chapters: int
    processed_chapters: int
    current_chapter: Optional[int]
    status: str
    characters: List[CharacterResponse]
    error: Optional[str] = None

class ProfileResponse(BaseModel):
    id: UUID
    character_id: UUID
    chapter_number: int
    cumulative_profile: Dict[str, Any]
    
    class Config:
        from_attributes = True

# Conversation Models
class ConversationCreate(BaseModel):
    book_id: str
    scenario: str
    character_ids: List[str]
    max_chapter: Optional[int] = None
    player_character_description: Optional[str] = None

class UserMessageCreate(BaseModel):
    message: str
    mode: str = "dialogue"  # "dialogue" | "narration"

class NarratorDecision(BaseModel):
    action: str  # "character_speaks", "user_prompt", "scene_description"
    character_name: Optional[str] = None
    scene_context: str
    prompt_hint: Optional[str] = None
    prompt_to_user: Optional[str] = None

class CharacterMessage(BaseModel):
    character_name: str
    content: str
    emotion: str

class SessionCreate(BaseModel):
    book_id: UUID
    scenario_description: str
    max_chapter: int
    participating_characters: List[str]

class UserMessage(BaseModel):
    content: str
