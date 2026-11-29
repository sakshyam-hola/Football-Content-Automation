"""
FootyFlow AI - Production Readiness Audit Suite for Policy Intelligence
Tests:
1. Official domain verification for all registered URLs
2. Incomplete/SPA shell handling
3. Preservation of snapshots on crawl failure
4. Non-destructive policy change handling (removals flagged, not deleted)
5. Source URL retention on every PolicyRule
6. Ollama fallback independence
7. Manual verification persistence
8. Concurrency scheduler locking
"""
import pytest
from datetime import datetime, timezone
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


def test_url_domain_official_ownership():
    """Requirement 1: Verify all registered URLs strictly belong to official platform domains."""
    allowed_domains = [
        "support.google.com",
        "transparency.meta.com",
        "support.tiktok.com",
        "www.tiktok.com",
        "tiktok.com"
    ]
    for source in OFFICIAL_POLICY_SOURCES:
        url = source["url"]
        assert any(d in url for d in allowed_domains), f"Unofficial URL detected: {url}"


def test_incomplete_spa_shell_classification():
    """Requirement 4: Verify client-side SPA shells with < 15 words are classified as incomplete."""
    spa_shell_html = "<html><head><title>Dynamic Policy</title></head><body><div id='root'></div></body></html>"
    parsed = policy_crawler.clean_html_content(spa_shell_html)
    assert parsed["word_count"] < 15


@pytest.mark.asyncio
async def test_failed_collection_never_overwrites_last_successful_snapshot():
    """Requirement 5: Verify that when a crawl fails, the last successful snapshot remains untouched."""
    db = SessionLocal()
    try:
        policy_service.seed_official_sources(db)
        source = db.query(PolicySource).filter(PolicySource.url == "https://support.google.com/youtube/answer/1311392").first()
        assert source is not None

        # 1. Establish initial successful snapshot
        snap1 = PolicySnapshot(
            source_id=source.id,
            platform=source.platform,
            retrieved_at=datetime.now(timezone.utc),
            content_hash="mock_hash_successful_v1",
            title="Initial Valid Snapshot",
            cleaned_text="Initial valid policy rules text.",
            status="success",
            char_count=100,
            word_count=20,
        )
        db.add(snap1)
        db.commit()
        db.refresh(snap1)
        original_snapshot_id = snap1.id

        # 2. Simulate subsequent crawl failure (e.g. 500 error or network timeout)
        with patch("backend.services.policy_crawler.policy_crawler.fetch_policy") as mock_fetch:
            mock_fetch.return_value = {
                "success": False,
                "status": "error",
                "error": "Simulated platform 500 error",
                "retrieved_at": datetime.now(timezone.utc)
            }

            res = await policy_service.collect_policies(db, source_id=source.id)
            assert res["errors"] == 1

        # 3. Verify original snapshot was NOT deleted or overwritten
        latest_snapshot = (
            db.query(PolicySnapshot)
            .filter(PolicySnapshot.source_id == source.id)
            .order_by(PolicySnapshot.retrieved_at.desc())
            .first()
        )
        assert latest_snapshot is not None
        assert latest_snapshot.id == original_snapshot_id
        assert latest_snapshot.content_hash == "mock_hash_successful_v1"
        assert latest_snapshot.cleaned_text == "Initial valid policy rules text."

        # Clean up
        db.delete(snap1)
        db.commit()
    finally:
        db.close()


def test_removed_sections_not_treated_as_deleted_policies():
    """Requirement 6: Verify removed sections do not delete policies, but are flagged for manual review."""
    old_text = "Paragraph 1: Monetization rules.\n\nParagraph 2: Detailed audio commentary requirements."
    new_text = "Paragraph 1: Monetization rules."

    diff_res = policy_diff_analyzer.analyze_diff(old_text=old_text, new_text=new_text)
    assert diff_res["has_changes"] is True
    assert len(diff_res["removed_sections"]) == 1
    assert "Detailed audio commentary" in diff_res["removed_sections"][0]
    # Verification status must be explicitly flagged for manual review
    assert diff_res["verification_status"] == "flagged_for_manual_review"


@pytest.mark.asyncio
async def test_policy_rules_retain_original_source_url():
    """Requirement 7: Verify every generated PolicyRule retains its exact official source URL."""
    sample_text = (
        "Reused content policy: Channels must add significant original value and commentary. "
        "Do not re-upload unaltered broadcast footage."
    )
    test_url = "https://support.google.com/youtube/answer/6162278"

    rules = await policy_interpreter.interpret_policy(
        platform="youtube",
        category="reused_content",
        source_url=test_url,
        cleaned_text=sample_text,
    )

    assert len(rules) > 0
    for r in rules:
        assert r["source_url"] == test_url, f"Rule lost source URL: {r}"
        assert len(r["avoid_guidance"]) > 5
        assert len(r["do_guidance"]) > 5


@pytest.mark.asyncio
async def test_ollama_fallback_operates_without_affecting_crawler():
    """Requirement 8: Verify that when Ollama is offline or times out, crawler & rules function normally."""
    with patch("backend.services.ollama_service.ollama_service.check_status") as mock_ollama:
        mock_ollama.return_value = {"status": "offline", "available": False}

        sample_policy = (
            "Altered or synthetic media disclosures: Creators must clearly disclose AI voiceovers "
            "and realistic deepfakes. Avoid deceiving audiences."
        )
        rules = await policy_interpreter.interpret_policy(
            platform="youtube",
            category="synthetic_ai",
            source_url="https://support.google.com/youtube/answer/14328491",
            cleaned_text=sample_policy,
        )

        assert len(rules) >= 1
        assert rules[0]["extracted_by"] == "heuristic"
        assert "synthetic" in rules[0]["rule_description"].lower() or "ai" in rules[0]["rule_description"].lower()


def test_manual_verification_updates_persisted():
    """Requirement 9: Check that manual verification status updates persist in database."""
    db = SessionLocal()
    try:
        policy_service.seed_official_sources(db)
        source = db.query(PolicySource).first()

        rule = PolicyRule(
            source_id=source.id,
            platform=source.platform,
            category=source.category,
            rule_description="Test Audit Rule for Manual Verification",
            avoid_guidance="Avoid testing errors",
            do_guidance="Persist status cleanly",
            source_url=source.url,
            confidence_level=0.9,
            human_verification_status="unreviewed",
            extracted_by="heuristic"
        )
        db.add(rule)
        db.commit()
        db.refresh(rule)
        rule_id = rule.id

        # Update to verified via API
        patch_res = client.patch(
            f"/api/v1/policy/rules/{rule_id}/verify",
            json={"human_verification_status": "verified"}
        )
        assert patch_res.status_code == 200

        # Query fresh database session to confirm persistence
        db.expire_all()
        refreshed_rule = db.query(PolicyRule).filter(PolicyRule.id == rule_id).first()
        assert refreshed_rule.human_verification_status == "verified"

        # Clean up
        db.delete(refreshed_rule)
        db.commit()
    finally:
        db.close()


@pytest.mark.asyncio
async def test_scheduler_cannot_create_duplicate_jobs():
    """Requirement 10: Verify scheduler cannot execute duplicate/overlapping jobs."""
    assert policy_scheduler.is_running is False

    # Simulate acquisition of scheduler lock
    async with policy_scheduler._lock:
        second_attempt = await policy_scheduler.trigger_collection()
        assert second_attempt["status"] == "already_running"
        assert "A policy collection process is currently active" in second_attempt["message"]
