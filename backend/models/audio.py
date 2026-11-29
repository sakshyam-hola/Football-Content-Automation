"""
FootyFlow AI - Voice & Audio Database Models (Phase 5)
Models for managing narration audio assets, segment-level timing synchronizations,
and AI voice profiles for vertical football videos.
"""
from datetime import datetime, timezone
from sqlalchemy import Column, String, Text, Integer, Float, JSON, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from backend.database import Base
from backend.models.base import TimestampMixin


class AudioAsset(Base, TimestampMixin):
    """
    Master audio narration asset associated with a Phase 4 Script.
    Supports both AI-generated voice narration and personal voice recordings/uploads.
    """
    __tablename__ = "audio_assets"

    # Reference to script
    script_id = Column(Integer, ForeignKey("scripts.id"), nullable=True, index=True)
    # MIME type of the audio file (tests expect this field)
    mime_type = Column(String(50), nullable=True)


    # Narration Method: "ai_generated", "own_voice_recording", "own_voice_upload"
    narration_method = Column(String(50), nullable=False, default="ai_generated", index=True)

    # Storage Paths (Files stored on disk outside SQLite)
    file_path = Column(String(500), nullable=False)              # Normalized processed audio
    original_file_path = Column(String(500), nullable=True)      # Original unedited upload/recording

    # Audio Technical Properties
    format = Column(String(20), default="mp3")                   # mp3, wav, m4a
    duration_sec = Column(Float, nullable=False, default=0.0)
    sample_rate = Column(Integer, default=44100)                 # 44100Hz or 48000Hz standard
    channels = Column(Integer, default=1)                        # 1 (mono) or 2 (stereo)
    file_size_bytes = Column(Integer, default=0)

    # Voice Engine & Persona Configuration
    voice_engine = Column(String(50), default="edge-tts")        # edge-tts, pyttsx3, piper, own_voice
    voice_id = Column(String(100), default="en-US-ChristopherNeural")
    speaking_speed = Column(Float, default=1.0)                  # 0.8 to 1.3

    # Processing & Lifecycle Status
    processing_status = Column(String(50), default="pending", index=True) # pending, processed, failed
    approval_status = Column(String(50), default="pending", index=True)   # pending, approved, rejected
    approval_notes = Column(Text, nullable=True)

    # Validation Results
    # validation_results: {passed: bool, checks: {...}, warnings: [...], errors: [...]}
    validation_results = Column(JSON, default=dict)

    # Timing & Alignment Metadata
    # timing_metadata: {total_words: int, speaking_wpm: float, is_segmented: bool}
    timing_metadata = Column(JSON, default=dict)

    # Relationships
    segments = relationship("AudioSegment", back_populates="audio_asset", cascade="all, delete-orphan", order_by="AudioSegment.segment_idx")


class AudioSegment(Base, TimestampMixin):
    """
    Segment-level audio timing metadata synchronized with Phase 4 Script segments.
    Enables precise visual-audio alignment for subsequent video rendering.
    """
    __tablename__ = "audio_segments"

    audio_asset_id = Column(Integer, ForeignKey("audio_assets.id"), nullable=False, index=True)
    segment_idx = Column(Integer, nullable=False)                # 1 to 6 sequence
    segment_name = Column(String(50), nullable=False)            # hook, intro, main_story, interesting_detail, conclusion, call_to_action
    narration_text = Column(Text, nullable=False)
    
    # Precise Timing in Seconds
    start_time_sec = Column(Float, nullable=False, default=0.0)
    end_time_sec = Column(Float, nullable=False, default=0.0)
    duration_sec = Column(Float, nullable=False, default=0.0)
    
    # Optional individual segment file path (when generated/recorded per segment)
    file_path = Column(String(500), nullable=True)

    # Relationship
    audio_asset = relationship("AudioAsset", back_populates="segments")


class VoiceProfile(Base, TimestampMixin):
    """
    Configured AI Voice Persona for vertical football narration.
    """
    __tablename__ = "voice_profiles"

    profile_key = Column(String(50), unique=True, index=True, nullable=False)
    display_name = Column(String(100), nullable=False)
    engine = Column(String(50), default="edge-tts")              # edge-tts, pyttsx3, piper
    voice_id = Column(String(100), nullable=False)
    gender = Column(String(20), default="Male")
    accent = Column(String(50), default="US")
    recommended_speed = Column(Float, default=1.0)
    pitch = Column(String(20), default="+0Hz")
    description = Column(Text, nullable=True)
    is_active = Column(Integer, default=1)
    is_default = Column(Integer, default=0)
