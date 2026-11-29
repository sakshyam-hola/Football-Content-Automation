"""
Agent Management & Execution Router.
"""
from typing import Optional
from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session
from backend.database import get_db
from backend.models.system import AgentExecutionRecord
from backend.agents import AGENT_REGISTRY, get_all_agents, get_agent_by_id
from backend.schemas.agent import (
    AgentMetadata,
    AgentListResponse,
    AgentRunRequest,
    AgentRunResponse,
)

router = APIRouter(prefix="/api/v1/agents", tags=["Agents"])


@router.get("", response_model=AgentListResponse)
async def list_agents():
    """Lists all FootyFlow AI agents with operational status and capabilities."""
    agents = get_all_agents()
    metadata_list = [AgentMetadata(**agent.get_metadata()) for agent in agents]
    
    placeholders = sum(1 for a in metadata_list if a.is_placeholder)
    active = len(metadata_list) - placeholders

    return AgentListResponse(
        total_agents=len(metadata_list),
        active_count=active,
        placeholder_count=placeholders,
        agents=metadata_list
    )


@router.get("/{agent_id}", response_model=AgentMetadata)
async def get_agent_details(agent_id: str):
    """Retrieves metadata and config for a specific agent."""
    agent = get_agent_by_id(agent_id)
    if not agent:
        raise HTTPException(status_code=404, detail=f"Agent '{agent_id}' not found.")
    return AgentMetadata(**agent.get_metadata())


@router.post("/{agent_id}/run", response_model=AgentRunResponse)
async def trigger_agent_run(
    agent_id: str,
    payload: AgentRunRequest,
    db: Session = Depends(get_db)
):
    """
    Executes an agent (or its placeholder) and logs the execution in SQLite.
    """
    agent = get_agent_by_id(agent_id)
    if not agent:
        raise HTTPException(status_code=404, detail=f"Agent '{agent_id}' not found.")

    # Execute agent (returns structured placeholder result)
    result = agent.execute(payload.parameters)

    # Persist execution log to database
    record = AgentExecutionRecord(
        agent_name=agent.display_name,
        status=result.status.value,
        execution_time_sec=result.execution_time_sec,
        input_payload=payload.parameters,
        output_payload=result.data,
        error_details=None
    )
    db.add(record)
    db.commit()

    return AgentRunResponse(
        agent_id=agent.agent_id,
        status=result.status.value,
        message=result.message,
        result=result.data
    )
