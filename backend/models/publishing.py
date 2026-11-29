"""
FootyFlow AI - Publishing Agent Database Models (Phase 8 - Stage 3A)
Models for connected social accounts, durable publishing jobs, platform attempts,
gatekeeper decisions, and credential-safe audit events.
"""

from datetime import datetime, timezone
from enum import Enum

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Column,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
    event,
    text,
)
from sqlalchemy.orm import relationship

from backend.database import Base
from backend.models.base import TimestampMixin, UTCDateTime
from backend.models.video import VideoProject


class PublishingPlatform(str, Enum):
    YOUTUBE_SHORTS = "youtube_shorts"
    INSTAGRAM_REELS = "instagram_reels"
    TIKTOK = "tiktok"


class AccountStatus(str, Enum):
    CONNECTED = "connected"
    EXPIRED = "expired"
    REAUTH_REQUIRED = "reauth_required"
    DISCONNECTED = "disconnected"


class JobExecutionStatus(str, Enum):
    DRAFT = "draft"
    QUEUED = "queued"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class PublicationStatus(str, Enum):
    PENDING = "pending"
    UPLOADING = "uploading"
    PROCESSING = "processing"
    PUBLISHED = "published"
    FAILED = "failed"


def utc_now() -> datetime:
    """Return an aware UTC timestamp for queue and audit fields."""
    return datetime.now(timezone.utc)


class SocialAccount(Base, TimestampMixin):
    """Connected platform account credentials stored as AES-GCM ciphertext."""
    __tablename__ = "social_accounts"

    id = Column(Integer, primary_key=True, index=True)
    platform = Column(String(50), nullable=False, index=True)
    platform_account_id = Column(String(100), nullable=False, index=True)
    account_name = Column(String(255), nullable=False)
    encrypted_access_token = Column(Text, nullable=False)
    encrypted_refresh_token = Column(Text, nullable=True)
    token_expiry = Column(UTCDateTime, nullable=True)
    scopes = Column(JSON, default=list, nullable=False)
    account_status = Column(String(50), default=AccountStatus.CONNECTED.value, nullable=False, index=True)
    is_mock = Column(Boolean, default=True, nullable=False)

    publications = relationship("PlatformPublication", back_populates="social_account")
    audit_events = relationship("PublishingAuditEvent", back_populates="social_account")

    __table_args__ = (
        UniqueConstraint("platform", "platform_account_id", name="uq_social_account_platform_id"),
    )

    def __repr__(self) -> str:
        return (
            f"<SocialAccount id={self.id} platform={self.platform!r} "
            f"platform_account_id={self.platform_account_id!r} "
            f"account_name={self.account_name!r} status={self.account_status!r}>"
        )


