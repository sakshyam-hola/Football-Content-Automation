"""Base model and common mixins."""

from datetime import datetime, timezone

from sqlalchemy import Column, DateTime, Integer
from sqlalchemy.types import TypeDecorator

from backend.database import Base


class UTCDateTime(TypeDecorator):
    """
    Store UTC timestamps without timezone text and always return aware UTC values.

    SQLite does not preserve timezone metadata on DATETIME columns. Values are
    converted to naive UTC at bind time and restored to timezone-aware UTC when
    read, preventing mixed naive/aware comparisons.
    """

    impl = DateTime
    cache_ok = True

    def process_bind_param(self, value, dialect):
        if value is None:
            return None
        if not isinstance(value, datetime):
            raise TypeError("UTCDateTime values must be datetime instances")
        if value.tzinfo is None:
            value = value.replace(tzinfo=timezone.utc)
        return value.astimezone(timezone.utc).replace(tzinfo=None)

    def process_result_value(self, value, dialect):
        if value is None:
            return None
        if value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc)
        return value.astimezone(timezone.utc)


class TimestampMixin:
    """Provides UTC created_at and updated_at datetime tracking."""

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    created_at = Column(
        UTCDateTime,
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    updated_at = Column(
        UTCDateTime,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
