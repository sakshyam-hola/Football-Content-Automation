"""
Tests for FootyFlow AI - Football Research Agent (Phase 3).
Validates:
1. Entity extraction (clubs, players, managers, competitions)
2. Rumour vs Fact classification
3. Claim extraction and source attribution
4. Multi-source cross-corroboration
5. 12-Category classification
6. Vertical 9:16 angle generation (with heuristic fallback)
7. Transparent 6-factor scoring breakdown
8. Policy Intelligence screening for topics
9. End-to-end research discovery pipeline with deduplication
10. REST API endpoints (categories, sources, discovery, topic approval, angles)
11. Operational FootballResearchAgent status in Agent Registry
"""
import pytest
from datetime import datetime, timezone
from fastapi.testclient import TestClient

from backend.main import app
from backend.database import SessionLocal, init_db
from backend.models.research import ResearchTopic, ResearchCategoryConfig, ResearchSource
from backend.services.entity_extractor import entity_extractor
from backend.services.fact_checker import fact_checker
from backend.services.angle_generator import angle_generator
from backend.services.topic_scorer import topic_scorer
from backend.services.policy_filter import research_policy_filter
from backend.services.research_service import research_service
from backend.services.research_registry import RESEARCH_CATEGORIES
from backend.agents import AGENT_REGISTRY

client = TestClient(app)


@pytest.fixture(autouse=True)
def ensure_db():
    init_db()


# ---------------------------------------------------------------------------
# 1. Entity Extraction Tests
# ---------------------------------------------------------------------------
def test_entity_extractor_finds_entities():
    text = "Real Madrid and manager Carlo Ancelotti are preparing Kylian Mbappe for the Champions League clash against Arsenal."
    result = entity_extractor.extract_entities(text)
    
    assert "Real Madrid" in result["clubs"] or "Arsenal" in result["clubs"]
    assert "Kylian Mbappé" in result["players"]
    assert "Carlo Ancelotti" in result["managers"]
    assert "Champions League" in result["competition"]
    assert result["primary_entity"] != "General Football"


# ---------------------------------------------------------------------------
# 2. Fact vs Rumour Classification Tests
# ---------------------------------------------------------------------------
def test_fact_checker_identifies_rumours():
    rumour_title = "Arsenal reportedly in talks for €80m transfer deal for striker"
    rumour_summary = "Sources claim personal terms are close to being agreed with agent."
    is_rumour, flag = fact_checker.classify_rumour_status(rumour_title, rumour_summary)
    assert is_rumour is True
    assert flag == "speculation"

    confirmed_title = "Official Statement: Mikel Arteta signs new three-year contract"
    confirmed_summary = "The club has officially announced the contract extension on Friday."
    is_rumour_conf, flag_conf = fact_checker.classify_rumour_status(confirmed_title, confirmed_summary)
    assert is_rumour_conf is False
    assert flag_conf == "confirmed_report"


# ---------------------------------------------------------------------------
# 3. Claim Extraction Tests
# ---------------------------------------------------------------------------
def test_claim_extraction():
    title = "Pep Guardiola confirms Kevin De Bruyne injury timeline"
    summary = "The manager stated in the press conference that De Bruyne will miss four weeks due to a hamstring strain."
    claims = fact_checker.extract_claims(title, summary, "BBC Sport", "https://www.bbc.com/sport/football/12345")
    
    assert len(claims) >= 1
    first_claim = claims[0]
    assert "claim" in first_claim
    assert first_claim["source_name"] == "BBC Sport"
    assert first_claim["source_url"] == "https://www.bbc.com/sport/football/12345"
    assert "is_verified" in first_claim


# ---------------------------------------------------------------------------
# 4. Multi-Source Cross-Corroboration Tests
# ---------------------------------------------------------------------------
def test_multi_source_cross_verification():
    candidate_title = "Mbappe suffers ankle sprain before El Clasico"
    candidate_entities = ["Mbappe", "Real Madrid"]
    
    pool = [
        {
            "title": "Mbappe injury update: Real Madrid forward out of El Clasico",
            "summary": "Medical scans reveal minor sprain for French star Mbappe at Real Madrid.",
            "source_name": "Sky Sports",
            "url": "https://www.skysports.com/football/mbappe"
        },
        {
            "title": "Bundesliga highlights: Bayern Munich win 4-0",
            "summary": "Harry Kane scores hat-trick in Munich.",
            "source_name": "ESPN FC",
            "url": "https://www.espn.com/football/bayern"
        }
    ]
    
    status, corroborating = fact_checker.cross_verify_with_sources(
        candidate_title=candidate_title,
        candidate_entities=candidate_entities,
        all_collected_articles=pool,
        current_source_url="https://www.marca.com/mbappe"
    )
    
    assert status == "verified_multi_source"
    assert len(corroborating) == 1
    assert corroborating[0]["name"] == "Sky Sports"


