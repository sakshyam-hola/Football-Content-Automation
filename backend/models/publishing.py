"""
FootyFlow AI - Publishing Agent Database Models (Phase 8 – Stage 1)
Models for managing connected social accounts, multi-platform publishing jobs,
and platform publication statuses.
"""

from enum import Enum
from sqlalchemy import (
    Column,
    Integer,
    String,
    Text,
    DateTime,
    Boolean,
    ForeignKey,
    JSON,
    Enum as SAEnum,
    UniqueConstraint,
    event,
)
from sqlalchemy.orm import relationship

from backend.database import Base
from backend.models.base import TimestampMixin
from backend.models.video import VideoProject


# --------------------------------------------------------------------------
# Enums
# --------------------------------------------------------------------------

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


# --------------------------------------------------------------------------
# 1. SocialAccount Model
# --------------------------------------------------------------------------

class SocialAccount(Base, TimestampMixin):
    """
    Connected platform account credentials.
    Access tokens and refresh tokens are strictly stored as AES-256-GCM ciphertext.
    """
    __tablename__ = "social_accounts"

    id = Column(Integer, primary_key=True, index=True)
    platform = Column(String(50), nullable=False, index=True)
    platform_account_id = Column(String(100), nullable=False, index=True)
    account_name = Column(String(255), nullable=False)

    # Encrypted credentials (AES-256-GCM ciphertext)
    encrypted_access_token = Column(Text, nullable=False)
    encrypted_refresh_token = Column(Text, nullable=True)
    token_expiry = Column(DateTime, nullable=True)

    # Scopes & permissions (e.g. ['youtube.upload'], ['video.publish'], ['video.upload'])
    scopes = Column(JSON, default=list, nullable=False)
    account_status = Column(String(50), default=AccountStatus.CONNECTED.value, nullable=False, index=True)
    is_mock = Column(Boolean, default=True, nullable=False)

    # Relationships
    publications = relationship(
        "PlatformPublication",
        back_populates="social_account",
    )

    __table_args__ = (
        UniqueConstraint("platform", "platform_account_id", name="uq_social_account_platform_id"),
    )

    def __repr__(self) -> str:
        """Safe string representation strictly excluding token credentials."""
        return (
            f"<SocialAccount id={self.id} platform={self.platform!r} "
            f"platform_account_id={self.platform_account_id!r} "
            f"account_name={self.account_name!r} status={self.account_status!r}>"
        )


# --------------------------------------------------------------------------
# 2. PublishingJob Model
# --------------------------------------------------------------------------

class PublishingJob(Base, TimestampMixin):
    """
    Represents an authorized multi-platform publishing intent.
    One PublishingJob coordinates distribution across one or more target platforms.
    """
    __tablename__ = "publishing_jobs"

    id = Column(Integer, primary_key=True, index=True)
    video_project_id = Column(Integer, ForeignKey(VideoProject.id), nullable=False, index=True)
    requested_by = Column(String(255), nullable=False)

    execution_status = Column(String(50), default=JobExecutionStatus.QUEUED.value, nullable=False, index=True)
    scheduled_at = Column(DateTime, nullable=True)
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    error_message = Column(Text, nullable=True)

    # Idempotency constraint prevents duplicate publishing runs
    idempotency_key = Column(String(128), unique=True, index=True, nullable=False)

    # Relationships
    video_project = relationship("VideoProject", back_populates="publishing_jobs")
    publications = relationship(
        "PlatformPublication",
        back_populates="publishing_job",
        cascade="all, delete-orphan",
        order_by="PlatformPublication.id.asc()",
    )

    def __repr__(self) -> str:
        return (
            f"<PublishingJob id={self.id} video_project_id={self.video_project_id} "
            f"status={self.execution_status!r} requested_by={self.requested_by!r}>"
        )


# --------------------------------------------------------------------------
# 3. PlatformPublication Model
# --------------------------------------------------------------------------

class PlatformPublication(Base, TimestampMixin):
    """
    Individual platform publication record within a PublishingJob.
    Maintains independent publication status, post identifiers, and error states.
    """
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

    # Relationships
    publishing_job = relationship("PublishingJob", back_populates="publications")
    social_account = relationship("SocialAccount", back_populates="publications")

    def __repr__(self) -> str:
        return (
            f"<PlatformPublication id={self.id} job_id={self.publishing_job_id} "
            f"platform={self.platform!r} status={self.publication_status!r} "
            f"post_id={self.platform_post_id!r}>"
        )


# --------------------------------------------------------------------------
# 4. Publication Preservation Safeguards
# --------------------------------------------------------------------------

@event.listens_for(PlatformPublication, "before_delete")
def protect_published_publication(mapper, connection, target):
    """
    Preservation safeguard: Prevents deletion of completed publications.
    Published records must remain preserved for audit, analytics, and platform synchronization.
    """
    if target.publication_status == PublicationStatus.PUBLISHED.value:
        raise ValueError(
            f"Cannot delete completed PlatformPublication (id={target.id}, "
            f"platform={target.platform}, post_id={target.platform_post_id}). "
            "Published history must be preserved for audit and historical tracking."
        )


@event.listens_for(PublishingJob, "before_delete")
def protect_published_job(mapper, connection, target):
    """
    Preservation safeguard: Prevents deletion of PublishingJob that contains completed publications.
    """
    for pub in target.publications:
        if pub.publication_status == PublicationStatus.PUBLISHED.value:
            raise ValueError(
                f"Cannot delete PublishingJob (id={target.id}) because it contains "
                f"completed publication (id={pub.id}, platform={pub.platform}). "
                "Completed publication history must be preserved."
            )
