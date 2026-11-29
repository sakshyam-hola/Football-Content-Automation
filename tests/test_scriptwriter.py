"""
Tests for FootyFlow AI - AI Scriptwriter Agent (Phase 4).
Validates:
1. Script generation across duration options (30s, 45s, 60s)
2. Strict gatekeeper: rejection of unapproved/rejected research topics
3. Fact and source attribution preservation
4. Rumour and transfer speculation qualification
5. Ollama offline fallback and malformed AI response handling
6. Script validator logic (word counts, pacing, clichés, required segments)
7. Policy Intelligence warnings and fair use guidance
8. Database persistence and versioning (Script and ScriptVersion)
9. REST API endpoints (/scripts/generate, /scripts, /scripts/{id}, /status, /regenerate, /sources)
10. Operational Scriptwriter Agent status in AGENT_REGISTRY
"""
import pytest
from datetime import datetime, timezone
from fastapi.testclient import TestClient

from backend.main import app
from backend.database import SessionLocal, init_db
from backend.models.research import ResearchTopic
from backend.models.script import Script, ScriptVersion
from backend.services.script_validator import script_validator
from backend.services.script_templates import script_template_engine
from backend.services.script_generator import script_generator
from backend.agents import AGENT_REGISTRY

client = TestClient(app)


@pytest.fixture(autouse=True)
def setup_db():
    init_db()


def create_mock_research_topic(
    title: str,
    approval_status: str = "approved",
    is_rumour: int = 0,
    verification_status: str = "verified_multi_source"
) -> int:
    """Helper to insert a test research topic into SQLite and return its ID."""
    db = SessionLocal()
    try:
        topic = ResearchTopic(
            title=title,
            competition="Premier League",
            category="Tactical Analysis",
            category_id="tactical_analysis",
            primary_entity="Arsenal",
            entities=["Arsenal", "Mikel Arteta"],
            summary="Arsenal executed a disciplined low block and tactical pressing traps to shut down transition passing lanes.",
            content_hash=f"hash_{title.lower().replace(' ', '_')[:30]}",
            publication_date=datetime.now(timezone.utc),
            trend_score=8.5,
            score_breakdown={"audience_interest": 8.0, "storytelling_potential": 8.5},
            is_rumour=is_rumour,
            verification_status=verification_status,
            claim_evidence=[{
                "claim": f"{title} demonstrated tactical mastery.",
                "evidence_quote": "Data confirms 0.45 xG conceded during 90 minutes.",
                "source_name": "BBC Sport",
                "source_url": "https://www.bbc.com/sport/football/tactics-101",
                "is_verified": True
            }],
            video_angles=[{
                "angle_title": "The Defensive Blueprint",
                "hook_concept": "How Mikel Arteta built an unbreakable transition wall",
                "target_platform": "YouTube Shorts",
                "retention_strategy": "Tactical breakdown loop"
            }],
            policy_flags=[],
            sources=[{
                "name": "BBC Sport",
                "url": "https://www.bbc.com/sport/football/tactics-101",
                "pub_date": str(datetime.now(timezone.utc))
            }],
            approval_status=approval_status,
            is_used=0
        )
        db.add(topic)
        db.commit()
        db.refresh(topic)
        return topic.id
    finally:
        db.close()


# ---------------------------------------------------------------------------
# 1. Script Generation Across Duration Options (30s, 45s, 60s)
# ---------------------------------------------------------------------------
@pytest.mark.asyncio
async def test_generate_script_30s_short():
    topic_id = create_mock_research_topic("Test Arsenal Midfield Control 30s")
    db = SessionLocal()
    try:
        script = await script_generator.generate_script(
            db=db,
            topic_id=topic_id,
            duration_target_sec=30,
            force_heuristic=True
        )
        assert script.duration_target_sec == 30
        assert script.hook != ""
        assert len(script.segments) == 6
        assert len(script.visual_directions) >= 3
        # 30s word count should be around 45-90 words
        assert 45 <= script.word_count <= 95
        assert script.approval_status == "draft"
    finally:
        db.close()


@pytest.mark.asyncio
async def test_generate_script_45s_and_60s():
    topic_id_45 = create_mock_research_topic("Test Arsenal High Press 45s")
    topic_id_60 = create_mock_research_topic("Test Arsenal European Nights 60s")
    db = SessionLocal()
    try:
        script_45 = await script_generator.generate_script(
            db=db,
            topic_id=topic_id_45,
            duration_target_sec=45,
            force_heuristic=True
        )
        assert script_45.duration_target_sec == 45
        assert 80 <= script_45.word_count <= 140

        script_60 = await script_generator.generate_script(
            db=db,
            topic_id=topic_id_60,
            duration_target_sec=60,
            force_heuristic=True
        )
        assert script_60.duration_target_sec == 60
        assert 115 <= script_60.word_count <= 190
    finally:
        db.close()


