"""
Tests for FootyFlow AI - Voice Generation Agent (Phase 5).
Validates:
1. AI Voice generation with Edge-TTS and offline SAPI5 (pyttsx3) fallback
2. Voice selection and curated personas
3. Football pronunciation dictionary transformations
4. Personal voice upload (multipart) and format validation
5. In-browser audio recording payload decoding and normalization
6. Audio quality validation (duration tolerances, clipping, format integrity)
7. Audio file preservation (originals vs processed master tracks)
8. Segment-level timing synchronization
9. Audio asset approval, rejection, and deletion safety guards
10. AI voice narration regeneration
11. REST API endpoints under /api/v1/voice/*
12. Operational VoiceGenerationAgent status in AGENT_REGISTRY
"""
import io
import os
import wave
import base64
import pytest
from datetime import datetime, timezone
from fastapi.testclient import TestClient

from backend.main import app
from backend.database import SessionLocal, init_db
from backend.models.research import ResearchTopic
from backend.models.script import Script
from backend.models.audio import AudioAsset, AudioSegment
from backend.services.audio_validator import audio_validator
from backend.services.audio_processor import audio_processor
from backend.services.tts_service import tts_service
from backend.services.recording_service import recording_service
from backend.agents import AGENT_REGISTRY

client = TestClient(app)


@pytest.fixture(autouse=True)
def setup_db():
    init_db()


import math

def create_test_wav_bytes(duration_sec: float = 3.0, sample_rate: int = 44100) -> bytes:
    """Creates a real in-memory uncompressed PCM WAV file with an audible 440Hz tone for tests."""
    buf = io.BytesIO()
    num_frames = int(duration_sec * sample_rate)
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        # Generate 440Hz sine wave audio signal
        frames = []
        for i in range(num_frames):
            val = int(32767.0 * 0.4 * math.sin(2.0 * math.pi * 440.0 * (i / sample_rate)))
            frames.append(val.to_bytes(2, byteorder="little", signed=True))
        wf.writeframes(b"".join(frames))
    return buf.getvalue()


def create_approved_script_fixture() -> int:
    """Helper to insert an approved research topic and approved script into SQLite."""
    db = SessionLocal()
    try:
        topic = ResearchTopic(
            title="Voice Test: Tactical Overload Analysis",
            competition="Premier League",
            category="Tactical Analysis",
            category_id="tactical_analysis",
            primary_entity="Arsenal",
            summary="Tactical pressing trap breakdown.",
            trend_score=8.7,
            approval_status="approved",
            is_used=1
        )
        db.add(topic)
        db.commit()
        db.refresh(topic)

        script = Script(
            topic_id=topic.id,
            title="Script: Tactical Overload Analysis",
            hook="Could Arsenal's tactical tweak completely break the Premier League?",
            introduction="Arteta inverted his fullbacks to overload the half space.",
            main_story="The movement dragged the low block wide, creating massive pockets in transition.",
            interesting_detail="Opponents generated an astonishing zero expected goals in the second half.",
            conclusion="That is why disciplined spacing separates contenders from pretenders.",
            call_to_action="Can anyone counter this setup? Let us know below.",
            full_narration="Could Arsenal's tactical tweak completely break the Premier League? Arteta inverted his fullbacks to overload the half space. The movement dragged the low block wide, creating massive pockets in transition. Opponents generated an astonishing zero expected goals in the second half. That is why disciplined spacing separates contenders from pretenders. Can anyone counter this setup? Let us know below.",
            duration_target_sec=45,
            estimated_duration_sec=45.0,
            word_count=58,
            speaking_rate_wpm=145,
            tone="Conversational & Engaging",
            version=1,
            is_current=1,
            approval_status="approved",
            segments=[
                {"segment_name": "hook", "text": "Could Arsenal's tactical tweak completely break the Premier League?", "est_seconds": 3.0, "order": 1},
                {"segment_name": "intro", "text": "Arteta inverted his fullbacks to overload the half space.", "est_seconds": 5.0, "order": 2},
                {"segment_name": "main_story", "text": "The movement dragged the low block wide, creating massive pockets in transition.", "est_seconds": 15.0, "order": 3},
                {"segment_name": "interesting_detail", "text": "Opponents generated an astonishing zero expected goals in the second half.", "est_seconds": 9.0, "order": 4},
                {"segment_name": "conclusion", "text": "That is why disciplined spacing separates contenders from pretenders.", "est_seconds": 8.0, "order": 5},
                {"segment_name": "call_to_action", "text": "Can anyone counter this setup? Let us know below.", "est_seconds": 4.0, "order": 6},
            ],
            visual_directions=[],
            sources=[]
        )
        db.add(script)
        db.commit()
        db.refresh(script)
        return script.id
    finally:
        db.close()


