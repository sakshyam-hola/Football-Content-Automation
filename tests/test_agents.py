"""
Tests for Agent Registry, Placeholder Execution, and Content APIs.
"""
import pytest
from fastapi.testclient import TestClient
from backend.main import app
from backend.agents import AGENT_REGISTRY

client = TestClient(app)


def test_agent_registry_contains_all_modules():
    expected_agents = [
        "football_research",
        "script_generation",
        "voice_generation",
        "visual_generation",
        "video_production",
        "monetization_guardian",
        "policy_intelligence",
        "publishing",
        "analytics"
    ]
    for agent_id in expected_agents:
        assert agent_id in AGENT_REGISTRY, f"Missing agent: {agent_id}"


def test_list_agents_api():
    response = client.get("/api/v1/agents")
    assert response.status_code == 200
    data = response.json()
    assert data["total_agents"] == 9
    # In Phase 7: Policy, Research, Script, Voice, Video, and Monetization agents are operational (6 active, 3 placeholders)
    assert data["active_count"] == 6
    assert data["placeholder_count"] == 3
    assert len(data["agents"]) == 9


def test_placeholder_agent_execution():
    payload = {"parameters": {"topic": "Champions League Tactics"}}
    response = client.post("/api/v1/agents/visual_generation/run", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["agent_id"] == "visual_generation"
    assert data["status"] == "placeholder"
    assert "placeholder" in data["message"].lower()


def test_content_topic_creation_and_listing():
    topic_payload = {
        "title": "Arsenal Low Block Analysis",
        "competition": "Premier League",
        "category": "Tactics",
        "trend_score": 8.9,
        "summary": "Detailed look into defensive transitions."
    }
    post_res = client.post("/api/v1/content/topics", json=topic_payload)
    assert post_res.status_code == 200
    created = post_res.json()
    assert created["title"] == "Arsenal Low Block Analysis"
    assert "id" in created

    # Verify listing
    get_res = client.get("/api/v1/content/topics")
    assert get_res.status_code == 200
    topics = get_res.json()
    assert any(t["title"] == "Arsenal Low Block Analysis" for t in topics)
