"""
Tests for FootyFlow AI - Visual & Video Production Agent (Phase 6).
Validates:
1. Reusable VideoTemplate seeding and custom updates
2. GraphicsGenerator synthesis (cards, pitch boards, timelines, comparison graphics)
3. SubtitleService (.srt and .ass generation with vertical safe margins)
4. StoryboardService visual planning and timing synchronization
5. Strict approval gatekeeper (requires approved script and approved audio)
6. VideoProject creation, listing, updating, and deletion safety guards
7. Visual asset cataloguing, upload, and copyright license provenance
8. Hardware acceleration probe (CPU default and optional NVENC)
9. Asynchronous FFmpeg rendering pipeline (preview mode with synthetic assets)
10. Video output streaming and human quality approval workflow
11. Operational VideoProductionAgent status and telemetry in AGENT_REGISTRY
"""
import io
import os
import time
import wave
import math
import pytest
from datetime import datetime, timezone
from fastapi.testclient import TestClient

from backend.main import app
from backend.database import SessionLocal, init_db
from backend.models.research import ResearchTopic
from backend.models.script import Script
from backend.models.audio import AudioAsset, AudioSegment
from backend.models.video import (
    VideoProject,
    StoryboardScene,
    VisualAsset,
    RenderJob,
    VideoOutput,
    VideoTemplate
)
from backend.services.graphics_generator import GraphicsGenerator
from backend.services.subtitle_service import SubtitleService
from backend.services.storyboard_service import StoryboardService
from backend.services.video_renderer import VideoRenderer
from backend.agents import AGENT_REGISTRY

client = TestClient(app)


@pytest.fixture(autouse=True)
def setup_db():
    init_db()


