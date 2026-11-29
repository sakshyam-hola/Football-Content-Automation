"""
Script Generation Agent (Placeholder)
Crafts high-retention 30-60 second scripts optimized for vertical platforms.
"""
from typing import Dict, Any
from backend.agents.base_agent import BaseAgent, AgentStatus, AgentExecutionResult


class ScriptGenerationAgent(BaseAgent):
    def __init__(self):
        super().__init__(
            agent_id="script_generation",
            name="script_generation_agent",
            display_name="Script Generation Agent",
            description="Crafts high-retention 30-60 second vertical scripts with 3-second hooks, pacing, and engaging CTAs.",
            capabilities=[
                "Viral 3-second hook crafting",
                "Story arc pacing (30-60s duration limit)",
                "Pacing for Shorts, Reels, and TikTok",
                "Tone adaptation: Hype, Analytical, or Storytelling"
            ],
            is_placeholder=True
        )

    def get_default_config(self) -> Dict[str, Any]:
        return {
            "default_tone": "Analytical & High-Energy",
            "target_duration_sec": 45,
            "hook_styles": ["Controversial Statement", "Did You Know?", "Statistical Shock"],
            "llm_prompt_template": "default_football_short"
        }

    def execute(self, payload: Dict[str, Any]) -> AgentExecutionResult:
        topic = payload.get("topic", "Top Tactical Moments")
        return AgentExecutionResult(
            agent_id=self.agent_id,
            status=AgentStatus.PLACEHOLDER,
            message="Script Generation Agent placeholder executed. LLM script prompting pipeline will be connected in Phase 2.",
            data={
                "target_topic": topic,
                "placeholder_notice": "Script generation pipeline not active. Prompt engineering templates prepared.",
                "sample_script": {
                    "hook": "Nobody is talking about the secret tweak that just saved Arsenal's season...",
                    "body": "Look at this pass map from yesterday. While everyone watched Saka, Saliba pushed 15 yards higher, cutting off the counter before it even started.",
                    "call_to_action": "Is this tactical genius or pure luck? Comment below and follow for more daily tactics."
                }
            }
        )
