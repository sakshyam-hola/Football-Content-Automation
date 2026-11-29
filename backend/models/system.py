"""
System, Log, and Agent Execution Tracking Models.
"""
from sqlalchemy import Column, String, Text, Integer, Float, JSON
from backend.database import Base
from backend.models.base import TimestampMixin


class AgentExecutionRecord(Base, TimestampMixin):
    __tablename__ = "agent_executions"

    agent_name = Column(String(100), nullable=False, index=True)
    status = Column(String(50), default="idle")                    # idle, running, success, failed, placeholder
    execution_time_sec = Column(Float, default=0.0)
    input_payload = Column(JSON, default=dict)
    output_payload = Column(JSON, default=dict)
    error_details = Column(Text, nullable=True)


class SystemLog(Base, TimestampMixin):
    __tablename__ = "system_logs"

    level = Column(String(20), default="INFO")                     # DEBUG, INFO, WARNING, ERROR
    source = Column(String(100), default="System")
    message = Column(Text, nullable=False)
    context_data = Column(JSON, default=dict)
