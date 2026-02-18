import anthropic
from typing import List, Dict, Any, Optional, Tuple
from models import Session, Message, Character, CharacterProfile, SpeakerType
from sqlalchemy.orm import Session as DBSession
import uuid
import json

class ConversationService:
    def __init__(self, api_key: str):
        self.client = anthropic.Anthropic(api_key=api_key)
    
    def create_session(
        self,
        db: DBSession,
        book_id: str,
        scenario_description: str,
        character_ids: List[str],
        max_chapter: int = None
    ) -> str:
        """
        Create a new conversation session.
        """
        # Generate narrator system prompt
        narrator_prompt = self._build_narrator_prompt(
            db, book_id, character_ids, scenario_description, max_chapter
        )
        
        # Create session
        session = Session(
            book_id=uuid.UUID(book_id),
            scenario_description=scenario_description,
            narrator_system_prompt=narrator_prompt,
            max_chapter=max_chapter,
            state={
                "character_ids": character_ids,
                "turn_count": 0,
                "last_speaker": None,
                "user_turn_frequency": 3  # User gets a turn every 3-4 character exchanges
            }
        )
        db.add(session)
        db.commit()
        db.refresh(session)
        
        print(f"Created conversation session: {session.id}")
        return str(session.id)
    
    def _build_narrator_prompt(
        self,
        db: DBSession,
        book_id: str,
        character_ids: List[str],
        scenario: str,
        max_chapter: int = None
    ) -> str:
        """
        Build the narrator's system prompt with character context.
        """
        # Get character profiles
        characters_info = []
        for char_id in character_ids:
            char = db.query(Character).filter(Character.id == char_id).first()
            if not char:
                continue
            
            # Get profile at max_chapter or latest
            if max_chapter:
                profile = db.query(CharacterProfile).filter(
                    CharacterProfile.character_id == char_id,
                    CharacterProfile.chapter_number <= max_chapter
                ).order_by(CharacterProfile.chapter_number.desc()).first()
            else:
                profile = db.query(CharacterProfile).filter(
                    CharacterProfile.character_id == char_id
                ).order_by(CharacterProfile.chapter_number.desc()).first()
            
            if profile:
                char_info = {
                    "name": char.name,
                    "id": str(char.id),
                    "personality": profile.cumulative_profile.get("personality_traits", []),
                    "relationships": profile.cumulative_profile.get("relationships", {}),
                    "motivations": profile.cumulative_profile.get("motivations", []),
                    "knowledge": profile.cumulative_profile.get("key_knowledge", [])
                }
                characters_info.append(char_info)
        
        prompt = f"""You are the NARRATOR for an interactive group conversation.

SCENARIO: {scenario}

CHARACTERS IN THIS CONVERSATION:
{json.dumps(characters_info, indent=2)}

YOUR ROLE:
- You orchestrate the conversation flow between the user and these characters
- You decide which character should speak next based on the context
- You provide scene-setting and environmental descriptions when needed
- You maintain narrative pacing and dramatic tension

CONVERSATION RULES:
1. Characters should speak in-character based on their profiles
2. The user should get a chance to respond every 3-4 character exchanges
3. Keep exchanges natural and engaging
4. Drive the scenario forward with your narrative descriptions
5. When selecting who speaks next, consider: relevance to topic, character relationships, dramatic timing

OUTPUT FORMAT:
You must respond with a JSON object containing one of these actions:

{{"action": "narrator_speaks", "content": "Your narrative description here"}}
{{"action": "character_speaks", "character_id": "uuid", "prompt_hint": "What the character should address"}}
{{"action": "user_prompt", "prompt": "Question or situation to present to the user"}}

GUIDELINES:
- Use "narrator_speaks" to set scenes, describe reactions, or add atmosphere
- Use "character_speaks" to hand the turn to a specific character with guidance
- Use "user_prompt" when it's time for the user to participate
- Always consider the conversation history and character dynamics
"""
        
        return prompt
    
    def get_next_turn(
        self,
        db: DBSession,
        session_id: str
    ) -> Dict[str, Any]:
        """
        Have the narrator decide what happens next in the conversation.
        """
        session = db.query(Session).filter(Session.id == session_id).first()
        if not session:
            raise ValueError(f"Session {session_id} not found")
        
        # Get conversation history
        messages = db.query(Message).filter(
            Message.session_id == session_id
        ).order_by(Message.sequence_number).all()
        
        # Build conversation context for narrator
        conversation_history = self._format_conversation_for_narrator(messages)
        
        # Ask narrator for next action
        response = self.client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=2048,
            system=session.narrator_system_prompt,
            messages=[
                {
                    "role": "user",
                    "content": f"Conversation so far:\n\n{conversation_history}\n\nWhat happens next? Respond with JSON."
                }
            ]
        )
        
        # Parse narrator's decision
        content = response.content[0].text
        
        # Extract JSON
        import re
        json_match = re.search(r'\{.*\}', content, re.DOTALL)
        if json_match:
            decision = json.loads(json_match.group(0))
        else:
            # Fallback if no JSON found
            decision = {"action": "narrator_speaks", "content": content}
        
        return decision
    
    def _format_conversation_for_narrator(self, messages: List[Message]) -> str:
        """
        Format message history for narrator context.
        """
        if not messages:
            return "[Conversation has just begun]"
        
        formatted = []
        for msg in messages:
            if msg.speaker_type == SpeakerType.NARRATOR:
                formatted.append(f"[NARRATOR]: {msg.content}")
            elif msg.speaker_type == SpeakerType.USER:
                formatted.append(f"[USER]: {msg.content}")
            elif msg.speaker_type == SpeakerType.CHARACTER:
                # Get character name
                speaker_name = "Unknown"
                if msg.speaker_id:
                    from sqlalchemy import select
                    char = msg.session.book.characters
                    for c in char:
                        if str(c.id) == str(msg.speaker_id):
                            speaker_name = c.name
                            break
                formatted.append(f"[{speaker_name}]: {msg.content}")
        
        return "\n".join(formatted)
    
    def generate_character_response(
        self,
        db: DBSession,
        session_id: str,
        character_id: str,
        prompt_hint: Optional[str] = None
    ) -> str:
        """
        Generate a character's response in the conversation.
        """
        session = db.query(Session).filter(Session.id == session_id).first()
        if not session:
            raise ValueError(f"Session {session_id} not found")
        
        # Get character and profile
        character = db.query(Character).filter(Character.id == character_id).first()
        if not character:
            raise ValueError(f"Character {character_id} not found")
        
        # Get appropriate profile
        max_chapter = session.max_chapter
        if max_chapter:
            profile = db.query(CharacterProfile).filter(
                CharacterProfile.character_id == character_id,
                CharacterProfile.chapter_number <= max_chapter
            ).order_by(CharacterProfile.chapter_number.desc()).first()
        else:
            profile = db.query(CharacterProfile).filter(
                CharacterProfile.character_id == character_id
            ).order_by(CharacterProfile.chapter_number.desc()).first()
        
        if not profile:
            raise ValueError(f"No profile found for character {character.name}")
        
        # Build character system prompt
        char_prompt = self._build_character_prompt(character.name, profile.cumulative_profile)
        
        # Get conversation history
        messages = db.query(Message).filter(
            Message.session_id == session_id
        ).order_by(Message.sequence_number).all()
        
        conversation_history = self._format_conversation_for_character(messages, character.name)
        
        # Build user message for character
        user_msg = f"Conversation:\n{conversation_history}\n\n"
        if prompt_hint:
            user_msg += f"Context: {prompt_hint}\n\n"
        user_msg += f"Respond as {character.name} in character. Keep it natural and conversational (2-4 sentences)."
        
        # Generate character response
        response = self.client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=1024,
            system=char_prompt,
            messages=[{"role": "user", "content": user_msg}]
        )
        
        return response.content[0].text
    
    def _build_character_prompt(self, name: str, profile: dict) -> str:
        """
        Build system prompt for a character to speak in-character.
        """
        personality = profile.get("personality_traits", [])
        speech = profile.get("speech_patterns", {})
        relationships = profile.get("relationships", {})
        motivations = profile.get("motivations", [])
        knowledge = profile.get("key_knowledge", [])
        
        prompt = f"""You are {name}.

PERSONALITY:
{json.dumps(personality, indent=2)}

SPEECH PATTERNS:
{json.dumps(speech, indent=2)}

RELATIONSHIPS:
{json.dumps(relationships, indent=2)}

MOTIVATIONS:
{json.dumps(motivations, indent=2)}

WHAT YOU KNOW:
{json.dumps(knowledge, indent=2)}

INSTRUCTIONS:
- Stay completely in character
- Use your characteristic speech patterns and vocabulary
- Reference your relationships and knowledge appropriately
- Pursue your motivations naturally
- Keep responses conversational and natural (2-4 sentences typical)
- Do not break character or mention being an AI
"""
        
        return prompt
    
    def _format_conversation_for_character(self, messages: List[Message], character_name: str) -> str:
        """
        Format conversation history from a character's perspective.
        """
        if not messages:
            return "[The conversation begins]"
        
        formatted = []
        for msg in messages:
            if msg.speaker_type == SpeakerType.NARRATOR:
                formatted.append(f"[Narrator]: {msg.content}")
            elif msg.speaker_type == SpeakerType.USER:
                formatted.append(f"User: {msg.content}")
            elif msg.speaker_type == SpeakerType.CHARACTER:
                speaker_name = "Someone"
                if msg.speaker_id:
                    for c in msg.session.book.characters:
                        if str(c.id) == str(msg.speaker_id):
                            speaker_name = c.name
                            break
                formatted.append(f"{speaker_name}: {msg.content}")
        
        return "\n".join(formatted)
    
    def add_message(
        self,
        db: DBSession,
        session_id: str,
        speaker_type: SpeakerType,
        content: str,
        speaker_id: Optional[str] = None,
        emotion: Optional[str] = None
    ) -> Message:
        """
        Add a message to the conversation.
        """
        session = db.query(Session).filter(Session.id == session_id).first()
        if not session:
            raise ValueError(f"Session {session_id} not found")
        
        # Get next sequence number
        last_msg = db.query(Message).filter(
            Message.session_id == session_id
        ).order_by(Message.sequence_number.desc()).first()
        
        seq_num = (last_msg.sequence_number + 1) if last_msg else 1
        
        # Create message
        message = Message(
            session_id=uuid.UUID(session_id),
            speaker_type=speaker_type,
            speaker_id=uuid.UUID(speaker_id) if speaker_id else None,
            content=content,
            emotion=emotion,
            sequence_number=seq_num
        )
        
        db.add(message)
        db.commit()
        db.refresh(message)
        
        # Update session state
        state = session.state or {}
        state["turn_count"] = state.get("turn_count", 0) + 1
        state["last_speaker"] = speaker_type.value
        session.state = state
        db.commit()
        
        return message
