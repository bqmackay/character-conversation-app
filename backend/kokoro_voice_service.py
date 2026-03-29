"""
Kokoro TTS voice service using hexgrad/Kokoro-82M from Hugging Face.
Local model — no API key required. Weights (~300 MB) download on first use.
"""

import io
import os
from typing import Optional

import numpy as np

from models import Character, CharacterProfile
from sqlalchemy.orm import Session

# ---------------------------------------------------------------------------
# Available voices
# ---------------------------------------------------------------------------

KOKORO_VOICES: dict[str, str] = {
    # American English — Female (prefix af_)
    "af_heart":   "American Female — warm, expressive",
    "af_bella":   "American Female — clear, friendly",
    "af_nicole":  "American Female — conversational",
    "af_aoede":   "American Female — storyteller",
    "af_kore":    "American Female — calm, composed",
    "af_sarah":   "American Female — natural",
    "af_sky":     "American Female — bright, upbeat",
    # American English — Male (prefix am_)
    "am_adam":    "American Male — authoritative",
    "am_echo":    "American Male — resonant",
    "am_eric":    "American Male — warm",
    "am_fenrir":  "American Male — deep",
    "am_liam":    "American Male — friendly",
    "am_michael": "American Male — neutral, clear",
    "am_onyx":    "American Male — rich",
    "am_puck":    "American Male — energetic",
    # British English — Female (prefix bf_)
    "bf_alice":    "British Female — crisp, articulate",
    "bf_emma":     "British Female — warm",
    "bf_isabella": "British Female — elegant",
    "bf_lily":     "British Female — bright",
    # British English — Male (prefix bm_)
    "bm_daniel": "British Male — deep, measured",
    "bm_fable":  "British Male — storyteller",
    "bm_george": "British Male — authoritative narrator",
    "bm_lewis":  "British Male — conversational",
}

KOKORO_PREFIX = "kokoro:"
DEFAULT_NARRATOR_VOICE = "bm_george"
DEFAULT_VOICE = "am_michael"


