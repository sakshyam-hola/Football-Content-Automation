"""
Dedicated SQLite Database Lifecycle and Model Tests.
"""
from backend.database import SessionLocal, check_db_connection
from backend.models.content import ResearchTopic, ContentItem, VideoJob, PlatformType, ContentStatus
from backend.models.system import AgentExecutionRecord, SystemLog


def test_sqlite_connection_status():
    status = check_db_connection()
    assert status["status"] == "connected"
    assert status["database"] == "SQLite"
    assert "footyflow.db" in status["url"]


def test_database_crud_operations():
    db = SessionLocal()
    try:
        # 1. Create a ResearchTopic
        topic = ResearchTopic(
            title="Manchester Derby Tactical Preview",
            competition="Premier League",
            category="Tactical Analysis",
            trend_score=9.1,
            summary="High press versus mid block counter.",
            sources=["https://example.com/match-stats"]
        )
        db.add(topic)
        db.commit()
        db.refresh(topic)
        assert topic.id is not None
        topic_id = topic.id

        # 2. Create a ContentItem referencing the topic
        item = ContentItem(
            title=topic.title,
            hook="The one midfield flaw that could ruin the derby...",
            script_body="Notice how the pivot player shifts left...",
            call_to_action="Who wins? Predict in the comments.",
            target_platform=PlatformType.YOUTUBE_SHORTS.value,
            duration_estimate_sec=42,
            status=ContentStatus.SCRIPTED.value
        )
        db.add(item)
        db.commit()
        db.refresh(item)
        assert item.id is not None

        # 3. Create an execution record
        exec_record = AgentExecutionRecord(
            agent_name="Football Research Agent",
            status="placeholder",
            execution_time_sec=0.05,
            input_payload={"query": "Manchester Derby"},
            output_payload={"status": "queued"}
        )
        db.add(exec_record)
        db.commit()
        db.refresh(exec_record)
        assert exec_record.id is not None

        # 4. Read back and verify
        fetched_topic = db.query(ResearchTopic).filter(ResearchTopic.id == topic_id).first()
        assert fetched_topic is not None
        assert fetched_topic.title == "Manchester Derby Tactical Preview"

        # 5. Clean up test row
        db.delete(item)
        db.delete(fetched_topic)
        db.delete(exec_record)
        db.commit()
    finally:
        db.close()