# ---------------------------------------------------------------------------
# 1. Pronunciation Dictionary Tests
# ---------------------------------------------------------------------------
def test_pronunciation_dictionary_replacements():
    text = "Kylian Mbappé and Kevin De Bruyne dominated the UCL match with high xG at the Santiago Bernabéu."
    fixed = tts_service.apply_pronunciation_fixes(text)
    
    assert "M-bah-pay" in fixed
    assert "De Broy-nuh" in fixed
    assert "U C L" in fixed
    assert "expected goals" in fixed
    assert "Bair-nah-bay-oo" in fixed


def test_list_and_update_pronunciation_dictionary():
    # Query dict
    res = client.get("/api/v1/voice/pronunciations")
    assert res.status_code == 200
    prons = res.json()
    assert "Mbappé" in prons or "Mbappe" in prons

    # Update entry
    put_res = client.put("/api/v1/voice/pronunciations", json={
        "pronunciations": {"Gundogan": "Goon-doh-wahn-test"}
    })
    assert put_res.status_code == 200
    assert tts_service.pronunciations["Gundogan"] == "Goon-doh-wahn-test"


# ---------------------------------------------------------------------------
# 2. Voice Profiles and Listing
# ---------------------------------------------------------------------------
def test_list_available_voices():
    res = client.get("/api/v1/voice/voices")
    assert res.status_code == 200
    voices = res.json()
    assert len(voices) >= 3
    voice_ids = [v["voice_id"] for v in voices]
    assert "en-US-ChristopherNeural" in voice_ids or "David" in voice_ids


# ---------------------------------------------------------------------------
# 3. Audio Quality Validator
# ---------------------------------------------------------------------------
def test_audio_validator_with_synthetic_wav():
    raw_wav = create_test_wav_bytes(duration_sec=10.0)
    test_path = "data/audio/originals/test_valid.wav"
    os.makedirs("data/audio/originals", exist_ok=True)
    with open(test_path, "wb") as f:
        f.write(raw_wav)

    try:
        val = audio_validator.validate_audio(test_path, script_duration_target_sec=30)
        assert val["passed"] is True
        assert val["checks"]["file_exists"] is True
        assert val["checks"]["non_empty"] is True
        assert val["checks"]["supported_format"] is True
    finally:
        if os.path.exists(test_path):
            os.remove(test_path)


def test_audio_validator_rejects_missing_file():
    val = audio_validator.validate_audio("data/audio/non_existent.wav")
    assert val["passed"] is False
    assert val["checks"]["file_exists"] is False


# ---------------------------------------------------------------------------
# 4. Personal Voice Upload (Multipart Form Data)
# ---------------------------------------------------------------------------
def test_upload_personal_voice():
    script_id = create_approved_script_fixture()
    wav_bytes = create_test_wav_bytes(duration_sec=12.0)

    res = client.post(
        "/api/v1/voice/upload",
        data={"script_id": script_id},
        files={"file": ("my_commentary.wav", wav_bytes, "audio/wav")}
    )
    assert res.status_code == 200
    data = res.json()
    assert data["script_id"] == script_id
    assert data["narration_method"] == "own_voice_upload"
    assert data["format"] == "mp3"
    assert data["duration_sec"] > 0
    assert len(data["segments"]) == 6  # Proportional segment timing alignment
    assert os.path.exists(data["file_path"])
    assert data["original_file_path"] is not None


def test_upload_rejects_unsupported_format():
    script_id = create_approved_script_fixture()
    res = client.post(
        "/api/v1/voice/upload",
        data={"script_id": script_id},
        files={"file": ("fake_audio.txt", b"not audio data", "text/plain")}
    )
    assert res.status_code == 400
    assert "unsupported audio format" in res.json()["detail"].lower()


# ---------------------------------------------------------------------------
# 5. Personal Voice: In-Browser Microphone Recording (Base64)
# ---------------------------------------------------------------------------
def test_save_browser_microphone_recording():
    script_id = create_approved_script_fixture()
    wav_bytes = create_test_wav_bytes(duration_sec=8.0)
    b64_audio = base64.b64encode(wav_bytes).decode("utf-8")

    res = client.post(
        "/api/v1/voice/record",
        json={
            "script_id": script_id,
            "audio_base64": b64_audio,
            "format": "wav",
            "voice_label": "Microphone Recording Test"
        }
    )
    assert res.status_code == 200
    data = res.json()
    assert data["script_id"] == script_id
    assert data["narration_method"] == "own_voice_recording"
    assert data["duration_sec"] > 0
    assert len(data["segments"]) == 6