# ---------------------------------------------------------------------------
# 5. Category Classification Tests
# ---------------------------------------------------------------------------
def test_12_category_classification():
    enabled = [c["id"] for c in RESEARCH_CATEGORIES]
    
    # Messi & Ronaldo
    cat_id, _ = research_service.classify_category(
        "Lionel Messi breaks MLS assist record in front of 70,000 fans",
        "Inter Miami victory featured historic performance.",
        {},
        enabled
    )
    assert cat_id == "messi_ronaldo"
    
    # El Clasico Giants
    cat_id2, _ = research_service.classify_category(
        "Real Madrid and Barcelona battle for supremacy at Santiago Bernabeu",
        "El Clasico tactical preview.",
        {},
        enabled
    )
    assert cat_id2 == "el_clasico_giants"
    
    # Tactical analysis
    cat_id3, _ = research_service.classify_category(
        "How Arne Slot's low block and pressing traps unlocked the midfield",
        "Detailed tactical analysis of half space exploitation.",
        {},
        enabled
    )
    assert cat_id3 == "tactical_analysis"


# ---------------------------------------------------------------------------
# 6. Video Angle Generation Tests (Heuristic Fallback)
# ---------------------------------------------------------------------------
@pytest.mark.asyncio
async def test_angle_generator_fallback():
    angles = await angle_generator.generate_angles(
        title="Erling Haaland reaches 100 Premier League goals in record time",
        category="Football Statistics & Records",
        primary_entity="Erling Haaland",
        summary="Haaland reached the century milestone faster than Alan Shearer.",
        is_rumour=False
    )
    
    assert len(angles) >= 3
    for a in angles:
        assert "angle_title" in a
        assert "hook_concept" in a
        assert "target_platform" in a
        assert "retention_strategy" in a


# ---------------------------------------------------------------------------
# 7. Transparent 6-Factor Scoring Tests
# ---------------------------------------------------------------------------
def test_topic_scoring_breakdown():
    score_data = topic_scorer.score_topic(
        title="Lamine Yamal vs Arda Guler: Who has the higher ceiling?",
        category_id="player_comparisons",
        primary_entity="Lamine Yamal",
        entities_count=3,
        is_rumour=False,
        verification_status="verified_multi_source",
        pub_date=datetime.now(timezone.utc),
        category_priority_weight=1.2
    )
    
    assert 0.0 <= score_data["trend_score"] <= 10.0
    breakdown = score_data["score_breakdown"]
    assert "audience_interest" in breakdown
    assert "storytelling_potential" in breakdown
    assert "information_availability" in breakdown
    assert "timeliness" in breakdown
    assert "originality" in breakdown
    assert "football_relevance" in breakdown
    assert "disclaimer" in breakdown


# ---------------------------------------------------------------------------
# 8. Policy Intelligence Screening Tests
# ---------------------------------------------------------------------------
def test_policy_filter_screening():
    db = SessionLocal()
    try:
        flags = research_policy_filter.evaluate_topic_policies(
            db=db,
            title="Leaked Premier League full match highlights broadcast clips",
            category="Breaking Football News",
            is_rumour=False,
            summary="Watch entire goals and official broadcast broadcast feed footage."
        )
        assert any(f["category"] == "copyright_fair_use" for f in flags)
        assert any(f["category"] == "synthetic_ai" for f in flags)
    finally:
        db.close()