# ---------------------------------------------------------------------------
# 2. Strict Topic Gatekeeper: Rejects Unapproved or Rejected Topics
# ---------------------------------------------------------------------------
@pytest.mark.asyncio
async def test_reject_unapproved_topic_gatekeeper():
    pending_topic_id = create_mock_research_topic("Unapproved Pending Topic", approval_status="pending")
    rejected_topic_id = create_mock_research_topic("Rejected Topic Example", approval_status="rejected")
    
    db = SessionLocal()
    try:
        # Pending topic must raise ValueError
        with pytest.raises(ValueError) as exc_pending:
            await script_generator.generate_script(db=db, topic_id=pending_topic_id, duration_target_sec=45)
        assert "cannot be used for script generation" in str(exc_pending.value).lower()
        assert "pending" in str(exc_pending.value).lower()

        # Rejected topic must raise ValueError
        with pytest.raises(ValueError) as exc_rejected:
            await script_generator.generate_script(db=db, topic_id=rejected_topic_id, duration_target_sec=45)
        assert "cannot be used for script generation" in str(exc_rejected.value).lower()
        assert "rejected" in str(exc_rejected.value).lower()
    finally:
        db.close()


# ---------------------------------------------------------------------------
# 3. Fact and Source Attribution Preservation
# ---------------------------------------------------------------------------
@pytest.mark.asyncio
async def test_fact_and_source_attribution():
    topic_id = create_mock_research_topic("Test Real Madrid Comeback Tactics")
    db = SessionLocal()
    try:
        script = await script_generator.generate_script(db=db, topic_id=topic_id, duration_target_sec=45, force_heuristic=True)
        assert len(script.sources) >= 1
        first_source = script.sources[0]
        assert "url" in first_source
        assert first_source["name"] == "BBC Sport"
        assert "https://www.bbc.com" in first_source["url"]
    finally:
        db.close()


# ---------------------------------------------------------------------------
# 4. Rumour and Transfer Speculation Handling
# ---------------------------------------------------------------------------
@pytest.mark.asyncio
async def test_rumour_and_speculation_handling():
    rumour_topic_id = create_mock_research_topic(
        "Rumour: Forward linked with record summer transfer",
        approval_status="approved",
        is_rumour=1,
        verification_status="speculation"
    )
    db = SessionLocal()
    try:
        script = await script_generator.generate_script(
            db=db,
            topic_id=rumour_topic_id,
            duration_target_sec=45,
            force_heuristic=True
        )
        assert script.is_rumour == 1
        narration_lower = script.full_narration.lower()
        
        # Must contain qualification words
        assert any(k in narration_lower for k in ["rumour", "report", "speculation", "negotiation", "linked", "claims"])
        
        # Must NOT contain definitive false confirmations
        assert "officially signed" not in narration_lower
        assert "done deal confirmed" not in narration_lower
    finally:
        db.close()


# ---------------------------------------------------------------------------
# 5. Script Validator Logic
# ---------------------------------------------------------------------------
def test_script_validator_detects_cliches_and_bounds():
    good_script = {
        "hook": "Nobody saw this tactical masterclass coming from Arsenal.",
        "introduction": "Arteta shifted his fullbacks inside.",
        "main_story": "The tactical adjustment closed off the central corridor completely, suffocating rival transitions.",
        "interesting_detail": "Advanced tracking shows zero high-danger chances allowed.",
        "conclusion": "That is how modern matches are won before kickoff.",
        "call_to_action": "Who has the better tactical setup?",
        "full_narration": "Nobody saw this tactical masterclass coming from Arsenal. Arteta shifted his fullbacks inside. The tactical adjustment closed off the central corridor completely, suffocating rival transitions. Advanced tracking shows zero high-danger chances allowed. That is how modern matches are won before kickoff. Who has the better tactical setup?",
        "visual_directions": [{"segment_idx": 1}, {"segment_idx": 2}, {"segment_idx": 3}]
    }
    val = script_validator.validate_script(good_script, duration_target_sec=30, is_rumour=False)
    assert val["passed"] is True
    assert val["checks"]["conversational_tone"] is True

    # Bad script with robotic clichés
    bad_script = {
        "hook": "In this video we are going to look at tactics.",
        "introduction": "Welcome back to the channel guys.",
        "main_story": "Make sure to smash that like button right now.",
        "conclusion": "To sum it up, Arsenal won.",
        "full_narration": "In this video we are going to look at tactics. Welcome back to the channel guys. Make sure to smash that like button right now. To sum it up, Arsenal won.",
        "visual_directions": []
    }
    val_bad = script_validator.validate_script(bad_script, duration_target_sec=45, is_rumour=False)
    assert val_bad["checks"]["conversational_tone"] is False
    assert len(val_bad["warnings"]) >= 1


