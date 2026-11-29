"""
FootyFlow AI - Policy Intelligence Agent (Phase 2 - Operational)
Monitors YouTube Shorts, TikTok, and Instagram Reels official policy documentation.
Crawls official sources, tracks textual diffs, and synthesizes structured creator rules.
"""
from typing import Dict, Any
from backend.agents.base_agent import BaseAgent, AgentStatus, AgentExecutionResult
from backend.database import SessionLocal
from backend.services.policy_service import policy_service
from backend.services.policy_scheduler import policy_scheduler


class PolicyIntelligenceAgent(BaseAgent):
    def __init__(self):
        super().__init__(
            agent_id="policy_intelligence",
            name="policy_intelligence_agent",
            display_name="Policy Intelligence Agent",
            description="Actively monitors official YouTube, Meta, and TikTok content policies, detects rule changes, and extracts actionable creator guidance.",
            capabilities=[
                "Official source registry monitoring (YouTube, Instagram, TikTok)",
                "Automated policy change & diff detection with importance grading",
                "Creator Dos & Don'ts rule synthesis (Ollama AI + Heuristic fallback)",
                "Platform compliance verification & human review audit trail",
                "Non-overlapping collection scheduler with concurrency protection"
            ],
            is_placeholder=False  # Operational in Phase 2
        )
        self.status = AgentStatus.READY

    def get_default_config(self) -> Dict[str, Any]:
        return {
            "monitored_platforms": ["youtube", "instagram", "tiktok"],
            "flag_clickbait_threshold": 0.8,
            "check_interval_hours": 24,
            "strict_reused_content_check": True,
            "ai_interpretation_enabled": True
        }

    def execute(self, payload: Dict[str, Any]) -> AgentExecutionResult:
        """
        Executes policy inspection or status check.
        Can run collection or query current policy telemetry.
        """
        db = SessionLocal()
        try:
            status_overview = policy_service.get_status_overview(db)

            # Check if execution requested active collection trigger
            action = payload.get("action", "query")
            if action == "collect":
                platform = payload.get("platform")
                import asyncio
                # Run collection synchronously for agent execution pipeline
                loop = asyncio.get_event_loop()
                if loop.is_running():
                    # If in an event loop, create task or run
                    collect_result = policy_scheduler.trigger_collection(platform=platform)
                else:
                    collect_result = asyncio.run(policy_scheduler.trigger_collection(platform=platform))
                
                return AgentExecutionResult(
                    agent_id=self.agent_id,
                    status=AgentStatus.READY,
                    message="Policy Intelligence Agent initiated collection crawl across official sources.",
                    data={
                        "action": "collect",
                        "telemetry": status_overview,
                        "collection_result": collect_result if isinstance(collect_result, dict) else "scheduled"
                    }
                )

            # Default: Return live policy intelligence telemetry
            warning_msg = status_overview.get("warning")
            msg = "Policy Intelligence Agent active. All official platform registries monitored."
            if warning_msg:
                msg += f" Note: {warning_msg}"

            return AgentExecutionResult(
                agent_id=self.agent_id,
                status=AgentStatus.READY,
                message=msg,
                data={
                    "total_monitored_sources": status_overview["total_sources"],
                    "total_active_rules": status_overview["total_rules"],
                    "unreviewed_changes": status_overview["unreviewed_changes"],
                    "last_collection": str(status_overview["last_successful_collection"]) if status_overview["last_successful_collection"] else "Pending initial crawl",
                    "platform_breakdown": status_overview["platform_breakdown"],
                    "is_outdated": status_overview["is_outdated"]
                }
            )
        finally:
            db.close()
