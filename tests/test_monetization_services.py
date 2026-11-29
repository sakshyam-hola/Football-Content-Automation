"""
Unit and Integration Tests for Monetization Guardian Services (Phase 7 – Stage 2).
Covers:
- OriginalityAnalyzer
- ReusedContentAnalyzer
- CopyrightRiskAnalyzer
- AIContentAnalyzer
- PlatformPolicyEvaluator
- FootballFactChecker
- RiskScoringEngine
- MonetizationLLMAdvisor (with and without Ollama mock)
"""

import pytest
import uuid
from datetime import datetime, timezone, timedelta
from unittest.mock import patch, AsyncMock, MagicMock

from backend.database import SessionLocal, init_db
from backend.models import (
    VideoProject,
    Script,
    AudioAsset,
    VisualAsset,
    StoryboardScene,
    PolicySource,
    PolicySnapshot,
    PolicyRule,
    ResearchTopic,
)
from backend.models.monetization import FindingSeverity
from backend.services.originality_analyzer import originality_analyzer
from backend.services.reused_content_analyzer import reused_content_analyzer
from backend.services.copyright_risk_analyzer import copyright_risk_analyzer
from backend.services.ai_content_analyzer import ai_content_analyzer
from backend.services.platform_policy_evaluator import platform_policy_evaluator
from backend.services.football_fact_checker import football_fact_checker
from backend.services.risk_scoring_engine import risk_scoring_engine, RiskCategory
from backend.services.monetization_llm_advisor import monetization_llm_advisor


@pytest.fixture(scope="function")
def db_session():
    init_db()
    session = SessionLocal()
    yield session
    session.rollback()
    session.close()


@pytest.fixture(scope="function")
def sample_project(db_session):
    """Creates a realistic, complete sample VideoProject with script, audio, and scenes."""
    topic = ResearchTopic(
        title="Tactical Masterclass: Arsenal High Press Breakdown",
        category="tactical_analysis",
        category_id="tactical_analysis",
        summary="Detailed breakdown of Mikel Arteta's zonal counter-press and high defensive line.",
        publication_date=datetime.now(timezone.utc) - timedelta(days=2),
        is_rumour=0,
        verification_status="verified_multi_source",
        sources=[{"name": "The Athletic", "url": "http://theathletic.com", "pub_date": "2026-11-20"}]
    )
    db_session.add(topic)
    db_session.flush()

    script = Script(
        topic_id=topic.id,
        title="Arteta's Tactical Trap Explained",
        hook="How did Arsenal suffocate Manchester City in the half-spaces?",
        introduction="Mikel Arteta deployed a strict mid block that transitioned into an aggressive counter-press.",
        main_story="Arsenal utilized an inverted fullback to create a box midfield, overloading central possession while keeping expected goals xg against to just 0.4.",
        interesting_detail="City were forced into 24 backwards passes in the first half alone.",
        conclusion="A tactical triumph that proves control begins in the middle third.",
        full_narration="How did Arsenal suffocate Manchester City? Mikel Arteta deployed a strict mid block that transitioned into an aggressive counter-press. Arsenal utilized an inverted fullback to create a box midfield, overloading central possession while keeping expected goals xg against to just 0.4. A tactical triumph.",
        duration_target_sec=45,
        word_count=52,
        is_rumour=0,
        sources=[{"name": "The Athletic", "url": "http://theathletic.com"}]
    )
    db_session.add(script)
    db_session.flush()

    audio = AudioAsset(
        script_id=script.id,
        narration_method="own_voice_recording",
        file_path="audio/arteta_voice.wav",
        mime_type="audio/wav",
        duration_sec=42.5
    )
    db_session.add(audio)
    db_session.flush()

    project = VideoProject(
        title="Arsenal Tactical Analysis Short",
        script_id=script.id,
        audio_asset_id=audio.id,
        template_id=None,
        settings={"theme_color": "#FF0000"}
    )
    db_session.add(project)
    db_session.flush()

    visual1 = VisualAsset(
        title="Pitch Formation Telestration",
        asset_type="pitch_diagram",
        file_path="graphics/pitch_diag_1.png",
        mime_type="image/png",
        source_type="synthetic_generated",
        license_type="original_generated",
        verification_status="verified"
    )
    visual2 = VisualAsset(
        title="xG Shot Comparison Chart",
        asset_type="stat_card",
        file_path="graphics/stat_card_1.png",
        mime_type="image/png",
        source_type="synthetic_generated",
        license_type="original_generated",
        verification_status="verified"
    )
    db_session.add_all([visual1, visual2])
    db_session.flush()

    scene1 = StoryboardScene(
        project_id=project.id,
        scene_order=1,
        narration_text=script.hook,
        visual_description="Dynamic 2D pitch diagram showing Arsenal 4-3-3 shape",
        asset_id=visual1.id
    )
    scene2 = StoryboardScene(
        project_id=project.id,
        scene_order=2,
        narration_text=script.main_story,
        visual_description="Animated stat radar comparison of expected goals",
        asset_id=visual2.id
    )
    db_session.add_all([scene1, scene2])
    db_session.flush()

    return {
        "topic": topic,
        "script": script,
        "audio": audio,
        "project": project,
        "visuals": [visual1, visual2],
        "scenes": [scene1, scene2]
    }


