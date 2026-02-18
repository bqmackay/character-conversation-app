from sqlalchemy import Column, String, Integer, Text, ForeignKey, TIMESTAMP, Enum, JSON
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship
from database import Base
import uuid
from datetime import datetime
import enum

class SpeakerType(str, enum.Enum):
    NARRATOR = "narrator"
    CHARACTER = "character"
    USER = "user"

class Book(Base):
    __tablename__ = "books"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    title = Column(Text, nullable=False)
    created_at = Column(TIMESTAMP, default=datetime.utcnow)
    
    chapters = relationship("Chapter", back_populates="book", cascade="all, delete-orphan")
    characters = relationship("Character", back_populates="book", cascade="all, delete-orphan")
    sessions = relationship("Session", back_populates="book", cascade="all, delete-orphan")

class Chapter(Base):
    __tablename__ = "chapters"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    book_id = Column(UUID(as_uuid=True), ForeignKey("books.id"), nullable=False)
    chapter_number = Column(Integer, nullable=False)
    title = Column(Text)
    text = Column(Text, nullable=False)
    
    book = relationship("Book", back_populates="chapters")

class Character(Base):
    __tablename__ = "characters"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    book_id = Column(UUID(as_uuid=True), ForeignKey("books.id"), nullable=False)
    name = Column(Text, nullable=False)
    voice_id = Column(Text)
    voice_description = Column(Text)
    base_description = Column(Text)
    
    book = relationship("Book", back_populates="characters")
    profiles = relationship("CharacterProfile", back_populates="character", cascade="all, delete-orphan")
    portraits = relationship("CharacterPortrait", back_populates="character", cascade="all, delete-orphan")

class CharacterProfile(Base):
    __tablename__ = "character_profiles"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    character_id = Column(UUID(as_uuid=True), ForeignKey("characters.id"), nullable=False)
    chapter_number = Column(Integer, nullable=False)
    chapter_delta = Column(JSONB)
    cumulative_profile = Column(JSONB)
    
    character = relationship("Character", back_populates="profiles")

class CharacterPortrait(Base):
    __tablename__ = "character_portraits"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    character_id = Column(UUID(as_uuid=True), ForeignKey("characters.id"), nullable=False)
    expression = Column(Text, nullable=False)
    image_path = Column(Text)
    generation_prompt = Column(Text)
    
    character = relationship("Character", back_populates="portraits")

class Session(Base):
    __tablename__ = "sessions"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    book_id = Column(UUID(as_uuid=True), ForeignKey("books.id"), nullable=False)
    scenario_description = Column(Text)
    narrator_system_prompt = Column(Text)
    max_chapter = Column(Integer)
    state = Column(JSONB)
    created_at = Column(TIMESTAMP, default=datetime.utcnow)
    ended_at = Column(TIMESTAMP)
    
    book = relationship("Book", back_populates="sessions")
    messages = relationship("Message", back_populates="session", cascade="all, delete-orphan")

class Message(Base):
    __tablename__ = "messages"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    session_id = Column(UUID(as_uuid=True), ForeignKey("sessions.id"), nullable=False)
    speaker_type = Column(Enum(SpeakerType), nullable=False)
    speaker_id = Column(UUID(as_uuid=True), ForeignKey("characters.id"))
    content = Column(Text, nullable=False)
    audio_url = Column(Text)
    emotion = Column(Text)
    sequence_number = Column(Integer, nullable=False)
    created_at = Column(TIMESTAMP, default=datetime.utcnow)
    
    session = relationship("Session", back_populates="messages")