# ---------------------------------------------------------------------------
# 9. End-to-End Discovery Pipeline with Mock Articles & Deduplication
# ---------------------------------------------------------------------------
@pytest.mark.asyncio
async def test_research_discovery_workflow_hermetic():
    db = SessionLocal()
    try:
        # Clean any prior test topics with this title to ensure test isolation
        test_title = "Unique Test Bellingham goal seals Borussia Dortmund comeback"
        db.query(ResearchTopic).filter(ResearchTopic.title == test_title).delete()
        db.commit()

        mock_feed = [
            {
                "title": test_title,
                "summary": "Historic retrospective look at Bellingham's early Champions League masterclass.",
                "source_name": "UEFA Official",
                "url": "https://www.uefa.com/stories/bellingham-wonder-goal",
                "publication_date": datetime.now(timezone.utc)
            },
            {
                "title": test_title,  # Duplicate title
                "summary": "Duplicate entry to test hashing and deduplication filter.",
                "source_name": "BBC Sport",
                "url": "https://www.bbc.com/sport/football/duplicate",
                "publication_date": datetime.now(timezone.utc)
            }
        ]
        
        result = await research_service.discover_topics(
            db=db,
            max_topics=5,
            force_refresh=False,
            feed_items_override=mock_feed
        )
        
        assert result["articles_collected"] == 2
        assert result["topics_discovered"] >= 1
        assert result["duplicates_skipped"] >= 1
        
        discovered = result["topics"]
        first_topic = discovered[0]
        assert first_topic.title == test_title
        assert first_topic.approval_status == "pending"
        assert len(first_topic.video_angles) >= 1
    finally:
        db.close()


# ---------------------------------------------------------------------------
# 10. REST API Endpoint Tests
# ---------------------------------------------------------------------------
def test_api_categories_endpoints():
    # List categories
    res = client.get("/api/v1/research/categories")
    assert res.status_code == 200
    cats = res.json()
    assert len(cats) >= 12
    
    # Toggle category via PATCH
    target_id = cats[0]["category_id"]
    update_res = client.patch(f"/api/v1/research/categories/{target_id}", json={"is_enabled": False, "priority_weight": 0.5})
    assert update_res.status_code == 200
    updated = update_res.json()
    assert updated["is_enabled"] == 0
    assert updated["priority_weight"] == 0.5
    
    # Re-enable
    client.patch(f"/api/v1/research/categories/{target_id}", json={"is_enabled": True, "priority_weight": 1.0})


def test_api_sources_endpoints():
    res = client.get("/api/v1/research/sources")
    assert res.status_code == 200
    sources = res.json()
    assert len(sources) >= 5
    
    first_id = sources[0]["id"]
    toggle_res = client.patch(f"/api/v1/research/sources/{first_id}/toggle", json={"is_active": False})
    assert toggle_res.status_code == 200
    data = toggle_res.json()
    assert data["is_active"] == 0
    
    # Restore active
    client.patch(f"/api/v1/research/sources/{first_id}/toggle", json={"is_active": True})


def test_api_topics_and_approval_workflow():
    # Query topics
    res = client.get("/api/v1/research/topics?limit=10")
    assert res.status_code == 200
    topics = res.json()
    
    if len(topics) > 0:
        target_topic = topics[0]
        topic_id = target_topic["id"]
        
        # Approve via PATCH
        app_res = client.patch(
            f"/api/v1/research/topics/{topic_id}/status",
            json={"approval_status": "approved", "approval_notes": "Great angle for Shorts"}
        )
        assert app_res.status_code == 200
        assert app_res.json()["approval_status"] == "approved"
        
        # Regenerate angles via POST
        angle_res = client.post(f"/api/v1/research/topics/{topic_id}/angles")
        assert angle_res.status_code == 200
        updated_angles = angle_res.json()["video_angles"]
        assert len(updated_angles) >= 1


# ---------------------------------------------------------------------------
# 11. Agent Registry Operational State Test
# ---------------------------------------------------------------------------
def test_football_research_agent_is_operational():
    agent = AGENT_REGISTRY.get("football_research")
    assert agent is not None
    assert agent.is_placeholder is False
    assert agent.status.value == "ready"
    
    # Running operational research agent returns status 'ready' with research telemetry
    res = client.post("/api/v1/agents/football_research/run", json={"parameters": {"action": "query"}})
    assert res.status_code == 200
    data = res.json()
    assert data["agent_id"] == "football_research"
    assert data["status"] == "ready"
    assert "result" in data
    assert "total_topics_tracked" in data["result"]
