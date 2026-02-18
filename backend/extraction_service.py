import anthropic
import json
import re
import os
from typing import List, Dict, Any, Tuple, Optional
from schemas import CharacterProfileSchema, CharacterProfileDelta
from models import Book, Chapter, Character, CharacterProfile
from sqlalchemy.orm import Session

class ExtractionService:
    def __init__(self, api_key: str):
        self.client = anthropic.Anthropic(api_key=api_key)
    
    def split_into_chapters(self, text: str) -> List[Tuple[int, Optional[str], str]]:
        """
        Split book text into chapters.
        Returns list of (chapter_number, title, text) tuples.
        """
        # Try to detect chapter markers
        chapter_pattern = r'(?:^|\n)(?:Chapter|CHAPTER)\s+(\d+|[IVXLCDM]+)(?:\s*[-:—]\s*(.+?))?(?:\n|$)'
        matches = list(re.finditer(chapter_pattern, text, re.MULTILINE))
        
        if not matches:
            # No chapter markers found, return whole text as single chapter
            return [(1, None, text)]
        
        chapters = []
        for i, match in enumerate(matches):
            start = match.end()
            end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
            
            chapter_num_str = match.group(1)
            # Convert roman numerals to integers if needed
            try:
                chapter_num = int(chapter_num_str)
            except ValueError:
                chapter_num = self._roman_to_int(chapter_num_str)
            
            title = match.group(2).strip() if match.group(2) else None
            chapter_text = text[start:end].strip()
            
            chapters.append((chapter_num, title, chapter_text))
        
        return chapters
    
    def _roman_to_int(self, s: str) -> int:
        """Convert Roman numerals to integers."""
        roman_map = {'I': 1, 'V': 5, 'X': 10, 'L': 50, 'C': 100, 'D': 500, 'M': 1000}
        s = s.upper()
        total = 0
        prev_value = 0
        for char in reversed(s):
            value = roman_map.get(char, 0)
            if value < prev_value:
                total -= value
            else:
                total += value
            prev_value = value
        return total
    
    async def extract_character_profile(
        self,
        chapter_text: str,
        character_name: str,
        chapter_number: int,
        previous_profile: Optional[Dict[str, Any]] = None
    ) -> Tuple[CharacterProfileSchema, CharacterProfileDelta]:
        """
        Extract or update a character profile from a chapter.
        """
        system_prompt = self._build_extraction_prompt(character_name, previous_profile)
        
        response = self.client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=4096,
            system=system_prompt,
            messages=[
                {
                    "role": "user",
                    "content": f"Chapter {chapter_number}:\n\n{chapter_text}"
                }
            ]
        )
        
        # Parse the JSON response
        content = response.content[0].text
        
        # Extract JSON from potential markdown code blocks
        json_match = re.search(r'```json\s*(\{.*?\})\s*```', content, re.DOTALL)
        if json_match:
            json_str = json_match.group(1)
        else:
            # Try to find raw JSON
            json_match = re.search(r'\{.*\}', content, re.DOTALL)
            json_str = json_match.group(0) if json_match else content
        
        data = json.loads(json_str)
        
        profile = CharacterProfileSchema(**data['cumulative_profile'])
        delta = CharacterProfileDelta(**data['delta'])
        
        return profile, delta
    
    def _build_extraction_prompt(self, character_name: str, previous_profile: Optional[Dict[str, Any]]) -> str:
        """Build the system prompt for character extraction."""
        base_prompt = f"""You are a literary analyst extracting character information from a book chapter by chapter.

Your task: Analyze the provided chapter and extract information about the character "{character_name}".

You must return a JSON object with two keys:
1. "delta" - what changed or was revealed about this character in THIS chapter only
2. "cumulative_profile" - the complete, up-to-date profile incorporating all information from previous chapters plus this one

The cumulative_profile must follow this exact schema:
{{
    "name": "character's primary name",
    "aliases": ["alternative names or nicknames"],
    "title": "any title or role (optional)",
    "physical_description": "detailed physical appearance",
    "appearance_changes": "any changes to appearance noted in this chapter",
    "personality_traits": ["list of personality characteristics"],
    "emotional_state": "current emotional state at this point in the story",
    "relationships": {{"other_character_name": "nature of relationship"}},
    "key_knowledge": ["what this character knows and doesn't know at this point"],
    "speech_patterns": {{
        "vocabulary_level": "description",
        "sentence_structure": "description",
        "verbal_tics": ["specific patterns, catchphrases"],
        "example_phrases": ["actual quotes showing how they talk"]
    }},
    "notable_quotes": ["significant quotes from this chapter"],
    "narrative_arc_position": "where they are in their character journey",
    "motivations": ["what drives this character currently"],
    "goals": ["what they're trying to achieve"]
}}

The delta object should have:
{{
    "changes_summary": "brief description of what changed",
    "updated_fields": {{field_name: new_value_or_description}}
}}

CRITICAL: Pay special attention to speech patterns. Include actual vocabulary they use, how they structure sentences, any catchphrases or verbal tics. This will be used to simulate their speech later.
"""
        
        if previous_profile:
            base_prompt += f"\n\nPREVIOUS CUMULATIVE PROFILE (up to the last chapter):\n{json.dumps(previous_profile, indent=2)}\n\nUpdate this profile based on the new chapter."
        else:
            base_prompt += "\n\nThis is the first chapter being analyzed for this character. Build the initial profile."
        
        return base_prompt
    
    async def process_book(
        self,
        db: Session,
        book_id: str,
        full_text: str,
        character_names: List[str],
        progress_callback=None
    ):
        """
        Process an entire book chapter by chapter for all characters.
        """
        # Split into chapters
        chapters_data = self.split_into_chapters(full_text)
        
        # Create chapter records
        for chapter_num, title, text in chapters_data:
            chapter = Chapter(
                book_id=book_id,
                chapter_number=chapter_num,
                title=title,
                text=text
            )
            db.add(chapter)
        db.commit()
        
        # Create character records
        characters = {}
        for name in character_names:
            char = Character(
                book_id=book_id,
                name=name
            )
            db.add(char)
            db.commit()
            db.refresh(char)
            characters[name] = char
        
        # Process each chapter for each character
        total = len(chapters_data) * len(character_names)
        processed = 0
        
        for chapter_num, title, text in chapters_data:
            for char_name in character_names:
                # Get previous profile if it exists
                char_id = characters[char_name].id
                prev_profile_record = db.query(CharacterProfile).filter(
                    CharacterProfile.character_id == char_id,
                    CharacterProfile.chapter_number == chapter_num - 1
                ).first()
                
                prev_profile = prev_profile_record.cumulative_profile if prev_profile_record else None
                
                # Extract profile
                profile, delta = await self.extract_character_profile(
                    text, char_name, chapter_num, prev_profile
                )
                
                # Save profile
                profile_record = CharacterProfile(
                    character_id=char_id,
                    chapter_number=chapter_num,
                    chapter_delta=delta.model_dump(),
                    cumulative_profile=profile.model_dump()
                )
                db.add(profile_record)
                db.commit()
                
                # Update base description on character if first chapter
                if chapter_num == 1:
                    characters[char_name].base_description = profile.physical_description
                    db.commit()
                
                processed += 1
                if progress_callback:
                    await progress_callback(processed, total, chapter_num, char_name)
        
        return {
            "total_chapters": len(chapters_data),
            "characters_processed": len(character_names)
        }
