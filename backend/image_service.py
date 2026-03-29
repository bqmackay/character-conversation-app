import httpx
import os
import time
from pathlib import Path
from typing import Optional
from models import Character, CharacterProfile, CharacterPortrait
from sqlalchemy.orm import Session
import uuid

PORTRAITS_DIR = Path(os.getenv("PORTRAITS_DIR", Path(__file__).parent / "portraits"))
PORTRAITS_DIR.mkdir(parents=True, exist_ok=True)

class ImageGenerationService:
    def __init__(self, api_token: str):
        self.api_token = api_token
        self.base_url = "https://api.replicate.com/v1"
        self.headers = {
            "Authorization": f"Bearer {api_token}",
            "Content-Type": "application/json"
        }
    
    def generate_character_portrait(
        self,
        db: Session,
        character_id: str,
        expression: str = "neutral",
        custom_prompt: Optional[str] = None
    ) -> str:
        """
        Generate a portrait for a character using their latest profile.
        Returns the image URL.
        """
        # Get character and their latest profile
        character = db.query(Character).filter(Character.id == character_id).first()
        if not character:
            raise ValueError(f"Character {character_id} not found")
        
        # Get latest profile (highest chapter number)
        latest_profile = db.query(CharacterProfile).filter(
            CharacterProfile.character_id == character_id
        ).order_by(CharacterProfile.chapter_number.desc()).first()
        
        if not latest_profile:
            raise ValueError(f"No profile found for character {character.name}")
        
        # Build the image generation prompt
        if custom_prompt:
            prompt = custom_prompt
        else:
            prompt = self._build_portrait_prompt(
                character.name,
                latest_profile.cumulative_profile,
                expression
            )
        
        print(f"Generating portrait for {character.name} with expression: {expression}")
        print(f"Prompt: {prompt}")
        
        # Generate image using Replicate Flux API
        replicate_url = self._call_replicate_api(prompt)

        # Download and save locally so the URL never expires
        portrait_id = uuid.uuid4()
        local_path = PORTRAITS_DIR / f"{portrait_id}.jpg"
        self._download_image(replicate_url, local_path)
        local_url = f"/portraits/{portrait_id}.jpg"

        # Save portrait record with local path
        portrait = CharacterPortrait(
            id=portrait_id,
            character_id=uuid.UUID(character_id),
            expression=expression,
            image_path=local_url,
            generation_prompt=prompt
        )
        db.add(portrait)
        db.commit()
        db.refresh(portrait)

        print(f"Portrait saved: {local_url}")
        return local_url

    def _download_image(self, url: str, dest: Path) -> None:
        """Download an image from a URL and save it to disk."""
        with httpx.Client(timeout=60.0) as client:
            response = client.get(url)
            response.raise_for_status()
            dest.write_bytes(response.content)
    
    def _call_replicate_api(self, prompt: str) -> str:
        """
        Call Replicate API to generate an image using Flux.
        """
        # Use the models API with Flux 1.1 Pro
        payload = {
            "input": {
                "prompt": prompt,
                "aspect_ratio": "3:4",
                "output_format": "jpg",
                "output_quality": 90,
                "safety_tolerance": 2,
                "prompt_upsampling": True
            }
        }
        
        with httpx.Client(timeout=300.0) as client:
            # Start the prediction using the models endpoint
            response = client.post(
                f"{self.base_url}/models/black-forest-labs/flux-1.1-pro/predictions",
                headers=self.headers,
                json=payload
            )
            response.raise_for_status()
            prediction = response.json()
            prediction_id = prediction["id"]
            
            print(f"Prediction started: {prediction_id}")
            
            # Poll for completion
            max_attempts = 60
            for attempt in range(max_attempts):
                response = client.get(
                    f"{self.base_url}/predictions/{prediction_id}",
                    headers=self.headers
                )
                response.raise_for_status()
                prediction = response.json()
                
                status = prediction["status"]
                print(f"Attempt {attempt + 1}/{max_attempts}: Status = {status}")
                
                if status == "succeeded":
                    output = prediction["output"]
                    # Output can be a URL or list of URLs
                    if isinstance(output, list):
                        return output[0]
                    return output
                elif status == "failed":
                    error = prediction.get("error", "Unknown error")
                    raise RuntimeError(f"Image generation failed: {error}")
                elif status == "canceled":
                    raise RuntimeError("Image generation was canceled")
                
                # Wait before polling again
                time.sleep(5)
            
            raise RuntimeError("Image generation timed out")
    
    def _build_portrait_prompt(
        self,
        character_name: str,
        profile_data: dict,
        expression: str
    ) -> str:
        """
        Build a detailed image generation prompt from a character profile.
        """
        physical = profile_data.get("physical_description", "")
        personality = profile_data.get("personality_traits", [])
        
        # Base prompt structure
        prompt_parts = [
            f"A portrait of {character_name},",
            physical,
        ]
        
        # Add expression context
        expression_map = {
            "neutral": "neutral expression, calm and composed",
            "happy": "happy expression, genuine smile, bright eyes",
            "sad": "sad expression, downcast eyes, melancholic",
            "angry": "angry expression, furrowed brow, intense gaze",
            "surprised": "surprised expression, wide eyes, raised eyebrows",
            "thoughtful": "thoughtful expression, contemplative gaze",
            "worried": "worried expression, concerned look"
        }
        
        expression_desc = expression_map.get(expression, expression)
        prompt_parts.append(expression_desc)
        
        # Add personality hints for overall vibe
        if personality:
            personality_str = ", ".join(personality[:3])  # Use top 3 traits
            prompt_parts.append(f"personality: {personality_str}")
        
        # Style guidance
        prompt_parts.extend([
            "high quality digital portrait",
            "professional illustration",
            "detailed face",
            "good lighting",
            "clear features"
        ])
        
        return ", ".join(prompt_parts)
    
    async def generate_all_expressions(
        self,
        db: Session,
        character_id: str,
        expressions: list[str] = None
    ) -> dict[str, str]:
        """
        Generate multiple expression portraits for a character.
        Returns dict of {expression: image_url}
        """
        if expressions is None:
            expressions = ["neutral", "happy", "sad", "angry", "surprised"]
        
        results = {}
        for expression in expressions:
            try:
                url = self.generate_character_portrait(db, character_id, expression)
                results[expression] = url
            except Exception as e:
                print(f"Failed to generate {expression} for character {character_id}: {e}")
                results[expression] = None
        
        return results