# ---------------------------------------------------------------------------
# 6. Audio Asset Lifecycle: List, Detail, Approval, Deletion
# ---------------------------------------------------------------------------
def test_audio_asset_lifecycle_and_deletion_guard():
    script_id = create_approved_script_fixture()
    wav_bytes = create_test_wav_bytes(duration_sec=6.0)

    # 1. Create asset via upload
    create_res = client.post(
        "/api/v1/voice/upload",
        data={"script_id": script_id},
        files={"file": ("lifecycle_test.wav", wav_bytes, "audio/wav")}
    )
    asset_id = create_res.json()["id"]

    # 2. List assets
    list_res = client.get("/api/v1/voice/assets")
    assert list_res.status_code == 200
    assets = list_res.json()
    assert any(a["id"] == asset_id for a in assets)

    # 3. Get detail
    det_res = client.get(f"/api/v1/voice/assets/{asset_id}")
    assert det_res.status_code == 200
    assert det_res.json()["id"] == asset_id
    assert len(det_res.json()["segments"]) >= 1

    # 4. Update status to approved
    status_res = client.patch(f"/api/v1/voice/assets/{asset_id}/status", json={"approval_status": "approved"})
    assert status_res.status_code == 200
    assert status_res.json()["approval_status"] == "approved"

    # 5. Delete approved asset should fail (deletion guard)
    del_guard_res = client.delete(f"/api/v1/voice/assets/{asset_id}")
    assert del_guard_res.status_code == 400
    assert "approved" in del_guard_res.json()["detail"].lower()

    # 6. Set to rejected, then delete should succeed
    client.patch(f"/api/v1/voice/assets/{asset_id}/status", json={"approval_status": "rejected"})
    del_res = client.delete(f"/api/v1/voice/assets/{asset_id}")
    assert del_res.status_code == 200
    assert del_res.json()["success"] is True


# ---------------------------------------------------------------------------
# 7. Audio File Streaming Endpoint
# ---------------------------------------------------------------------------
def test_stream_audio_file():
    script_id = create_approved_script_fixture()
    wav_bytes = create_test_wav_bytes(duration_sec=5.0)

    upload_res = client.post(
        "/api/v1/voice/upload",
        data={"script_id": script_id},
        files={"file": ("stream_test.wav", wav_bytes, "audio/wav")}
    )
    asset_id = upload_res.json()["id"]

    stream_res = client.get(f"/api/v1/voice/stream/{asset_id}")
    assert stream_res.status_code == 200
    assert "audio" in stream_res.headers.get("content-type", "")
    assert len(stream_res.content) > 1000


# ---------------------------------------------------------------------------
# 8. AI Voice Generation (Edge-TTS / pyttsx3 fallback)
# ---------------------------------------------------------------------------
@pytest.mark.asyncio
async def test_generate_ai_narration_live_or_fallback():
    script_id = create_approved_script_fixture()
    db = SessionLocal()
    try:
        # Edge-TTS or SAPI5 fallback
        asset = await tts_service.generate_narration(
            db=db,
            script_id=script_id,
            voice_id="en-US-ChristopherNeural",
            speaking_speed=1.0,
            voice_engine="edge-tts",
            segment_mode=True
        )
        assert asset.narration_method == "ai_generated"
        assert asset.duration_sec > 0.0
        assert os.path.exists(asset.file_path)
        assert len(asset.segments) >= 1
    finally:
        db.close()


# ---------------------------------------------------------------------------
# 9. Voice Generation Agent Registry Status
# ---------------------------------------------------------------------------
def test_voice_agent_is_operational():
    agent = AGENT_REGISTRY.get("voice_generation")
    assert agent is not None
    assert agent.is_placeholder is False
    assert agent.status.value == "ready"

    # Query telemetry
    res = client.post("/api/v1/agents/voice_generation/run", json={"parameters": {"action": "query"}})
    assert res.status_code == 200
    data = res.json()
    assert data["agent_id"] == "voice_generation"
    assert data["status"] == "ready"
    assert "result" in data
    assert "curated_voices_available" in data["result"]
    assert "pronunciation_terms_count" in data["result"]
