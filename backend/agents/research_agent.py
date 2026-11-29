"""
Football Research Agent (Placeholder)
Responsible for sourcing viral football news, match stats, and tactical angles.
"""
from typing import Dict, Any
from backend.agents.base_agent import BaseAgent, AgentStatus, AgentExecutionResult


class FootballResearchAgent(BaseAgent):
    def __init__(self):
        super().__init__(
            agent_id="football_research",
            name="football_research_agent",
            display_name="Football Research Agent",
            description="Scouts trending football narratives, match statistics, transfer buzz, and tactical breakdowns.",
            capabilities=[
                "Matchday trend discovery",
                "Tactical story identification",
                "Viral transfer rumor monitoring",
                "Historical trivia and rivalry data"
            ],
            is_placeholder=True
        )

    def get_default_config(self) -> Dict[str, Any]:
        return {
            "monitored_leagues": ["Premier League", "Champions League", "La Liga", "Serie A"],
            "trend_threshold": 7.0,
            "enable_web_scraping": False,
            "max_topics_per_run": 5
        }

    def execute(self, payload: Dict[str, Any]) -> AgentExecutionResult:
        return AgentExecutionResult(
            agent_id=self.agent_id,
            status=AgentStatus.PLACEHOLDER,
            message="Football Research Agent placeholder executed. Real-time web and RSS data scraping will be connected in Phase 2.",
            data={
                "placeholder_notice": "No live research queries executed yet.",
                "sample_topics": [
                    {
                        "title": "Why Real Madrid's Diamond Midfield Dismantled the Press",
                        "competition": "Champions League",
                        "trend_score": 9.2,
                        "category": "Tactics"
                    },
                    {
                        "title": "The $100M Wonderkid Dominating the Bundesliga",
                        "competition": "Bundesliga",
                        "trend_score": 8.7,
                        "category": "Scouting"
                    }
                ]
            }
        )
