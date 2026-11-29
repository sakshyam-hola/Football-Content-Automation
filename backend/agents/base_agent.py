"""
Base Agent Abstract Class and Common Enums.
All FootyFlow AI specialized agents inherit from BaseAgent.
"""
from abc import ABC, abstractmethod
from enum import Enum
from typing import Dict, Any, List
from datetime import datetime, timezone
from pydantic import BaseModel, Field


class AgentStatus(str, Enum):
    IDLE = "idle"
    READY = "ready"
    RUNNING = "running"
    PLACEHOLDER = "placeholder"
    ERROR = "error"


class AgentExecutionResult(BaseModel):
    agent_id: str
    status: AgentStatus
    message: str
    execution_time_sec: float = 0.0
    data: Dict[str, Any] = Field(default_factory=dict)
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class BaseAgent(ABC):
    """
    Abstract Base Class for FootyFlow AI agents.
    Provides standard interface for execution, status, and metadata.
    """

    def __init__(
        self,
        agent_id: str,
        name: str,
        display_name: str,
        description: str,
        capabilities: List[str] | None = None,
        is_placeholder: bool = True
    ):
        self.agent_id = agent_id
        self.name = name
        self.display_name = display_name
        self.description = description
        self.capabilities = capabilities or []
        self.is_placeholder = is_placeholder
        self.status = AgentStatus.PLACEHOLDER if is_placeholder else AgentStatus.IDLE

    def get_metadata(self) -> Dict[str, Any]:
        """Returns standard serialization metadata for API and Dashboard."""
        return {
            "id": self.agent_id,
            "name": self.name,
            "display_name": self.display_name,
            "description": self.description,
            "status": self.status.value,
            "is_placeholder": self.is_placeholder,
            "capabilities": self.capabilities,
            "configuration": self.get_default_config()
        }

    def get_default_config(self) -> Dict[str, Any]:
        """Returns agent-specific configurable parameters."""
        return {}

    @abstractmethod
    def execute(self, payload: Dict[str, Any]) -> AgentExecutionResult:
        """
        Executes the agent task or returns a structured placeholder response
        stating expected parameters and future functionality.
        """
        pass
