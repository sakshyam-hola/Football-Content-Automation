"""
FootyFlow AI - Pydantic Schemas for Voice Generation (Phase 5)
"""
from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field, ConfigDict


class AudioSegmentResponse(BaseModel):
    id: int
    segment_idx: int
    segment_name: str
    narration_text: str
    start_time_sec: float
    end_time_sec: float
    duration_sec: float
    file_path: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class AudioAssetResponse(BaseModel):
    id: int
    script_id: int
    narration_method: str = Field(description="'ai_generated', 'own_voice_recording', or 'own_voice_upload'")
    file_path: str
    original_file_path: Optional[str] = None
    format: str
    duration_sec: float
    sample_rate: int
    channels: int
    file_size_bytes: int
    voice_engine: str
    voice_id: str
    speaking_speed: float
    processing_status: str
    approval_status: str
    approval_notes: Optional[str] = None
    validation_results: Dict[str, Any] = Field(default_factory=dict)
    timing_metadata: Dict[str, Any] = Field(default_factory=dict)
    segments: List[AudioSegmentResponse] = Field(default_factory=list)
    created_at: datetime
    updated_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


class AIVoiceGenerateRequest(BaseModel):
    script_id: int = Field(description="ID of approved Script from Phase 4")
    voice_id: Optional[str] = Field(default="en-US-ChristopherNeural", description="Voice identifier")
    speaking_speed: Optional[float] = Field(default=1.0, ge=0.7, le=1.4, description="Speaking speed rate (0.7 to 1.4)")
    voice_engine: Optional[str] = Field(default="edge-tts", description="'edge-tts' or 'pyttsx3'")
    segment_mode: Optional[bool] = Field(default=True, description="Generate with segment-level alignment")


class VoiceRecordRequest(BaseModel):
    script_id: int = Field(description="ID of approved Script from Phase 4")
    audio_base64: str = Field(description="Base64 encoded audio bytes captured from browser recorder")
    format: Optional[str] = Field(default="wav", description="Audio container format: wav, webm, mp3, ogg")
    voice_label: Optional[str] = Field(default="Own Voice Recording", description="Descriptive label")


class AudioStatusUpdateRequest(BaseModel):
    approval_status: str = Field(description="'approved', 'rejected', or 'pending'")
    approval_notes: Optional[str] = None


class AudioRegenerateRequest(BaseModel):
    voice_id: Optional[str] = Field(default=None)
    speaking_speed: Optional[float] = Field(default=None)
    voice_engine: Optional[str] = Field(default=None)


class VoiceProfileResponse(BaseModel):
    profile_key: str
    display_name: str
    engine: str
    voice_id: str
    gender: str
    accent: str
    recommended_speed: float
    description: Optional[str] = None
    is_default: int

    model_config = ConfigDict(from_attributes=True)


class PronunciationDictionaryUpdate(BaseModel):
    pronunciations: Dict[str, str] = Field(description="Map of raw football term to phonetic replacement")