class PublishingJob(Base, TimestampMixin):
    """Authorized multi-platform publishing intent and durable queue state."""
    __tablename__ = "publishing_jobs"

    id = Column(Integer, primary_key=True, index=True)
    video_project_id = Column(Integer, ForeignKey(VideoProject.id), nullable=False, index=True)
    requested_by = Column(String(255), nullable=False)

    execution_status = Column(String(50), default=JobExecutionStatus.QUEUED.value, nullable=False, index=True)
    scheduled_at = Column(UTCDateTime, nullable=True)
    started_at = Column(UTCDateTime, nullable=True)
    completed_at = Column(UTCDateTime, nullable=True)
    error_message = Column(Text, nullable=True)
    safe_error_summary = Column(Text, nullable=True)

    attempt_count = Column(
        Integer,
        default=0,
        server_default=text("0"),
        nullable=False,
    )
    max_attempts = Column(
        Integer,
        default=3,
        server_default=text("3"),
        nullable=False,
    )
    next_attempt_at = Column(UTCDateTime, nullable=True)
    last_attempt_at = Column(UTCDateTime, nullable=True)
    worker_id = Column(String(255), nullable=True, index=True)
    lease_expires_at = Column(UTCDateTime, nullable=True)

    idempotency_key = Column(String(128), nullable=False)

    video_project = relationship("VideoProject", back_populates="publishing_jobs")
    publications = relationship(
        "PlatformPublication",
        back_populates="publishing_job",
        cascade="all, delete-orphan",
        order_by="PlatformPublication.id.asc()",
    )
    gatekeeper_snapshots = relationship(
        "PublishingGatekeeperSnapshot",
        back_populates="publishing_job",
        passive_deletes=True,
    )
    audit_events = relationship(
        "PublishingAuditEvent",
        back_populates="publishing_job",
        passive_deletes=True,
        order_by="PublishingAuditEvent.created_at.asc(), PublishingAuditEvent.id.asc()",
    )

    __table_args__ = (
        UniqueConstraint("idempotency_key", name="uq_publishing_jobs_idempotency_key"),
        CheckConstraint("attempt_count >= 0", name="ck_publishing_jobs_attempt_count_nonnegative"),
        CheckConstraint("max_attempts >= 1", name="ck_publishing_jobs_max_attempts_positive"),
        CheckConstraint("attempt_count <= max_attempts", name="ck_publishing_jobs_attempt_within_limit"),
        CheckConstraint(
            "execution_status IN ('draft', 'queued', 'running', 'completed', 'failed', 'cancelled')",
            name="ck_publishing_jobs_execution_status",
        ),
        CheckConstraint(
            "(worker_id IS NULL AND lease_expires_at IS NULL) "
            "OR (worker_id IS NOT NULL AND lease_expires_at IS NOT NULL)",
            name="ck_publishing_jobs_lease_consistency",
        ),
        Index(
            "ix_publishing_jobs_scheduled_queue",
            "execution_status",
            "scheduled_at",
            "next_attempt_at",
            "lease_expires_at",
        ),
        Index("ix_publishing_jobs_idempotency_key", "idempotency_key", unique=True),
    )

    def __repr__(self) -> str:
        return (
            f"<PublishingJob id={self.id} video_project_id={self.video_project_id} "
            f"status={self.execution_status!r} requested_by={self.requested_by!r}>"
        )


