"""
FootyFlow AI - Football Research Agent (Phase 3 - Operational)
Discovers viral football storylines, extracts entities, fact-checks claims against independent sources,
separates confirmed news from transfer speculation, generates vertical video angles, and screens against Policy rules.
"""
from typing import Dict, Any
from backend.agents.base_agent import BaseAgent, AgentStatus, AgentExecutionResult
from backend.database import SessionLocal
from backend.models.research import ResearchTopic, ResearchSource, ResearchCategoryConfig
from backend.services.research_service import research_service


class FootballResearchAgent(BaseAgent):
    def __init__(self):
        super().__init__(
            agent_id="football_research",
            name="football_research_agent",
            display_name="Football Research Agent",
            description="Autonomous football research system that collects official and reputable sports journalism, verifies claims, generates 9:16 vertical video angles, and checks Policy rules.",
            capabilities=[
                "12-Category football narrative classification & discovery",
                "RSS & public sports journalism automated collection",
                "Football named entity recognition (players, clubs, managers, leagues)",
                "Fact verification & transfer rumour / speculation isolation",
                "Multi-source corroboration and claim evidence tracking",
                "AI vertical video angle generation (Ollama + heuristic fallback)",
                "Transparent 6-factor interest scoring (0.0 - 10.0)",
                "Policy Intelligence monetization & copyright compliance pre-screening"
            ],
            is_placeholder=False  # Operational in Phase 3
        )
        self.status = AgentStatus.READY

    def get_default_config(self) -> Dict[str, Any]:
        return {
            "monitored_categories": [
                "breaking_news", "transfers_rumours", "player_journeys",
                "football_history", "tactical_analysis", "player_comparisons",
                "stats_records", "rivalries_controversies", "champions_league",
                "el_clasico_giants", "messi_ronaldo", "underrated_stories"
            ],
            "max_discovery_batch": 10,
            "min_interest_score": 6.5,
            "require_multi_source_verification": False,
            "ai_angle_generation": True
        }

    def execute(self, payload: Dict[str, Any]) -> AgentExecutionResult:
        """
        Executes topic discovery or returns live research telemetry.
        """
        db = SessionLocal()
        try:
            research_service.seed_defaults(db)
            action = payload.get("action", "query")

            if action == "discover":
                category_ids = payload.get("category_ids")
                max_topics = payload.get("max_topics", 10)
                force_refresh = payload.get("force_refresh", False)

                import asyncio
                loop = asyncio.get_event_loop()
                if loop.is_running():
                    discover_res = asyncio.run_coroutine_threadsafe(
                        research_service.discover_topics(
                            db=db,
                            category_ids=category_ids,
                            max_topics=max_topics,
                            force_refresh=force_refresh
                        ),
                        loop
                    ).result()
                else:
                    discover_res = asyncio.run(
                        research_service.discover_topics(
                            db=db,
                            category_ids=category_ids,
                            max_topics=max_topics,
                            force_refresh=force_refresh
                        )
                    )

                return AgentExecutionResult(
                    agent_id=self.agent_id,
                    status=AgentStatus.READY,
                    message=f"Football Research Agent discovered {discover_res['topics_discovered']} topics ({discover_res['duplicates_skipped']} duplicates skipped).",
                    data={
                        "action": "discover",
                        "articles_collected": discover_res["articles_collected"],
                        "topics_discovered": discover_res["topics_discovered"],
                        "duplicates_skipped": discover_res["duplicates_skipped"],
                        "sample_topics": [t.title for t in discover_res["topics"][:3]]
                    }
                )

            # Default: Query telemetry
            total_topics = db.query(ResearchTopic).count()
            approved_topics = db.query(ResearchTopic).filter(ResearchTopic.approval_status == "approved").count()
            active_sources = db.query(ResearchSource).filter(ResearchSource.is_active == 1).count()
            enabled_cats = db.query(ResearchCategoryConfig).filter(ResearchCategoryConfig.is_enabled == 1).count()

            latest_topic = db.query(ResearchTopic).order_by(ResearchTopic.created_at.desc()).first()

            return AgentExecutionResult(
                agent_id=self.agent_id,
                status=AgentStatus.READY,
                message=f"Football Research Agent active. {total_topics} topics tracked across {enabled_cats} categories.",
                data={
                    "total_topics_tracked": total_topics,
                    "approved_topics_ready_for_scripting": approved_topics,
                    "active_sources_monitored": active_sources,
                    "enabled_categories_count": enabled_cats,
                    "latest_topic": latest_topic.title if latest_topic else "None"
                }
            )
        finally:
            db.close()
