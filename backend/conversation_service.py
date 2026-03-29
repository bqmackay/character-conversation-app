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

CONVERSATION MODES:
The user may write in one of two modes (tagged in the conversation history):
- [USER]: Dialogue mode — the user is speaking in-character as themselves inside the scene. Characters should respond to them directly.
- [NARRATION]: Narration mode — the user is acting as a co-author, describing story events, scene changes, or directing the plot. Treat this as a story direction: incorporate it into the scene and have characters react accordingly. Do NOT have characters respond to the user directly.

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
                prefix = "[NARRATION]" if msg.emotion == "narration" else "[USER]"
                formatted.append(f"{prefix}: {msg.content}")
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
    ) -> List[Dict[str, str]]:
        """
        Generate a character's response in the conversation.
        Returns a list of resolved segments, each being either:
          {"type": "narrator", "content": str}
          {"type": "character", "character_id": str, "content": str}
        """
        session = db.query(Session).filter(Session.id == session_id).first()
        if not session:
            raise ValueError(f"Session {session_id} not found")

        # Get the primary character and their profile
        character = db.query(Character).filter(Character.id == character_id).first()
        if not character:
            raise ValueError(f"Character {character_id} not found")

        max_chapter = session.max_chapter

        def get_profile(cid):
            if max_chapter:
                return db.query(CharacterProfile).filter(
                    CharacterProfile.character_id == cid,
                    CharacterProfile.chapter_number <= max_chapter
                ).order_by(CharacterProfile.chapter_number.desc()).first()
            return db.query(CharacterProfile).filter(
                CharacterProfile.character_id == cid
            ).order_by(CharacterProfile.chapter_number.desc()).first()

        profile = get_profile(character_id)
        if not profile:
            raise ValueError(f"No profile found for character {character.name}")

        # Build name→id map and scene character list for all characters in the session
        all_character_ids = session.state.get("character_ids", []) if session.state else [character_id]
        name_to_id: Dict[str, str] = {}
        scene_characters = []
        for cid in all_character_ids:
            c = db.query(Character).filter(Character.id == cid).first()
            if not c:
                continue
            name_to_id[c.name] = str(c.id)
            p = get_profile(cid)
            scene_characters.append({
                "name": c.name,
                "id": str(c.id),
                "personality": p.cumulative_profile.get("personality_traits", []) if p else [],
                "is_primary": str(c.id) == character_id,
            })

        char_prompt = self._build_character_prompt(
            character.name, profile.cumulative_profile, scene_characters
        )

        messages = db.query(Message).filter(
            Message.session_id == session_id
        ).order_by(Message.sequence_number).all()
        conversation_history = self._format_conversation_for_character(messages, character.name)

        user_msg = f"Conversation:\n{conversation_history}\n\n"
        if prompt_hint:
            user_msg += f"Context: {prompt_hint}\n\n"
        user_msg += f"Respond as {character.name} (and any other present characters as natural)."

        # Tool definition — forces structured output at the API level
        valid_speakers = list(name_to_id.keys()) + ["narrator"]
        respond_tool = {
            "name": "respond_in_scene",
            "description": (
                "Deliver the scene response as an ordered sequence of narrator descriptions "
                "and character dialogue segments."
            ),
            "input_schema": {
                "type": "object",
                "properties": {
                    "segments": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "speaker": {
                                    "type": "string",
                                    "enum": valid_speakers,
                                    "description": (
                                        "'narrator' for actions/descriptions/movements, "
                                        "or the character's exact name for spoken dialogue"
                                    ),
                                },
                                "content": {
                                    "type": "string",
                                    "description": (
                                        "The text for this segment. "
                                        "If speaker is 'narrator': a third-person description of action, movement, or scene (no quotes, no asterisks). "
                                        "If speaker is a character name: ONLY the words they speak aloud. "
                                        "NEVER put actions, stage directions, or *asterisks* inside a character segment — those belong in separate narrator segments."
                                    ),
                                },
                                "emotion": {
                                    "type": "string",
                                    "enum": ["neutral", "happy", "sad", "angry", "surprised", "thoughtful", "worried"],
                                    "description": (
                                        "The emotional state of the character in this segment. "
                                        "Only relevant when speaker is a character name; omit or use 'neutral' for narrator segments."
                                    ),
                                },
                            },
                            "required": ["speaker", "content"],
                        },
                    }
                },
                "required": ["segments"],
            },
        }

        response = self.client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=1024,
            system=char_prompt,
            tools=[respond_tool],
            tool_choice={"type": "tool", "name": "respond_in_scene"},
            messages=[{"role": "user", "content": user_msg}]
        )

        # The API guarantees the first content block is a tool_use block
        tool_block = response.content[0]
        raw_segments = tool_block.input.get("segments", [])

        # Resolve speaker names → IDs, then scrub any embedded *actions* from character content
        resolved = []
        for seg in raw_segments:
            speaker = seg.get("speaker", "")
            text = seg.get("content", "").strip()
            if not text:
                continue
            emotion = seg.get("emotion", "neutral") or "neutral"
            if speaker == "narrator":
                resolved.append({"type": "narrator", "content": text})
            else:
                cid = name_to_id.get(speaker)
                if not cid:
                    speaker_lower = speaker.lower()
                    for name, nid in name_to_id.items():
                        if speaker_lower in name.lower() or name.lower() in speaker_lower:
                            cid = nid
                            break
                if not cid:
                    cid = character_id  # fallback to primary character
                scrubbed = self._scrub_embedded_actions(text, cid)
                for s in scrubbed:
                    if s["type"] == "character":
                        s["emotion"] = emotion
                resolved.extend(scrubbed)

        return resolved

    def _scrub_embedded_actions(self, text: str, character_id: str) -> List[Dict[str, str]]:
        """
        Split any *action* text that the model embedded inside a character content field
        into separate narrator segments, leaving only spoken words in character segments.
        This is a guaranteed server-side cleanup — the model reliably sneaks actions in
        despite instructions.
        """
        import re
        parts = re.split(r'(\*[^*]+\*)', text)
        result = []
        for part in parts:
            part = part.strip()
            if not part:
                continue
            if part.startswith('*') and part.endswith('*'):
                action = part[1:-1].strip()
                if action:
                    result.append({"type": "narrator", "content": action})
            else:
                result.append({"type": "character", "character_id": character_id, "content": part})
        return result or [{"type": "character", "character_id": character_id, "content": text}]

    def _build_character_prompt(self, name: str, profile: dict, scene_characters: List[Dict]) -> str:
        """
        Build system prompt for a character to speak in-character.
        scene_characters is a list of all characters present, each with name, id, personality, is_primary.
        """
        personality = profile.get("personality_traits", [])
        speech = profile.get("speech_patterns", {})
        relationships = profile.get("relationships", {})
        motivations = profile.get("motivations", [])
        knowledge = profile.get("key_knowledge", [])

        scene_lines = []
        for c in scene_characters:
            label = "(you)" if c.get("is_primary") else "(also present)"
            traits = ", ".join(c["personality"][:3]) if c["personality"] else "unknown"
            scene_lines.append(f'  - {c["name"]} {label}: {traits}')
        scene_description = "\n".join(scene_lines)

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

CHARACTERS PRESENT IN THIS SCENE:
{scene_description}

INSTRUCTIONS:
- Stay completely in character as {name}
- Use your characteristic speech patterns and vocabulary
- Reference your relationships and knowledge appropriately
- Pursue your motivations naturally
- Do not break character or mention being an AI
- You may write brief reactions or lines for other present characters when it feels natural
- CRITICAL: Character segments contain ONLY spoken words — never asterisks, never action text
- CRITICAL: All actions, movements, expressions, and stage directions go in "narrator" segments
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
                if msg.emotion == "narration":
                    formatted.append(f"[STORY NARRATION]: {msg.content}")
                else:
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
