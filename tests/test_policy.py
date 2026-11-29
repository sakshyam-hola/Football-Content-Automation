"""
FootyFlow AI - Comprehensive Automated Test Suite for Phase 2: Policy Intelligence
"""
from datetime import datetime, timezone
import pytest
from unittest.mock import patch, AsyncMock
from fastapi.testclient import TestClient

from backend.main import app
from backend.database import SessionLocal
from backend.models.policy import PolicySource, PolicySnapshot, PolicyChange, PolicyRule
from backend.services.policy_registry import OFFICIAL_POLICY_SOURCES
from backend.services.policy_crawler import policy_crawler
from backend.services.policy_diff import policy_diff_analyzer
from backend.services.policy_interpreter import policy_interpreter
from backend.services.policy_service import policy_service
from backend.services.policy_scheduler import policy_scheduler

client = TestClient(app)


SAMPLE_HTML_V1 = """
<!DOCTYPE html>
<html>
<head><title>YouTube Reused Content Policy</title></head>
<body>
  <nav><a href="/home">Home</a></nav>
  <main>
    <h1>What content can be monetized</h1>
    <p>Reused content refers to channels that repurpose someone else's content without adding significant original commentary.</p>
    <p>Creators must add significant original value, commentary, or education to monetize football clips.</p>
  </main>
  <footer>Copyright 2026 Google LLC</footer>
</body>
</html>
"""

SAMPLE_HTML_V2 = """
<!DOCTYPE html>
<html>
<head><title>YouTube Reused Content Policy - Updated</title></head>
<body>
  <nav><a href="/home">Home</a></nav>
  <main>
    <h1>What content can be monetized</h1>
    <p>Reused content refers to channels that repurpose someone else's content without adding significant original commentary.</p>
    <p>Creators must add significant original value, commentary, or education to monetize football clips.</p>
    <p>CRITICAL UPDATE: Channels utilizing AI-generated synthetic voices must provide clear on-screen disclosure or risk copyright strikes and demonetization.</p>
  </main>
  <footer>Copyright 2026 Google LLC</footer>
</body>
</html>
"""


def test_official_policy_sources_registry():
    """Verifies that all 10 official sources across YouTube, Instagram, and TikTok exist."""
    assert len(OFFICIAL_POLICY_SOURCES) >= 10
    platforms = {s["platform"] for s in OFFICIAL_POLICY_SOURCES}
    assert "youtube" in platforms
    assert "instagram" in platforms
    assert "tiktok" in platforms

    for s in OFFICIAL_POLICY_SOURCES:
        url = s["url"]
        assert any(domain in url for domain in ["support.google.com", "transparency.meta.com", "support.tiktok.com", "tiktok.com"]), f"Invalid unofficial URL: {url}"


def test_seed_official_sources_into_database():
    """Verifies seeding official sources into SQLite database."""
    db = SessionLocal()
    try:
        policy_service.seed_official_sources(db)
        sources = db.query(PolicySource).all()
        assert len(sources) >= 10
        yt_sources = [s for s in sources if s.platform == "youtube"]
        assert len(yt_sources) >= 4
    finally:
        db.close()


def test_clean_html_extraction():
    """Verifies crawler cleans HTML, strips nav/footer, and extracts SHA-256 hash."""
    parsed = policy_crawler.clean_html_content(SAMPLE_HTML_V1)
    assert parsed["title"] == "YouTube Reused Content Policy"
    assert "Reused content refers to channels" in parsed["cleaned_text"]
    assert "Home" not in parsed["cleaned_text"]
    assert "Copyright 2026 Google LLC" not in parsed["cleaned_text"]
    assert len(parsed["content_hash"]) == 64


@pytest.mark.asyncio
async def test_fetch_policy_successful_mock():
    """Verifies successful asynchronous fetch with mocked HTTP response."""
    with patch("httpx.AsyncClient.get") as mock_get:
        mock_response = AsyncMock()
        mock_response.status_code = 200
        mock_response.text = SAMPLE_HTML_V1
        mock_get.return_value = mock_response

        res = await policy_crawler.fetch_policy("https://support.google.com/youtube/answer/6162278")
        assert res["success"] is True
        assert res["status"] == "success"
        assert res["status_code"] == 200
        assert "Reused content" in res["cleaned_text"]


@pytest.mark.asyncio
async def test_fetch_policy_404_handling():
    """Verifies HTTP 404 is marked as 'unavailable' and does not crash."""
    with patch("httpx.AsyncClient.get") as mock_get:
        mock_response = AsyncMock()
        mock_response.status_code = 404
        mock_response.text = "Not Found"
        mock_get.return_value = mock_response

        res = await policy_crawler.fetch_policy("https://support.google.com/youtube/answer/nonexistent")
        assert res["success"] is False
        assert res["status"] == "unavailable"
        assert res["status_code"] == 404
        assert "404 Not Found" in res["error"]


@pytest.mark.asyncio
async def test_fetch_policy_403_access_restricted():
    """Verifies HTTP 403 access restriction is recorded gracefully without attempting illegal bypass."""
    with patch("httpx.AsyncClient.get") as mock_get:
        mock_response = AsyncMock()
        mock_response.status_code = 403
        mock_response.text = "Forbidden"
        mock_get.return_value = mock_response

        res = await policy_crawler.fetch_policy("https://transparency.meta.com/policies/restricted")
        assert res["success"] is False
        assert res["status"] == "unavailable"
        assert res["status_code"] == 403


