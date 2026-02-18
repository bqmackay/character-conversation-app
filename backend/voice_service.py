import elevenlabs
from elevenlabs import VoiceSettings
import os
from typing import Optional
from models import Character, CharacterProfile
from sqlalchemy.orm import Session

class VoiceService:
    def __init__(self, api_key: str):
        elevenlabs.set_api_key(api_key)
        self.api_key = api_key
    
    def create_character_voice(
        self,
        db: Session,
        character_id: str,
        voice_description: Optional[str] = None
    ) -> str:
        """
        Create or assign a voice for a character based on their profile.
        Returns the voice_id.
        """
        # Get character and their latest profile
        character = db.query(Character).filter(Character.id == character_id).first()
        if not character:
            raise ValueError(f"Character {character_id} not found")
        
        # Get latest profile
        latest_profile = db.query(CharacterProfile).filter(
            CharacterProfile.character_id == character_id
        ).order_by(CharacterProfile.chapter_number.desc()).first()
        
        if not latest_profile:
            raise ValueError(f"No profile found for character {character.name}")
        
        # Build voice description from profile
        if not voice_description:
            voice_description = self._build_voice_description(
                character.name,
                latest_profile.cumulative_profile
            )
        
        print(f"Creating voice for {character.name}")
        print(f"Voice description: {voice_description}")
        
        # Select a matching voice from ElevenLabs library
        voice_id = self._select_matching_voice(voice_description, character.name)
        
        # Update character with voice info
        character.voice_id = voice_id
        character.voice_description = voice_description
        db.commit()
        
        print(f"Voice assigned: {voice_id}")
        return voice_id
    
    def _select_matching_voice(self, description: str, character_name: str) -> str:
        """
        Select a pre-made voice that matches the description.
        Using ElevenLabs pre-made voice IDs.
        """
        description_lower = description.lower()
        name_lower = character_name.lower()
        
        # British male voices (good for Sherlock Holmes types)
        if "british" in description_lower or "sherlock" in name_lower or "analytical" in description_lower:
            return "pNInz6obpgDQGcFmaJgB"  # Adam - deep, authoritative
        
        # Friendly male voices (good for Watson types)
        if "watson" in name_lower or "cheerful" in description_lower or "warm" in description_lower:
            return "TxGEqnHWrfWFTfGW9XjX"  # Josh - friendly, warm
        
        # Female voices
        if "female" in description_lower or "woman" in description_lower:
            return "EXAVITQu4vr4xnSDxMaL"  # Bella - soft, friendly
        
        # Default: use a neutral male voice
        return "pNInz6obpgDQGcFmaJgB"  # Adam
    
    def _build_voice_description(
        self,
        character_name: str,
        profile_data: dict
    ) -> str:
        """
        Build a voice description from character profile.
        """
        parts = []
        
        # Start with name
        parts.append(f"Voice for {character_name}:")
        
        # Add personality traits
        personality = profile_data.get("personality_traits", [])
        if personality:
            parts.append(f"Personality: {', '.join(personality[:3])}")
        
        # Add speech patterns
        speech = profile_data.get("speech_patterns", {})
        if speech:
            vocab = speech.get("vocabulary_level", "")
            if vocab:
                parts.append(f"Vocabulary: {vocab}")
            
            structure = speech.get("sentence_structure", "")
            if structure:
                parts.append(f"Speech style: {structure}")
        
        # Infer voice characteristics from personality
        if personality:
            traits_lower = [t.lower() for t in personality]
            
            if any(word in traits_lower for word in ["analytical", "intellectual", "logical"]):
                parts.append("Tone: measured, thoughtful")
            
            if any(word in traits_lower for word in ["cheerful", "friendly", "warm"]):
                parts.append("Tone: warm, friendly")
            
            if any(word in traits_lower for word in ["serious", "stern", "grave"]):
                parts.append("Tone: serious, authoritative")
        
        return " | ".join(parts)
    
    def generate_speech(
        self,
        db: Session,
        character_id: str,
        text: str,
        output_path: Optional[str] = None
    ) -> bytes:
        """
        Generate speech audio for a character's dialogue.
        Returns audio bytes.
        """
        # Get character
        character = db.query(Character).filter(Character.id == character_id).first()
        if not character:
            raise ValueError(f"Character {character_id} not found")
        
        if not character.voice_id:
            raise ValueError(f"Character {character.name} doesn't have a voice assigned yet")
        
        print(f"Generating speech for {character.name}: {text[:50]}...")
        
        # Generate audio using ElevenLabs
        audio_generator = elevenlabs.generate(
            text=text,
            voice=character.voice_id,
            model="eleven_multilingual_v2"
        )
        
        # Convert generator to bytes
        audio_bytes = b"".join(audio_generator)
        
        # Optionally save to file
        if output_path:
            with open(output_path, "wb") as f:
                f.write(audio_bytes)
            print(f"Audio saved to {output_path}")
        
        return audio_bytes
    
    def test_voice(
        self,
        db: Session,
        character_id: str,
        test_text: Optional[str] = None
    ) -> bytes:
        """
        Generate a test audio sample for a character.
        """
        character = db.query(Character).filter(Character.id == character_id).first()
        if not character:
            raise ValueError(f"Character {character_id} not found")
        
        # Get a sample quote from their profile if available
        if not test_text:
            latest_profile = db.query(CharacterProfile).filter(
                CharacterProfile.character_id == character_id
            ).order_by(CharacterProfile.chapter_number.desc()).first()
            
            if latest_profile and latest_profile.cumulative_profile.get("notable_quotes"):
                quotes = latest_profile.cumulative_profile["notable_quotes"]
                test_text = quotes[0] if quotes else None
        
        # Fallback test text
        if not test_text:
            test_text = f"Hello, I am {character.name}. It is a pleasure to make your acquaintance."
        
        return self.generate_speech(db, character_id, test_text)
