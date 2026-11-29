"""
Base model and common mixins.
"""
from datetime import datetime, timezone
from sqlalchemy import Column, Integer, DateTime
from backend.database import Base


class TimestampMixin:
    """Provides created_at and updated_at datetime tracking."""
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    created_at = Column(
        DateTime,
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )
    updated_at = Column(
        DateTime,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False
    )
