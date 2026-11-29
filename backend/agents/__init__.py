"""
Central Agent Registry.
Manages all 9 specialized FootyFlow AI agents.
"""
from typing import Dict, List, Optional
from backend.agents.base_agent import BaseAgent
from backend.agents.research_agent import FootballResearchAgent
from backend.agents.script_agent import ScriptGenerationAgent
from backend.agents.voice_agent import VoiceGenerationAgent
from backend.agents.visual_agent import VisualGenerationAgent
from backend.agents.video_agent import VideoProductionAgent
from backend.agents.monetization_agent import MonetizationGuardianAgent
from backend.agents.policy_agent import PolicyIntelligenceAgent
from backend.agents.publishing_agent import PublishingAgent
from backend.agents.analytics_agent import AnalyticsAgent

# Instantiate agent instances
football_research_agent = FootballResearchAgent()
script_generation_agent = ScriptGenerationAgent()
voice_generation_agent = VoiceGenerationAgent()
visual_generation_agent = VisualGenerationAgent()
video_production_agent = VideoProductionAgent()
monetization_guardian_agent = MonetizationGuardianAgent()
policy_intelligence_agent = PolicyIntelligenceAgent()
publishing_agent = PublishingAgent()
analytics_agent = AnalyticsAgent()

# Ordered registry
AGENT_REGISTRY: Dict[str, BaseAgent] = {
    football_research_agent.agent_id: football_research_agent,
    script_generation_agent.agent_id: script_generation_agent,
    voice_generation_agent.agent_id: voice_generation_agent,
    visual_generation_agent.agent_id: visual_generation_agent,
    video_production_agent.agent_id: video_production_agent,
    monetization_guardian_agent.agent_id: monetization_guardian_agent,
    policy_intelligence_agent.agent_id: policy_intelligence_agent,
    publishing_agent.agent_id: publishing_agent,
    analytics_agent.agent_id: analytics_agent,
}


def get_all_agents() -> List[BaseAgent]:
    """Returns list of all registered agents."""
    return list(AGENT_REGISTRY.values())


def get_agent_by_id(agent_id: str) -> Optional[BaseAgent]:
    """Finds agent by identifier."""
    return AGENT_REGISTRY.get(agent_id)
