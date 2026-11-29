"""
Pydantic schemas for Agent status and execution payloads.
"""
from typing import Dict, Any, List, Optional
from pydantic import BaseModel, Field


class AgentMetadata(BaseModel):
    id: str
    name: str
    display_name: str
    description: str
    status: str  # "ready", "idle", "placeholder", "running", "error"
    is_placeholder: bool = True
    capabilities: List[str] = Field(default_factory=list)
    configuration: Dict[str, Any] = Field(default_factory=dict)


class AgentListResponse(BaseModel):
    total_agents: int
    active_count: int
    placeholder_count: int
    agents: List[AgentMetadata]


class AgentRunRequest(BaseModel):
    parameters: Dict[str, Any] = Field(default_factory=dict)


class AgentRunResponse(BaseModel):
    agent_id: str
    status: str
    message: str
    result: Dict[str, Any] = Field(default_factory=dict)