class KokoroVoiceService:
    """
    Wraps Kokoro-82M for text-to-speech.
    Pipelines are lazily initialised per lang_code and cached for reuse.
    Call warmup() at startup to pre-load both pipelines in a background thread.
    """

    def __init__(self) -> None:
        self._pipelines: dict[str, object] = {}

    def warmup(self) -> None:
        """Pre-load American and British pipelines in a background thread."""
        import threading

        def _load():
            for lang in ("a", "b"):
                try:
                    self._get_pipeline(lang)
                    print(f"[Kokoro] Pipeline '{lang}' ready.")
                except Exception as exc:
                    print(f"[Kokoro] Warmup failed for lang='{lang}': {exc}")

        threading.Thread(target=_load, daemon=True, name="kokoro-warmup").start()

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _get_pipeline(self, lang_code: str = "a"):
        if lang_code not in self._pipelines:
            try:
                from kokoro import KPipeline  # type: ignore
            except ImportError as exc:
                raise RuntimeError(
                    "kokoro package not installed. "
                    "Run: pip install kokoro soundfile"
                ) from exc
            print(
                f"[Kokoro] Loading pipeline (lang_code='{lang_code}'). "
                "Model weights will download on first run (~300 MB)..."
            )
            self._pipelines[lang_code] = KPipeline(lang_code=lang_code)
            print("[Kokoro] Pipeline ready.")
        return self._pipelines[lang_code]

    @staticmethod
    def _voice_to_lang(voice_name: str) -> str:
        """Derive lang_code from the voice prefix (b* = British, else American)."""
        return "b" if voice_name.startswith("b") else "a"

    @staticmethod
    def _audio_to_wav_bytes(audio: np.ndarray, sample_rate: int = 24000) -> bytes:
        try:
            import soundfile as sf  # type: ignore
        except ImportError as exc:
            raise RuntimeError(
                "soundfile not installed. Run: pip install soundfile"
            ) from exc
        buf = io.BytesIO()
        sf.write(buf, audio, sample_rate, format="WAV")
        buf.seek(0)
        return buf.read()

    # ------------------------------------------------------------------
    # Core synthesis
    # ------------------------------------------------------------------

    def synthesize_streaming(
        self,
        text: str,
        voice: str = DEFAULT_VOICE,
        speed: float = 1.0,
    ):
        """
        Generator that yields WAV bytes for each audio segment (sentence/clause).
        Callers can start playing the first chunk while the rest are still being synthesised.
        """
        voice = voice.strip()
        if voice not in KOKORO_VOICES:
            raise ValueError(f"Unknown Kokoro voice '{voice}'.")
        lang_code = self._voice_to_lang(voice)
        pipeline = self._get_pipeline(lang_code)
        for _, _, audio in pipeline(text, voice=voice, speed=speed):
            if audio is not None and len(audio) > 0:
                yield self._audio_to_wav_bytes(audio)

    def synthesize(
        self,
        text: str,
        voice: str = DEFAULT_VOICE,
        speed: float = 1.0,
    ) -> bytes:
        """
        Synthesise text → WAV bytes.
        voice must be one of the keys in KOKORO_VOICES.
        """
        voice = voice.strip()
        if voice not in KOKORO_VOICES:
            raise ValueError(
                f"Unknown Kokoro voice '{voice}'. "
                f"Available voices: {sorted(KOKORO_VOICES)}"
            )
        lang_code = self._voice_to_lang(voice)
        pipeline = self._get_pipeline(lang_code)

        chunks: list[np.ndarray] = []
        for _, _, audio in pipeline(text, voice=voice, speed=speed):
            if audio is not None and len(audio) > 0:
                chunks.append(audio)

        if not chunks:
            raise RuntimeError("Kokoro produced no audio output.")

        combined = np.concatenate(chunks) if len(chunks) > 1 else chunks[0]
        return self._audio_to_wav_bytes(combined)

    # ------------------------------------------------------------------
    # Voice listing
    # ------------------------------------------------------------------

    @staticmethod
    def list_voices() -> list[dict]:
        return [
            {"voice_id": k, "description": v, "provider": "kokoro"}
            for k, v in KOKORO_VOICES.items()
        ]

    # ------------------------------------------------------------------
    # Character voice selection / assignment
    # ------------------------------------------------------------------

    def _auto_select_voice(self, character_name: str, profile_data: dict) -> str:
        """Heuristically pick the best Kokoro voice for a character."""
        name_lower = character_name.lower()
        personality = [t.lower() for t in profile_data.get("personality_traits", [])]
        speech = profile_data.get("speech_patterns", {})
        accent = speech.get("accent", "").lower()
        gender = profile_data.get("gender", "").lower()

        is_british = "british" in accent or any(
            k in name_lower for k in ["holmes", "watson", "jeeves", "wooster", "poirot"]
        )
        is_female = any(w in gender for w in ["female", "woman", "girl"])

        if is_british and is_female:
            if any(t in personality for t in ["elegant", "refined", "proper", "aristocratic"]):
                return "bf_isabella"
            return "bf_emma"

        if is_british:
            if any(t in personality for t in ["analytical", "intellectual", "cold", "aloof", "calculating"]):
                return "bm_daniel"
            if any(t in personality for t in ["authoritative", "serious", "stern", "commanding"]):
                return "bm_george"
            return "bm_fable"

        if is_female:
            if any(t in personality for t in ["warm", "cheerful", "kind", "nurturing"]):
                return "af_heart"
            if any(t in personality for t in ["calm", "measured", "composed", "serene"]):
                return "af_kore"
            if any(t in personality for t in ["bright", "energetic", "enthusiastic"]):
                return "af_sky"
            return "af_bella"

        # American male fallbacks
        if any(t in personality for t in ["deep", "commanding", "intimidating"]):
            return "am_fenrir"
        if any(t in personality for t in ["warm", "friendly", "cheerful", "kind"]):
            return "am_eric"
        if any(t in personality for t in ["energetic", "excitable", "playful"]):
            return "am_puck"
        return "am_michael"

    def create_character_voice(
        self,
        db: Session,
        character_id: str,
        voice_name: Optional[str] = None,
    ) -> str:
        """
        Assign a Kokoro voice to a character.
        Stores as 'kokoro:<voice_name>' in the character's voice_id column.
        Returns the bare voice name (without prefix).
        """
        character = db.query(Character).filter(Character.id == character_id).first()
        if not character:
            raise ValueError(f"Character {character_id} not found")

        if voice_name:
            if voice_name not in KOKORO_VOICES:
                raise ValueError(
                    f"Unknown Kokoro voice '{voice_name}'. "
                    f"Available: {sorted(KOKORO_VOICES)}"
                )
        else:
            profile = (
                db.query(CharacterProfile)
                .filter(CharacterProfile.character_id == character_id)
                .order_by(CharacterProfile.chapter_number.desc())
                .first()
            )
            profile_data = profile.cumulative_profile if profile else {}
            voice_name = self._auto_select_voice(character.name, profile_data)

        character.voice_id = f"{KOKORO_PREFIX}{voice_name}"
        character.voice_description = (
            f"[Kokoro] {KOKORO_VOICES.get(voice_name, voice_name)}"
        )
        db.commit()
        print(f"[Kokoro] Voice '{voice_name}' assigned to {character.name}")
        return voice_name

    # ------------------------------------------------------------------
    # Speech generation (mirrors VoiceService interface)
    # ------------------------------------------------------------------

    def generate_speech(
        self,
        db: Session,
        character_id: str,
        text: str,
        speed: float = 1.0,
    ) -> bytes:
        """Generate speech for a character using their assigned Kokoro voice."""
        character = db.query(Character).filter(Character.id == character_id).first()
        if not character:
            raise ValueError(f"Character {character_id} not found")

        voice_id = character.voice_id or ""
        if voice_id.startswith(KOKORO_PREFIX):
            voice_name = voice_id[len(KOKORO_PREFIX):]
        elif voice_id in KOKORO_VOICES:
            voice_name = voice_id
        else:
            # Auto-assign on the fly
            voice_name = self.create_character_voice(db, character_id)

        print(f"[Kokoro] Generating speech for {character.name} (voice={voice_name})")
        return self.synthesize(text, voice=voice_name, speed=speed)

    def generate_narrator_speech(
        self,
        text: str,
        speed: float = 0.95,
    ) -> bytes:
        """Generate narrator speech using KOKORO_NARRATOR_VOICE env var (default bm_george)."""
        voice = os.getenv("KOKORO_NARRATOR_VOICE", DEFAULT_NARRATOR_VOICE)
        return self.synthesize(text, voice=voice, speed=speed)

    def test_voice(
        self,
        db: Session,
        character_id: str,
        test_text: Optional[str] = None,
    ) -> bytes:
        """Generate a short test clip for a character."""
        character = db.query(Character).filter(Character.id == character_id).first()
        if not character:
            raise ValueError(f"Character {character_id} not found")

        if not test_text:
            profile = (
                db.query(CharacterProfile)
                .filter(CharacterProfile.character_id == character_id)
                .order_by(CharacterProfile.chapter_number.desc())
                .first()
            )
            if profile:
                quotes = profile.cumulative_profile.get("notable_quotes", [])
                test_text = quotes[0] if quotes else None

        if not test_text:
            test_text = (
                f"Hello, I am {character.name}. It is a pleasure to make your acquaintance."
            )

        return self.generate_speech(db, character_id, test_text)