@pytest.mark.asyncio
async def test_duplicate_snapshot_prevention():
    """Verifies that crawling identical content twice does not store duplicate snapshots."""
    db = SessionLocal()
    try:
        policy_service.seed_official_sources(db)
        source = db.query(PolicySource).filter(PolicySource.url == "https://support.google.com/youtube/answer/6162278").first()
        assert source is not None

        # Clean existing test snapshots for this source to ensure isolated test run
        db.query(PolicySnapshot).filter(PolicySnapshot.source_id == source.id).delete()
        db.commit()

        with patch("backend.services.policy_crawler.policy_crawler.fetch_policy") as mock_fetch:
            parsed = policy_crawler.clean_html_content(SAMPLE_HTML_V1)
            mock_fetch.return_value = {
                "success": True,
                "status": "success",
                "title": parsed["title"],
                "cleaned_text": parsed["cleaned_text"],
                "content_hash": parsed["content_hash"],
                "char_count": parsed["char_count"],
                "word_count": parsed["word_count"],
                "raw_html": SAMPLE_HTML_V1,
                "retrieved_at": datetime.now(timezone.utc),
            }

            # First crawl creates a snapshot
            res1 = await policy_service.collect_policies(db, source_id=source.id)
            assert res1["new_snapshots"] == 1

            # Second crawl with same content hash must be marked unchanged
            res2 = await policy_service.collect_policies(db, source_id=source.id)
            assert res2["new_snapshots"] == 0
            assert res2["unchanged_snapshots"] == 1
    finally:
        db.close()


def test_policy_diff_analysis_and_importance():
    """Verifies diff detection correctly identifies added sections and scores critical keywords."""
    parsed_v1 = policy_crawler.clean_html_content(SAMPLE_HTML_V1)["cleaned_text"]
    parsed_v2 = policy_crawler.clean_html_content(SAMPLE_HTML_V2)["cleaned_text"]

    diff_res = policy_diff_analyzer.analyze_diff(old_text=parsed_v1, new_text=parsed_v2)
    assert diff_res["has_changes"] is True
    assert len(diff_res["added_sections"]) >= 1
    assert "AI-generated synthetic voices" in diff_res["added_sections"][0]
    assert diff_res["importance_level"] in ["critical", "high"]


@pytest.mark.asyncio
async def test_policy_interpreter_fallback_when_ollama_offline():
    """Verifies heuristic rules are reliably extracted when Ollama is unavailable."""
    with patch("backend.services.ollama_service.ollama_service.check_status") as mock_ollama:
        mock_ollama.return_value = {"status": "offline", "available": False}

        parsed = policy_crawler.clean_html_content(SAMPLE_HTML_V2)["cleaned_text"]
        rules = await policy_interpreter.interpret_policy(
            platform="youtube",
            category="reused_content",
            source_url="https://support.google.com/youtube/answer/6162278",
            cleaned_text=parsed,
        )

        assert len(rules) >= 1
        rule = rules[0]
        assert "rule_description" in rule
        assert "avoid_guidance" in rule
        assert "do_guidance" in rule
        assert rule["extracted_by"] == "heuristic"
        assert rule["source_url"] == "https://support.google.com/youtube/answer/6162278"


def test_policy_api_status_and_sources():
    """Tests GET /api/v1/policy/status and GET /api/v1/policy/sources endpoints."""
    res_status = client.get("/api/v1/policy/status")
    assert res_status.status_code == 200
    data_status = res_status.json()
    assert "total_sources" in data_status
    assert "platform_breakdown" in data_status
    assert "youtube" in data_status["platform_breakdown"]

    res_sources = client.get("/api/v1/policy/sources?platform=youtube")
    assert res_sources.status_code == 200
    sources = res_sources.json()
    assert len(sources) >= 4
    for s in sources:
        assert s["platform"] == "youtube"


def test_policy_rule_verification_api():
    """Tests querying rules and updating human verification status via API."""
    db = SessionLocal()
    try:
        policy_service.seed_official_sources(db)
        source = db.query(PolicySource).first()
        
        test_rule = PolicyRule(
            source_id=source.id,
            platform=source.platform,
            category=source.category,
            rule_description="Test Transformative Commentary Standard",
            avoid_guidance="Do not use raw match clips",
            do_guidance="Add voiceover commentary",
            source_url=source.url,
            confidence_level=0.95,
            human_verification_status="unreviewed",
            extracted_by="heuristic"
        )
        db.add(test_rule)
        db.commit()
        db.refresh(test_rule)
        rule_id = test_rule.id

        res_get = client.get(f"/api/v1/policy/rules?search=Transformative")
        assert res_get.status_code == 200
        found = res_get.json()
        assert any(r["id"] == rule_id for r in found)

        res_patch = client.patch(
            f"/api/v1/policy/rules/{rule_id}/verify",
            json={"human_verification_status": "verified"}
        )
        assert res_patch.status_code == 200
        assert res_patch.json()["human_verification_status"] == "verified"

        db.delete(test_rule)
        db.commit()
    finally:
        db.close()


@pytest.mark.asyncio
async def test_scheduler_concurrency_lock():
    """Verifies scheduler blocks concurrent overlapping crawl jobs."""
    async with policy_scheduler._lock:
        res = await policy_scheduler.trigger_collection()
        assert res["status"] == "already_running"
        assert "A policy collection process is currently active" in res["message"]