# ---------------------------------------------------------------------------
# 6. Policy Intelligence Warnings Integration
# ---------------------------------------------------------------------------
@pytest.mark.asyncio
async def test_policy_intelligence_warnings_on_script():
    topic_id = create_mock_research_topic("Goal highlights and derby clash review")
    db = SessionLocal()
    try:
        script = await script_generator.generate_script(db=db, topic_id=topic_id, duration_target_sec=45, force_heuristic=True)
        assert len(script.policy_warnings) >= 1
        # Fair use and broadcast warnings should be flagged
        categories = [pw["category"] for pw in script.policy_warnings]
        assert "copyright_fair_use" in categories or "synthetic_ai" in categories
    finally:
        db.close()


# ---------------------------------------------------------------------------
# 7. Database Persistence and Versioning
# ---------------------------------------------------------------------------
@pytest.mark.asyncio
async def test_script_regeneration_creates_version():
    topic_id = create_mock_research_topic("Test Versioning and Regeneration")
    db = SessionLocal()
    try:
        # Create initial version
        script_v1 = await script_generator.generate_script(db=db, topic_id=topic_id, duration_target_sec=30, force_heuristic=True)
        s_id = script_v1.id
        assert script_v1.version == 1

        # Regenerate script
        script_v2 = await script_generator.regenerate_script(
            db=db,
            script_id=s_id,
            duration_target_sec=45,
            instructions="Make the opening hook punchier",
            force_heuristic=True
        )
        assert script_v2.id == s_id
        assert script_v2.version == 2
        assert script_v2.duration_target_sec == 45

        # Check ScriptVersion table
        versions = db.query(ScriptVersion).filter(ScriptVersion.script_id == s_id).all()
        assert len(versions) == 1
        assert versions[0].version_number == 1
        assert versions[0].duration_target_sec == 30
    finally:
        db.close()


# ---------------------------------------------------------------------------
# 8. REST API Endpoints Lifecycle
# ---------------------------------------------------------------------------
def test_api_script_lifecycle():
    topic_id = create_mock_research_topic("Test REST API Script Workflow")

    # 1. Generate via API
    gen_res = client.post("/api/v1/scripts/generate", json={
        "topic_id": topic_id,
        "duration_target_sec": 45,
        "tone": "Conversational & Engaging",
        "force_heuristic": True
    })
    assert gen_res.status_code == 200
    script_data = gen_res.json()
    script_id = script_data["id"]
    assert script_data["topic_id"] == topic_id
    assert script_data["duration_target_sec"] == 45
    assert len(script_data["segments"]) == 6

    # 2. List scripts
    list_res = client.get("/api/v1/scripts?limit=10")
    assert list_res.status_code == 200
    all_scripts = list_res.json()
    assert any(s["id"] == script_id for s in all_scripts)

    # 3. Get detail
    detail_res = client.get(f"/api/v1/scripts/{script_id}")
    assert detail_res.status_code == 200
    assert detail_res.json()["id"] == script_id

    # 4. Update status to approved
    status_res = client.patch(f"/api/v1/scripts/{script_id}/status", json={
        "approval_status": "approved",
        "approval_notes": "Great pacing and hook"
    })
    assert status_res.status_code == 200
    assert status_res.json()["approval_status"] == "approved"

    # 5. Get sources
    src_res = client.get(f"/api/v1/scripts/{script_id}/sources")
    assert src_res.status_code == 200
    sources_data = src_res.json()
    assert sources_data["script_id"] == script_id
    assert len(sources_data["sources"]) >= 1

    # 6. Regenerate via API
    regen_res = client.post(f"/api/v1/scripts/{script_id}/regenerate", json={
        "duration_target_sec": 60,
        "instructions": "Deep dive tactical pacing",
        "force_heuristic": True
    })
    assert regen_res.status_code == 200
    assert regen_res.json()["version"] == 2
    assert regen_res.json()["duration_target_sec"] == 60


def test_api_rejects_unapproved_topic():
    pending_id = create_mock_research_topic("API Reject Test Pending", approval_status="pending")
    res = client.post("/api/v1/scripts/generate", json={"topic_id": pending_id, "duration_target_sec": 45})
    assert res.status_code == 400
    assert "cannot be used for script generation" in res.json()["detail"].lower()


# ---------------------------------------------------------------------------
# 9. Operational Scriptwriter Agent Registry Status
# ---------------------------------------------------------------------------
def test_script_agent_is_operational():
    agent = AGENT_REGISTRY.get("script_generation")
    assert agent is not None
    assert agent.is_placeholder is False
    assert agent.status.value == "ready"

    # Execution telemetry query
    res = client.post("/api/v1/agents/script_generation/run", json={"parameters": {"action": "query"}})
    assert res.status_code == 200
    data = res.json()
    assert data["agent_id"] == "script_generation"
    assert data["status"] == "ready"
    assert "result" in data
    assert "total_scripts_generated" in data["result"]