def create_synthetic_wav_file(filename: str, duration_sec: float = 2.0, sample_rate: int = 44100) -> str:
    """Creates a real in-memory PCM WAV file with an audible 440Hz sine wave tone on disk."""
    os.makedirs("temp", exist_ok=True)
    out_path = os.path.join("temp", filename)
    num_frames = int(duration_sec * sample_rate)
    with wave.open(out_path, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        frames = bytearray()
        for i in range(num_frames):
            val = int(math.sin(2 * math.pi * 440.0 * (i / sample_rate)) * 16000)
            frames.extend(val.to_bytes(2, byteorder="little", signed=True))
        wf.writeframes(bytes(frames))
    return out_path


def seed_approved_script_and_audio(db, title="Champions League Mastery"):
    """Helper to seed an approved script and approved audio asset for testing."""
    # 1. Topic
    topic = ResearchTopic(
        title=title,
        category="tactical_analysis",
        category_id="tactical_analysis",
        summary="Tactical deep dive into pressing structures.",
        video_angles=[{"angle_title": "High Press Mastery", "hook": "How did this team break modern football?"}],
        approval_status="approved"
    )
    db.add(topic)
    db.commit()

    # 2. Approved Script
    script = Script(
        topic_id=topic.id,
        title=title,
        hook="How did this team break modern football?",
        introduction="Tactics explained simply.",
        main_story="The inverted fullbacks created numerical superiority.",
        conclusion="A tactical revolution.",
        full_narration="How did this team break modern football? The inverted fullbacks created numerical superiority. A tactical revolution.",
        duration_target_sec=30,
        estimated_duration_sec=30.0,
        word_count=22,
        approval_status="approved",
        segments=[
            {"segment_name": "hook", "text": "How did this team break modern football?", "order": 1},
            {"segment_name": "main_story", "text": "The inverted fullbacks created numerical superiority.", "order": 2},
            {"segment_name": "conclusion", "text": "A tactical revolution.", "order": 3}
        ],
        visual_directions=[
            {"segment_idx": 1, "visual_type": "title_headline", "narration_text": "How did this team break modern football?"},
            {"segment_idx": 2, "visual_type": "pitch_diagram", "narration_text": "The inverted fullbacks created numerical superiority."},
            {"segment_idx": 3, "visual_type": "stat_card", "narration_text": "A tactical revolution."}
        ]
    )
    db.add(script)
    db.commit()

    # 3. Approved Audio Asset
    wav_path = create_synthetic_wav_file(f"test_audio_script_{script.id}.wav", duration_sec=3.0)
    audio = AudioAsset(
        script_id=script.id,
        narration_method="ai_generated",
        file_path=wav_path,
        format="wav",
        duration_sec=3.0,
        approval_status="approved"
    )
    db.add(audio)
    db.commit()

    # Add audio segments
    s1 = AudioSegment(audio_asset_id=audio.id, segment_idx=1, segment_name="hook", narration_text="How did this team break modern football?", start_time_sec=0.0, end_time_sec=1.0, duration_sec=1.0)
    s2 = AudioSegment(audio_asset_id=audio.id, segment_idx=2, segment_name="main_story", narration_text="The inverted fullbacks created numerical superiority.", start_time_sec=1.0, end_time_sec=2.0, duration_sec=1.0)
    s3 = AudioSegment(audio_asset_id=audio.id, segment_idx=3, segment_name="conclusion", narration_text="A tactical revolution.", start_time_sec=2.0, end_time_sec=3.0, duration_sec=1.0)
    db.add_all([s1, s2, s3])
    db.commit()

    db.refresh(script)
    db.refresh(audio)
    return script, audio


# -----------------------------------------------------------------
# 1. Video Templates Tests
# -----------------------------------------------------------------

def test_video_templates_seeded_and_updatable():
    response = client.get("/api/v1/video/templates")
    assert response.status_code == 200
    templates = response.json()
    assert len(templates) >= 3

    keys = {t["template_key"] for t in templates}
    assert "documentary" in keys
    assert "statistics" in keys
    assert "tactical_analysis" in keys

    # Test update
    doc_id = next(t["id"] for t in templates if t["template_key"] == "documentary")
    patch_res = client.patch(f"/api/v1/video/templates/{doc_id}", json={"name": "Cinematic Football Documentary"})
    assert patch_res.status_code == 200
    assert patch_res.json()["name"] == "Cinematic Football Documentary"


# -----------------------------------------------------------------
# 2. Graphics Generation Tests
# -----------------------------------------------------------------

def test_graphics_generator_all_types():
    gen = GraphicsGenerator(output_dir="temp")

    p1 = gen.render_title_headline("TEST HEADLINE", "Subheadline description")
    assert os.path.exists(p1)

    p2 = gen.render_player_card("Erling Haaland", "Man City", "Norway", "ST", {"Goals": 36, "xG": 28.4})
    assert os.path.exists(p2)

    p3 = gen.render_stat_card("RECORD BREAKER", "100%", "PERFECT DRIBBLES")
    assert os.path.exists(p3)

    p4 = gen.render_club_comparison("ARSENAL", "CHELSEA", [{"label": "Wins", "val_a": "22", "val_b": "14"}])
    assert os.path.exists(p4)

    p5 = gen.render_pitch_diagram("4-2-3-1", "ATTACKING SHAPE")
    assert os.path.exists(p5)

    p6 = gen.render_timeline("GLORY YEARS", [{"year": "2020", "label": "Debut", "detail": "Winner"}])
    assert os.path.exists(p6)

    # Clean up temp images
    for p in [p1, p2, p3, p4, p5, p6]:
        if os.path.exists(p):
            os.remove(p)


# -----------------------------------------------------------------
# 3. Subtitle Generation Tests
# -----------------------------------------------------------------

def test_subtitle_generator_srt_and_ass():
    sub_service = SubtitleService(output_dir="temp")
    scenes = [
        {"scene_order": 1, "start_time_sec": 0.0, "end_time_sec": 3.0, "subtitle_text": "Mbappe breaks the Champions League scoring record today."},
        {"scene_order": 2, "start_time_sec": 3.0, "end_time_sec": 6.0, "subtitle_text": "No player has ever scored faster in tournament history."}
    ]
    res = sub_service.generate_subtitles(project_id=888, scenes=scenes, words_per_phrase=4)

    assert os.path.exists(res["srt_path"])
    assert os.path.exists(res["ass_path"])
    assert res["total_cues"] >= 4
    assert res["timing_method"] == "estimated_segment_distribution"

    with open(res["ass_path"], "r", encoding="utf-8") as f:
        content = f.read()
        assert "PlayResX: 1080" in content
        assert "PlayResY: 1920" in content
        assert "MarginV, Encoding" in content

    for p in [res["srt_path"], res["ass_path"]]:
        if os.path.exists(p):
            os.remove(p)


# -----------------------------------------------------------------
# 4. Approval Gatekeeper Tests
# -----------------------------------------------------------------

def test_gatekeeper_rejects_unapproved_script_and_audio():
    db = SessionLocal()
    try:
        topic = ResearchTopic(title="Draft Topic", category="breaking_news", summary="Summary", approval_status="approved")
        db.add(topic)
        db.commit()

        # Unapproved script (draft)
        script = Script(
            topic_id=topic.id,
            title="Draft Script",
            hook="Hook",
            main_story="Story",
            conclusion="End",
            full_narration="Full narration",
            duration_target_sec=30,
            estimated_duration_sec=30.0,
            approval_status="draft"
        )
        db.add(script)
        db.commit()

        audio = AudioAsset(
            script_id=script.id,
            file_path="dummy.mp3",
            duration_sec=30.0,
            approval_status="approved"
        )
        db.add(audio)
        db.commit()

        # Should be rejected because script is 'draft'
        res = client.post("/api/v1/video/projects", json={"script_id": script.id, "audio_asset_id": audio.id})
        assert res.status_code == 400
        assert "approved" in res.json()["detail"].lower()

        # Now approve script but make audio 'pending'
        script.approval_status = "approved"
        audio.approval_status = "pending"
        db.commit()

        # Should be rejected because audio is 'pending'
        res2 = client.post("/api/v1/video/projects", json={"script_id": script.id, "audio_asset_id": audio.id})
        assert res2.status_code == 400
        assert "audio asset" in res2.json()["detail"].lower()

    finally:
        db.close()


# -----------------------------------------------------------------
# 5. Video Project Creation and Storyboard Planning
# -----------------------------------------------------------------

def test_video_project_lifecycle_api():
    db = SessionLocal()
    try:
        script, audio = seed_approved_script_and_audio(db, title="Pep Guardiola Inverted Fullbacks")

        # 1. Create project
        create_payload = {
            "script_id": script.id,
            "audio_asset_id": audio.id,
            "template_key": "tactical_analysis",
            "title": "Pep Guardiola Tactics Reel"
        }
        res = client.post("/api/v1/video/projects", json=create_payload)
        assert res.status_code == 200
        p_data = res.json()
        proj_id = p_data["id"]
        assert p_data["title"] == "Pep Guardiola Tactics Reel"
        assert len(p_data["scenes"]) == 3
        assert p_data["status"] == "storyboard_ready"

        # 2. Get project
        get_res = client.get(f"/api/v1/video/projects/{proj_id}")
        assert get_res.status_code == 200
        assert get_res.json()["id"] == proj_id

        # 3. Patch scene
        scene_1 = p_data["scenes"][0]
        patch_res = client.patch(f"/api/v1/video/scenes/{scene_1['id']}", json={"subtitle_text": "Updated caption phrase"})
        assert patch_res.status_code == 200
        assert patch_res.json()["subtitle_text"] == "Updated caption phrase"

        # 4. Deletion safety guard (cannot delete if approved)
        client.patch(f"/api/v1/video/projects/{proj_id}", json={"approval_status": "approved"})
        del_res = client.delete(f"/api/v1/video/projects/{proj_id}")
        assert del_res.status_code == 400
        assert "cannot delete an approved" in del_res.json()["detail"].lower()

        # Demote and delete
        client.patch(f"/api/v1/video/projects/{proj_id}", json={"approval_status": "rejected"})
        del_ok = client.delete(f"/api/v1/video/projects/{proj_id}")
        assert del_ok.status_code == 200
    finally:
        db.close()


# -----------------------------------------------------------------
# 6. Visual Asset Upload & Copyright Screening
# -----------------------------------------------------------------

def test_visual_asset_upload_and_licensing_screening():
    # Test uploading synthetic PNG asset with license_unverified
    png_data = b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x06\x00\x00\x00\x1f\x15c4\x00\x00\x00\nIDATx\x9cc\x00\x01\x00\x00\x05\x00\x01\r\n-\xb4\x00\x00\x00\x00IEND\xaeB`\x82"

    files = {"file": ("stadium_clip.png", png_data, "image/png")}
    data = {
        "title": "Stadium Background",
        "asset_type": "image",
        "source_type": "creator_upload",
        "license_type": "license_unverified"
    }

    res = client.post("/api/v1/video/assets/upload", data=data, files=files)
    assert res.status_code == 200
    asset_data = res.json()
    assert asset_data["verification_status"] == "license_unverified"
    assert len(asset_data["policy_warnings"]) > 0
    assert "copyright" in asset_data["policy_warnings"][0]["category"]

    # Verify listing
    list_res = client.get("/api/v1/video/assets?verification_status=license_unverified")
    assert list_res.status_code == 200
    assert any(a["id"] == asset_data["id"] for a in list_res.json())

    # Clean up file
    client.delete(f"/api/v1/video/assets/{asset_data['id']}")


# -----------------------------------------------------------------
# 7. Hardware Capabilities Detection
# -----------------------------------------------------------------

def test_hardware_status_api():
    res = client.get("/api/v1/video/hardware")
    assert res.status_code == 200
    data = res.json()
    assert data["ffmpeg_installed"] is True
    assert "default_mode" in data
    assert "cpu_libx264" in data["default_mode"]


# -----------------------------------------------------------------
# 8. End-to-End Rendering Pipeline (Fast Preview)
# -----------------------------------------------------------------

def test_end_to_end_rendering_workflow():
    db = SessionLocal()
    try:
        script, audio = seed_approved_script_and_audio(db, title="Fast Render Test Story")

        # 1. Create project
        create_res = client.post("/api/v1/video/projects", json={
            "script_id": script.id,
            "audio_asset_id": audio.id,
            "template_key": "documentary",
            "title": "Preview Test Project"
        })
        assert create_res.status_code == 200
        proj_id = create_res.json()["id"]

        # 2. Trigger Fast Preview Render (540x960)
        render_res = client.post(f"/api/v1/video/projects/{proj_id}/render", json={
            "project_id": proj_id,
            "is_preview": True,
            "hardware_mode": "cpu_libx264"
        })
        assert render_res.status_code == 200
        job_id = render_res.json()["id"]

        # 3. Wait for background thread completion (preview takes ~3-8s)
        max_wait = 25
        start_t = time.time()
        final_job = None

        while time.time() - start_t < max_wait:
            time.sleep(1.0)
            job_check = client.get(f"/api/v1/video/render-jobs/{job_id}")
            if job_check.status_code == 200:
                final_job = job_check.json()
                if final_job["status"] in ("completed", "failed"):
                    break

        assert final_job is not None
        assert final_job["status"] == "completed", f"Job failed with: {final_job.get('error_message')}"
        assert final_job["progress_percent"] == 100

        # 4. Check outputs
        out_res = client.get(f"/api/v1/video/outputs?project_id={proj_id}")
        assert out_res.status_code == 200
        outputs = out_res.json()
        assert len(outputs) >= 1

        out = outputs[0]
        assert os.path.exists(out["file_path"])
        assert out["resolution"] == "540x960"
        assert out["duration_sec"] > 0
        assert out["file_size_bytes"] > 1000

        # 5. Stream video output
        stream_res = client.get(f"/api/v1/video/outputs/{out['id']}/stream")
        assert stream_res.status_code == 200
        assert "video/mp4" in stream_res.headers.get("content-type", "")

        # 6. Approve video output
        app_res = client.patch(f"/api/v1/video/outputs/{out['id']}/approval", json={"approval_status": "approved"})
        assert app_res.status_code == 200
        assert app_res.json()["approval_status"] == "approved"

    finally:
        db.close()


# -----------------------------------------------------------------
# 9. VideoProductionAgent Operational Status
# -----------------------------------------------------------------

def test_video_agent_is_operational():
    agent = AGENT_REGISTRY.get("video_production")
    assert agent is not None
    assert agent.is_placeholder is False
    assert agent.status.value in ["ready", "idle"]

    # Execute telemetry query
    res = agent.execute({"action": "query"})
    assert res.status.value == "ready"
    assert "total_projects" in res.data
    assert "hardware_capabilities" in res.data
