"""
FootyFlow AI - AI Scriptwriter Agent (Phase 4 - Operational)
Transforms approved football research topics into engaging, factually verified,
original vertical scripts for YouTube Shorts, Instagram Reels, and TikTok.
"""
from typing import Dict, Any
from backend.agents.base_agent import BaseAgent, AgentStatus, AgentExecutionResult
from backend.database import SessionLocal
from backend.models.script import Script
from backend.models.research import ResearchTopic
from backend.services.script_generator import script_generator


class ScriptGenerationAgent(BaseAgent):
    def __init__(self):
        super().__init__(
            agent_id="script_generation",
            name="script_generation_agent",
            display_name="Script Generation Agent",
            description="Autonomous scriptwriter that transforms approved football research topics into 30s, 45s, and 60s vertical scripts with 3-second hooks, verified claims, rumour qualifications, and paired visual directions.",
            capabilities=[
                "3-Second attention-grabbing vertical video hooks",
                "30s, 45s, and 60s duration & word count pacing optimization",
                "Verified claims & source evidence integration from Research Agent",
                "Strict rumour & transfer speculation qualification enforcement",
                "Segment-by-segment visual directions without copyright broadcast video",
                "Platform Policy Intelligence & monetization compliance pre-screening",
                "Ollama local LLM with deterministic template fallback"
            ],
            is_placeholder=False  # Operational in Phase 4
        )
        self.status = AgentStatus.READY

    def get_default_config(self) -> Dict[str, Any]:
        return {
            "default_tone": "Conversational & Engaging",
            "default_duration_sec": 45,
            "speaking_rate_wpm": 145,
            "allowed_durations": [30, 45, 60],
            "enforce_policy_checks": True,
            "ai_provider": "ollama_with_fallback"
        }

    def execute(self, payload: Dict[str, Any]) -> AgentExecutionResult:
        """
        Executes script generation or returns script telemetry.
        """
        db = SessionLocal()
        try:
            action = payload.get("action", "query")

            if action == "generate":
                topic_id = payload.get("topic_id")
                if not topic_id:
                    return AgentExecutionResult(
                        agent_id=self.agent_id,
                        status=AgentStatus.ERROR,
                        message="Missing required parameter 'topic_id' for script generation.",
                        data={"error": "topic_id is required"}
                    )

                duration_sec = payload.get("duration_target_sec", 45)
                tone = payload.get("tone", "Conversational & Engaging")
                force_heuristic = payload.get("force_heuristic", False)

                import asyncio
                loop = asyncio.get_event_loop()
                if loop.is_running():
                    script = asyncio.run_coroutine_threadsafe(
                        script_generator.generate_script(
                            db=db,
                            topic_id=topic_id,
                            duration_target_sec=duration_sec,
                            tone=tone,
                            force_heuristic=force_heuristic
                        ),
                        loop
                    ).result()
                else:
                    script = asyncio.run(
                        script_generator.generate_script(
                            db=db,
                            topic_id=topic_id,
                            duration_target_sec=duration_sec,
                            tone=tone,
                            force_heuristic=force_heuristic
                        )
                    )

                return AgentExecutionResult(
                    agent_id=self.agent_id,
                    status=AgentStatus.READY,
                    message=f"Scriptwriter Agent generated {duration_sec}s script for topic {topic_id} ({script.word_count} words).",
                    data={
                        "script_id": script.id,
                        "title": script.title,
                        "hook": script.hook,
                        "duration_target_sec": script.duration_target_sec,
                        "word_count": script.word_count,
                        "estimated_duration_sec": script.estimated_duration_sec,
                        "approval_status": script.approval_status
                    }
                )

            # Default: Query telemetry
            total_scripts = db.query(Script).count()
            approved_scripts = db.query(Script).filter(Script.approval_status == "approved").count()
            draft_scripts = db.query(Script).filter(Script.approval_status == "draft").count()
            approved_topics = db.query(ResearchTopic).filter(ResearchTopic.approval_status == "approved").count()
            latest_script = db.query(Script).order_by(Script.created_at.desc()).first()

            return AgentExecutionResult(
                agent_id=self.agent_id,
                status=AgentStatus.READY,
                message=f"Scriptwriter Agent operational. {total_scripts} scripts tracked ({approved_scripts} approved, {draft_scripts} drafts).",
                data={
                    "total_scripts_generated": total_scripts,
                    "approved_scripts": approved_scripts,
                    "draft_scripts": draft_scripts,
                    "approved_research_topics_available": approved_topics,
                    "latest_script_title": latest_script.title if latest_script else "None"
                }
            )
        finally:
            db.close()