# =====================================================================
# 1. Originality Analyzer Tests
# =====================================================================

def test_originality_analyzer_high_originality(db_session, sample_project):
    project = sample_project["project"]
    result = originality_analyzer.analyze(project, session=db_session)

    assert result["originality_score"] >= 60
    assert result["risk_level"] in ["low", "medium"]
    assert any("tactical_analysis" in ind or "substantial" in ind for ind in result["positive_indicators"])
    assert any("creator_human_voiceover" in ind for ind in result["positive_indicators"])


def test_originality_analyzer_minimal_script(db_session, sample_project):
    project = sample_project["project"]
    # Change script to very short text
    script = sample_project["script"]
    script.full_narration = "Haaland scores."
    script.word_count = 2
    db_session.flush()

    result = originality_analyzer.analyze(project, session=db_session)
    assert any(f["severity"] == FindingSeverity.MEDIUM.value for f in result["findings"])
    assert "minimal_script_length" in result["negative_indicators"]


# =====================================================================
# 2. Reused Content Analyzer Tests
# =====================================================================

def test_reused_content_analyzer_unique(db_session, sample_project):
    project = sample_project["project"]
    result = reused_content_analyzer.analyze(db_session, project)

    assert result["is_reused"] is False
    assert result["highest_similarity"] < 0.85
    assert any("unique" in f["description"].lower() for f in result["findings"])


def test_reused_content_analyzer_detects_duplicate_narration(db_session, sample_project):
    project = sample_project["project"]
    script1 = sample_project["script"]

    # Create a second project copying the exact same narration text
    script2 = Script(
        topic_id=sample_project["topic"].id,
        title="Duplicate Copycat Short",
        hook=script1.hook,
        main_story=script1.main_story,
        conclusion=script1.conclusion,
        full_narration=script1.full_narration,
        duration_target_sec=45,
        word_count=script1.word_count
    )
    db_session.add(script2)
    db_session.flush()

    project2 = VideoProject(
        title="Duplicate Project",
        script_id=script2.id,
        audio_asset_id=sample_project["audio"].id
    )
    db_session.add(project2)
    db_session.flush()

    result = reused_content_analyzer.analyze(db_session, project2)
    assert result["is_reused"] is True
    assert result["highest_similarity"] == 1.0
    assert any(f["severity"] == FindingSeverity.HIGH.value and "exact script narration matches" in f["description"].lower() for f in result["findings"])


def test_reused_content_analyzer_exempts_branding_assets(db_session, sample_project):
    project = sample_project["project"]
    # Add a watermark branding asset
    branding_visual = VisualAsset(
        title="Channel Watermark Logo",
        asset_type="watermark",
        file_path="branding/logo_watermark.png",
        tags=["branding", "watermark"],
        verification_status="verified"
    )
    db_session.add(branding_visual)
    db_session.flush()

    branding_scene = StoryboardScene(
        project_id=project.id,
        scene_order=3,
        narration_text="Sub to FootyFlow",
        asset_id=branding_visual.id
    )
    db_session.add(branding_scene)
    db_session.flush()

    result = reused_content_analyzer.analyze(db_session, project)
    # Check that branding was detected and not penalized as reused footage
    assert any("legitimate channel branding" in f["description"].lower() for f in result["findings"])


# =====================================================================
# 3. Copyright Risk Analyzer Tests
# =====================================================================

def test_copyright_risk_clean_project(db_session, sample_project):
    project = sample_project["project"]
    result = copyright_risk_analyzer.analyze(db_session, project)

    assert result["has_high_copyright_risk"] is False
    assert result["has_critical"] is False