class PlatformPublication(Base, TimestampMixin):
    """Independent platform attempt state for each publication in a job."""
    __tablename__ = "platform_publications"

    id = Column(Integer, primary_key=True, index=True)
    publishing_job_id = Column(Integer, ForeignKey(PublishingJob.id), nullable=False, index=True)
    social_account_id = Column(
        Integer,
        ForeignKey("social_accounts.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    platform = Column(String(50), nullable=False, index=True)
    platform_post_id = Column(String(255), nullable=True)
    published_url = Column(String(1000), nullable=True)

    publication_status = Column(String(50), default=PublicationStatus.PENDING.value, nullable=False, index=True)
    platform_error_code = Column(String(100), nullable=True)
    platform_error_message = Column(Text, nullable=True)

    attempt_count = Column(
        Integer,
        default=0,
        server_default=text("0"),
        nullable=False,
    )
    max_attempts = Column(
        Integer,
        default=3,
        server_default=text("3"),
        nullable=False,
    )
    next_attempt_at = Column(UTCDateTime, nullable=True)
    last_attempt_at = Column(UTCDateTime, nullable=True)
    safe_error_summary = Column(Text, nullable=True)

    publishing_job = relationship("PublishingJob", back_populates="publications")
    social_account = relationship("SocialAccount", back_populates="publications")
    audit_events = relationship(
        "PublishingAuditEvent",
        back_populates="platform_publication",
        passive_deletes=True,
    )

    __table_args__ = (
        CheckConstraint("attempt_count >= 0", name="ck_platform_publications_attempt_count_nonnegative"),
        CheckConstraint("max_attempts >= 1", name="ck_platform_publications_max_attempts_positive"),
        CheckConstraint("attempt_count <= max_attempts", name="ck_platform_publications_attempt_within_limit"),
        CheckConstraint(
            "publication_status IN ('pending', 'uploading', 'processing', 'published', 'failed')",
            name="ck_platform_publications_status",
        ),
        Index(
            "ix_platform_publications_retry",
            "publication_status",
            "next_attempt_at",
        ),
    )

    def __repr__(self) -> str:
        return (
            f"<PlatformPublication id={self.id} job_id={self.publishing_job_id} "
            f"platform={self.platform!r} status={self.publication_status!r} "
            f"post_id={self.platform_post_id!r}>"
        )


class PublishingGatekeeperSnapshot(Base):
    """Immutable evidence for an authorization decision made before dispatch."""
    __tablename__ = "publishing_gatekeeper_snapshots"

    id = Column(Integer, primary_key=True, index=True)
    publishing_job_id = Column(
        Integer,
        ForeignKey(PublishingJob.id, ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    video_project_id = Column(
        Integer,
        ForeignKey(VideoProject.id, ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    social_account_id = Column(
        Integer,
        ForeignKey("social_accounts.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    platform = Column(String(50), nullable=False, index=True)
    allowed = Column(Boolean, nullable=False)
    overall_status = Column(String(20), nullable=False)
    result = Column(JSON, nullable=False, default=dict)
    metadata_hash = Column(String(64), nullable=True, index=True)
    evaluated_at = Column(
        UTCDateTime,
        default=utc_now,
        server_default=text("CURRENT_TIMESTAMP"),
        nullable=False,
        index=True,
    )
    expires_at = Column(UTCDateTime, nullable=True, index=True)

    publishing_job = relationship("PublishingJob", back_populates="gatekeeper_snapshots")
    video_project = relationship("VideoProject", back_populates="publishing_gatekeeper_snapshots")

    __table_args__ = (
        CheckConstraint("overall_status IN ('passed', 'failed', 'warning')", name="ck_gatekeeper_snapshot_status"),
    )


class PublishingAuditEvent(Base):
    """
    Credential-safe publication audit event.

    This table has no token, ciphertext, API credential, or raw request payload fields.
    """
    __tablename__ = "publishing_audit_events"

    id = Column(Integer, primary_key=True, index=True)
    created_at = Column(
        UTCDateTime,
        default=utc_now,
        server_default=text("CURRENT_TIMESTAMP"),
        nullable=False,
        index=True,
    )
    publishing_job_id = Column(
        Integer,
        ForeignKey(PublishingJob.id, ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    platform_publication_id = Column(
        Integer,
        ForeignKey(PlatformPublication.id, ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    video_project_id = Column(
        Integer,
        ForeignKey(VideoProject.id, ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    social_account_id = Column(
        Integer,
        ForeignKey("social_accounts.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    event_type = Column(String(100), nullable=False, index=True)
    actor = Column(String(255), nullable=True)
    details = Column(JSON, nullable=False, default=dict)

    publishing_job = relationship("PublishingJob", back_populates="audit_events")
    platform_publication = relationship("PlatformPublication", back_populates="audit_events")
    video_project = relationship("VideoProject", back_populates="publishing_audit_events")
    social_account = relationship("SocialAccount", back_populates="audit_events")

    __table_args__ = (
        CheckConstraint("length(trim(event_type)) > 0", name="ck_publishing_audit_event_type"),
        Index("ix_publishing_audit_job_created", "publishing_job_id", "created_at"),
        Index("ix_publishing_audit_event_created", "event_type", "created_at"),
    )


@event.listens_for(PlatformPublication, "before_delete")
def protect_published_publication(mapper, connection, target):
    """Preserve completed platform publication history."""
    if target.publication_status == PublicationStatus.PUBLISHED.value:
        raise ValueError(
            f"Cannot delete completed PlatformPublication (id={target.id}, "
            f"platform={target.platform}, post_id={target.platform_post_id}). "
            "Published history must be preserved for audit and historical tracking."
        )


@event.listens_for(PublishingJob, "before_delete")
def protect_published_job(mapper, connection, target):
    """Preserve a publishing job that contains completed platform publications."""
    for pub in target.publications:
        if pub.publication_status == PublicationStatus.PUBLISHED.value:
            raise ValueError(
                f"Cannot delete PublishingJob (id={target.id}) because it contains "
                f"completed publication (id={pub.id}, platform={pub.platform}). "
                "Completed publication history must be preserved."
            )