def test_copyright_risk_detects_broadcast_footage(db_session, sample_project):
    project = sample_project["project"]
    # Change a scene description to broadcast match footage
    scenes = sample_project["scenes"]
    scenes[0].visual_description = "Sky Sports Premier League match broadcast footage of the goal"
    db_session.flush()

    result = copyright_risk_analyzer.analyze(db_session, project)
    assert result["has_critical"] is True
    assert any(f["severity"] == FindingSeverity.CRITICAL.value and "broadcast" in f["description"].lower() for f in result["findings"])


def test_copyright_risk_unverified_license_and_missing_cc_by_attribution(db_session, sample_project):
    project = sample_project["project"]
    visuals = sample_project["visuals"]
    # Change visual to CC-BY without attribution
    visuals[0].license_type = "creative_commons_cc_by"
    visuals[0].attribution = None
    # Change visual2 to unverified
    visuals[1].verification_status = "license_unverified"
    visuals[1].license_type = "license_unverified"
    db_session.flush()

    result = copyright_risk_analyzer.analyze(db_session, project)
    assert result["has_high_copyright_risk"] is True
    severities = [f["severity"] for f in result["findings"]]
    assert FindingSeverity.HIGH.value in severities
    assert FindingSeverity.MEDIUM.value in severities


# =====================================================================
# 4. AI Content Analyzer Tests
# =====================================================================

def test_ai_content_analyzer_disclosures(db_session, sample_project):
    project = sample_project["project"]
    # Switch audio to AI generated
    audio = sample_project["audio"]
    audio.narration_method = "ai_generated"
    audio.voice_engine = "edge-tts"
    db_session.flush()

    result = ai_content_analyzer.analyze(db_session, project)
    assert result["has_ai_content"] is True
    assert result["ai_components"]["has_ai_voice"] is True
    assert result["required_disclosures"]["youtube"]["label_required"] is True
    assert result["required_disclosures"]["tiktok"]["label_required"] is True


def test_ai_content_analyzer_deceptive_quotes_flagged(db_session, sample_project):
    project = sample_project["project"]
    audio = sample_project["audio"]
    audio.narration_method = "ai_generated"
    script = sample_project["script"]
    script.full_narration = "Haaland said to me in my interview with him that he plans to leave tomorrow."
    db_session.flush()

    result = ai_content_analyzer.analyze(db_session, project)
    assert result["ai_components"]["photorealistic_real_person_risk"] is True
    assert any(f["severity"] == FindingSeverity.HIGH.value and "direct quotes" in f["description"].lower() for f in result["findings"])


# =====================================================================
# 5. Platform Policy Evaluator Tests
# =====================================================================

def test_platform_policy_evaluator_stale_and_missing_sources(db_session, sample_project):
    project = sample_project["project"]

    # Seed stale source for YouTube
    stale_source = PolicySource(
        platform="youtube",
        category="monetization",
        name="YouTube Partner Guidelines",
        url=f"http://example.com/yt_{uuid.uuid4().hex}",
        last_crawled_at=datetime.now(timezone.utc) - timedelta(days=45),
        last_status="success",
        is_active=1
    )
    db_session.add(stale_source)
    db_session.flush()

    # Deactivate any existing instagram sources to test missing policy sources check
    db_session.query(PolicySource).filter(PolicySource.platform == "instagram").update({"is_active": 0})
    db_session.flush()

    results = platform_policy_evaluator.evaluate_all(db_session, project)

    # YouTube has stale source
    yt_findings = results["youtube"]
    assert any("older than 30 days" in f["description"].lower() for f in yt_findings)

    # Instagram has no sources seeded
    ig_findings = results["instagram"]
    assert any("no active policy sources" in f["description"].lower() for f in ig_findings)


# =====================================================================
# 6. Football Fact-Checking Integration Tests
# =====================================================================

def test_fact_checking_speculation_flagged_when_asserted_as_confirmed(db_session, sample_project):
    project = sample_project["project"]
    script = sample_project["script"]
    # Mark topic as transfer rumour
    sample_project["topic"].is_rumour = 1
    script.is_rumour = 1
    script.full_narration = "Mbappe transfer deal done and officially signed with Real Madrid confirmed here we go."
    db_session.flush()

    result = football_fact_checker.audit_project_facts(db_session, project)
    assert result["is_factually_sound"] is False
    assert any(f["severity"] == FindingSeverity.HIGH.value and "defamatory or false transfer" in f["description"].lower() for f in result["findings"])


def test_fact_checking_sound_editorial(db_session, sample_project):
    project = sample_project["project"]
    result = football_fact_checker.audit_project_facts(db_session, project)
    assert result["is_factually_sound"] is True
    assert any(f["severity"] == FindingSeverity.INFO.value and "source citations" in f["description"].lower() for f in result["findings"])


# =====================================================================
# 7. Risk Scoring Engine Tests
# =====================================================================

def test_risk_scoring_engine_critical_non_averaging():
    """CRITICAL finding must result in 'blocked' without being averaged away by low or info."""
    findings = [
        {"severity": "info", "description": "Good pacing"},
        {"severity": "low", "description": "Minor formatting"},
        {"severity": "critical", "description": "Copyrighted match footage"}
    ]
    result = risk_scoring_engine.score_findings(findings)
    assert result["risk_category"] == RiskCategory.BLOCKED.value
    assert "Blocked" in result["escalation_reasons"][0]


def test_risk_scoring_engine_info_excluded_from_score():
    """INFO findings must have 0 weight and not elevate score."""
    findings = [
        {"severity": "info", "description": "Info 1"},
        {"severity": "info", "description": "Info 2"},
        {"severity": "info", "description": "Info 3"}
    ]
    result = risk_scoring_engine.score_findings(findings)
    assert result["risk_score"] == 0
    assert result["risk_category"] == RiskCategory.LOW_RISK.value


def test_risk_scoring_engine_incomplete():
    """Missing essential evidence returns INCOMPLETE category."""
    result = risk_scoring_engine.score_findings([], is_missing_essential_evidence=True)
    assert result["risk_category"] == RiskCategory.INCOMPLETE.value


def test_risk_scoring_engine_multi_platform_isolation():
    """Platform scoring isolates findings for each platform."""
    general = [{"severity": "low", "description": "General style note"}]
    plat_findings = {
        "youtube": [{"severity": "critical", "description": "YouTube broadcast strike"}],
        "tiktok": [{"severity": "info", "description": "TikTok AI toggle note"}]
    }
    combined = risk_scoring_engine.combine_platform_assessments(plat_findings, general)
    assert combined["platforms"]["youtube"]["risk_category"] == RiskCategory.BLOCKED.value
    assert combined["platforms"]["tiktok"]["risk_category"] == RiskCategory.LOW_RISK.value
    assert combined["overall"]["risk_category"] == RiskCategory.BLOCKED.value


# =====================================================================
# 8. Ollama LLM Advisor Tests
# =====================================================================

@pytest.mark.asyncio
async def test_llm_advisor_offline_fallback():
    """When Ollama is offline or returns an error, advisor falls back safely without modifying findings."""
    findings = [
        {"severity": "high", "description": "Unverified image asset", "recommendation": "Verify license"}
    ]
    # Mock ollama_service.check_status returning offline
    with patch("backend.services.monetization_llm_advisor.ollama_service.check_status", new_callable=AsyncMock) as mock_status:
        mock_status.return_value = {"available": False, "status": "offline"}

        result = await monetization_llm_advisor.generate_explanation(
            video_title="Arsenal Short",
            overall_risk="high_risk",
            findings=findings,
            platform="youtube"
        )

        assert result["is_ai_generated"] is False
        assert result["status"] == "heuristic_fallback"
        assert "High monetization risk" in result["summary"]
        assert len(result["action_items"]) >= 1


@pytest.mark.asyncio
async def test_llm_advisor_online_mock():
    """When Ollama is online and returns valid text, output is captured with is_ai_generated=True."""
    findings = [{"severity": "info", "description": "Original narration"}]

    with patch("backend.services.monetization_llm_advisor.ollama_service.check_status", new_callable=AsyncMock) as mock_status, \
         patch("httpx.AsyncClient.post", new_callable=AsyncMock) as mock_post:

        mock_status.return_value = {"available": True, "status": "online"}
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "response": "Summary: Video is compliant with YouTube policies.\nAction Items:\n1. Enable AI disclosure tag.\n2. Proceed to publishing."
        }
        mock_post.return_value = mock_response

        result = await monetization_llm_advisor.generate_explanation(
            video_title="Arsenal Short",
            overall_risk="low_risk",
            findings=findings,
            platform="youtube"
        )

        assert result["is_ai_generated"] is True
        assert result["status"] == "success"
        assert "YouTube policies" in result["summary"]
