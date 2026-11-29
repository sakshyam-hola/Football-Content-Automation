"""
FootyFlow AI - Publishing Models, Encryption Vault, & Schemas Tests (Phase 8 – Stage 1).
Covers:
1. AES-256-GCM encryption/decryption roundtrip.
2. Unique random nonces producing different ciphertexts for identical plaintext.
3. Tampering / authentication tag verification rejection.
4. Invalid encryption key handling (length/format).
5. Missing encryption key handling.
6. Safe token masking for logs and telemetry.
7. SocialAccount creation with service-encrypted tokens.
8. Unique constraint on (platform, platform_account_id).
9. PublishingJob creation with VideoProject foreign key.
10. Unique idempotency constraint preventing duplicate publishing jobs.
11. PlatformPublication independent lifecycle statuses across platforms.
12. Cascade deletion of publication records on job removal.
13. Pydantic schema validation and absolute exclusion of credential fields in response models.
"""

import uuid
import pytest
from datetime import datetime, timezone, timedelta
from sqlalchemy.exc import IntegrityError
from unittest.mock import patch

from backend.database import SessionLocal, init_db
from backend.models.script import Script
from backend.models.audio import AudioAsset
from backend.models.video import VideoProject
from backend.models.publishing import (
    SocialAccount,
    PublishingJob,
    PlatformPublication,
    PublishingPlatform,
    AccountStatus,
    JobExecutionStatus,
    PublicationStatus,
)
from backend.schemas.publishing import (
    SocialAccountCreate,
    SocialAccountResponse,
    PublishingMetadata,
    PublishingJobCreate,
    PublishingJobResponse,
    PlatformPublicationResponse,
    PublishingQueueStatus,
)
from backend.services.token_vault import (
    TokenVault,
    token_vault,
    MissingKeyError,
    InvalidKeyError,
    TamperingError,
    DecryptionError,
)


@pytest.fixture(autouse=True)
def setup_database():
    init_db()


@pytest.fixture
def db_session():
    session = SessionLocal()
    yield session
    session.rollback()
    session.close()


@pytest.fixture
def sample_video_project(db_session):
    """Creates minimal valid VideoProject for publishing relationships."""
    script = Script(
        topic_id=1,
        title=f"Publishing Test Script {uuid.uuid4().hex[:6]}",
        hook="Test hook",
        introduction="Intro",
        main_story="Main story",
        conclusion="Conclusion",
        full_narration="Full narration",
    )
    db_session.add(script)
    db_session.flush()

    audio = AudioAsset(
        script_id=script.id,
        file_path="audio/test_publish.wav",
        mime_type="audio/wav",
        duration_sec=30.0,
    )
    db_session.add(audio)
    db_session.flush()

    project = VideoProject(
        title="Test Publishing Video",
        script_id=script.id,
        audio_asset_id=audio.id,
        status="completed",
        approval_status="approved",
    )
    db_session.add(project)
    db_session.commit()
    db_session.refresh(project)
    return project


# ==========================================================================
# 1. AES-256-GCM Token Vault Tests
# ==========================================================================

def test_token_vault_aesgcm_roundtrip():
    """Verifies that a plaintext OAuth token encrypts and decrypts accurately with AES-256-GCM."""
    test_key = TokenVault.generate_key()
    vault = TokenVault(key=test_key)

    original_token = "ya29.a0ARrdaM8SampleYouTubeAccessToken_123456789"
    cipher_payload = vault.encrypt(original_token)

    assert cipher_payload.startswith("v1:")
    # Ciphertext must differ from plaintext
    assert original_token not in cipher_payload

    # Decrypt and verify exact match
    decrypted = vault.decrypt(cipher_payload)
    assert decrypted == original_token


def test_token_vault_unique_nonces_produce_different_ciphertexts():
    """Encrypting the same plaintext twice must produce different ciphertexts due to random 96-bit nonces."""
    vault = TokenVault(key=TokenVault.generate_key())
    token = "secret_tiktok_oauth_token_987654"

    c1 = vault.encrypt(token)
    c2 = vault.encrypt(token)

    assert c1 != c2, "Encryption without unique nonce detected (security violation)"
    assert vault.decrypt(c1) == token
    assert vault.decrypt(c2) == token


def test_token_vault_tampering_rejection():
    """Tampering with even a single bit of ciphertext or tag must raise TamperingError."""
    vault = TokenVault(key=TokenVault.generate_key())
    token = "meta_instagram_long_lived_user_access_token_abc"
    cipher_payload = vault.encrypt(token)

    version, nonce_hex, cipher_hex = cipher_payload.split(":")
    # Tamper with the last character of the ciphertext/tag
    tampered_last_char = "0" if cipher_hex[-1] != "0" else "1"
    tampered_cipher_hex = cipher_hex[:-1] + tampered_last_char
    tampered_payload = f"{version}:{nonce_hex}:{tampered_cipher_hex}"

    with pytest.raises(TamperingError) as exc_info:
        vault.decrypt(tampered_payload)

    assert "authentication tag verification failed" in str(exc_info.value).lower()


def test_token_vault_invalid_key_handling():
    """Invalid key lengths or malformed keys must raise InvalidKeyError."""
    # 1. Key too short (16 bytes = 128 bit instead of 256 bit)
    short_key = b"1234567890123456"
    with pytest.raises(InvalidKeyError):
        TokenVault(key=short_key)

    # 2. Key too long (40 bytes)
    long_key = b"A" * 40
    with pytest.raises(InvalidKeyError):
        TokenVault(key=long_key)

    # 3. Malformed hex string
    bad_hex = "Z" * 64
    with pytest.raises(InvalidKeyError):
        TokenVault(key=bad_hex)


def test_token_vault_missing_key_handling():
    """When no key is configured in constructor or settings, operations must raise MissingKeyError."""
    vault = TokenVault(key=None)
    with patch("backend.config.settings.PUBLISHING_TOKEN_ENCRYPTION_KEY", None):
        with pytest.raises(MissingKeyError) as exc_info:
            vault.encrypt("test_token")
        assert "not configured" in str(exc_info.value)


def test_token_vault_masking():
    """Confirms token masking hides credentials in logs and summaries."""
    long_token = "ya29.a0ARrdaM987654321xyz"
    masked = TokenVault.mask_token(long_token)
    assert masked == "ya29...1xyz"
    assert "987654321" not in masked

    short_token = "12345"
    assert TokenVault.mask_token(short_token) == "****"

    assert TokenVault.mask_token(None) == ""
    assert TokenVault.mask_token("") == ""


# ==========================================================================
# 2. Database Model & Relationship Tests
# ==========================================================================

def test_social_account_model_creation(db_session):
    """Creates a SocialAccount with encrypted credentials and verified metadata."""
    key = TokenVault.generate_key()
    vault = TokenVault(key=key)

    encrypted_access = vault.encrypt("raw_google_access_token_123")
    encrypted_refresh = vault.encrypt("raw_google_refresh_token_456")

    account = SocialAccount(
        platform=PublishingPlatform.YOUTUBE_SHORTS.value,
        platform_account_id=f"UC_{uuid.uuid4().hex[:8]}",
        account_name="FootyFlow YouTube Channel",
        encrypted_access_token=encrypted_access,
        encrypted_refresh_token=encrypted_refresh,
        token_expiry=datetime.now(timezone.utc) + timedelta(hours=1),
        scopes=["https://www.googleapis.com/auth/youtube.upload"],
        account_status=AccountStatus.CONNECTED.value,
        is_mock=True,
    )
    db_session.add(account)
    db_session.commit()
    db_session.refresh(account)

    assert account.id is not None
    assert account.is_mock is True
    assert account.scopes == ["https://www.googleapis.com/auth/youtube.upload"]
    # Plaintext token must not be in database column
    assert "raw_google_access_token" not in account.encrypted_access_token

    # Verify decryptability
    decrypted = vault.decrypt(account.encrypted_access_token)
    assert decrypted == "raw_google_access_token_123"


def test_social_account_unique_constraint(db_session):
    """Enforces unique constraint on (platform, platform_account_id)."""
    pid = f"account_{uuid.uuid4().hex[:8]}"
    a1 = SocialAccount(
        platform="tiktok",
        platform_account_id=pid,
        account_name="TikTok Account 1",
        encrypted_access_token="v1:fake:nonce",
    )
    db_session.add(a1)
    db_session.commit()

    a2 = SocialAccount(
        platform="tiktok",
        platform_account_id=pid,
        account_name="TikTok Account Duplicate",
        encrypted_access_token="v1:fake:nonce2",
    )
    db_session.add(a2)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


def test_publishing_job_and_platform_publications_relationship(db_session, sample_video_project):
    """Verifies relationships between VideoProject, PublishingJob, and multiple PlatformPublications."""
    job = PublishingJob(
        video_project_id=sample_video_project.id,
        requested_by="Lead Editor",
        execution_status=JobExecutionStatus.QUEUED.value,
        idempotency_key=f"idemp_{uuid.uuid4().hex}",
    )
    db_session.add(job)
    db_session.flush()

    # Add YouTube publication
    pub_yt = PlatformPublication(
        publishing_job_id=job.id,
        platform="youtube_shorts",
        publication_status=PublicationStatus.PUBLISHED.value,
        platform_post_id="dQw4w9WgXcQ",
        published_url="https://youtube.com/shorts/dQw4w9WgXcQ",
    )
    # Add TikTok publication
    pub_tk = PlatformPublication(
        publishing_job_id=job.id,
        platform="tiktok",
        publication_status=PublicationStatus.FAILED.value,
        platform_error_code="RATE_LIMIT",
        platform_error_message="TikTok daily direct post quota reached.",
    )
    db_session.add_all([pub_yt, pub_tk])
    db_session.commit()

    # Verify bidirectional navigation
    refreshed_job = db_session.get(PublishingJob, job.id)
    assert len(refreshed_job.publications) == 2
    assert refreshed_job.video_project.id == sample_video_project.id
    assert sample_video_project.publishing_jobs[0].id == job.id

    # Verify independent platform statuses
    yt_rec = next(p for p in refreshed_job.publications if p.platform == "youtube_shorts")
    tk_rec = next(p for p in refreshed_job.publications if p.platform == "tiktok")

    assert yt_rec.publication_status == "published"
    assert yt_rec.published_url == "https://youtube.com/shorts/dQw4w9WgXcQ"
    assert tk_rec.publication_status == "failed"
    assert tk_rec.platform_error_code == "RATE_LIMIT"


def test_publishing_job_idempotency_constraint(db_session, sample_video_project):
    """Idempotency key prevents duplicate jobs for the same request."""
    shared_key = f"idemp_{uuid.uuid4().hex}"

    j1 = PublishingJob(
        video_project_id=sample_video_project.id,
        requested_by="Editor A",
        idempotency_key=shared_key,
    )
    db_session.add(j1)
    db_session.commit()

    j2 = PublishingJob(
        video_project_id=sample_video_project.id,
        requested_by="Editor B",
        idempotency_key=shared_key,
    )
    db_session.add(j2)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


def test_publishing_job_cascade_deletion(db_session, sample_video_project):
    """Deleting a PublishingJob cascades deletion to child PlatformPublications."""
    job = PublishingJob(
        video_project_id=sample_video_project.id,
        requested_by="Editor",
        idempotency_key=f"idemp_{uuid.uuid4().hex}",
    )
    db_session.add(job)
    db_session.flush()

    pub = PlatformPublication(
        publishing_job_id=job.id,
        platform="instagram_reels",
        publication_status=PublicationStatus.PENDING.value,
    )
    db_session.add(pub)
    db_session.commit()

    pub_id = pub.id
    job_id = job.id

    db_session.delete(job)
    db_session.commit()

    assert db_session.get(PublishingJob, job_id) is None
    assert db_session.get(PlatformPublication, pub_id) is None


# ==========================================================================
# 3. Pydantic Schemas & Security Leakage Prevention Tests
# ==========================================================================

def test_social_account_response_schema_never_exposes_tokens(db_session):
    """Confirms SocialAccountResponse schema strictly excludes token columns."""
    account = SocialAccount(
        platform="youtube_shorts",
        platform_account_id=f"UC_{uuid.uuid4().hex[:8]}",
        account_name="Official Channel",
        encrypted_access_token="v1:encrypted:access",
        encrypted_refresh_token="v1:encrypted:refresh",
        scopes=["youtube.upload"],
        account_status="connected",
        is_mock=True,
    )
    db_session.add(account)
    db_session.commit()
    db_session.refresh(account)

    schema_data = SocialAccountResponse.model_validate(account).model_dump()

    # Crucial security assertion: credentials must NOT exist in schema
    assert "access_token" not in schema_data
    assert "refresh_token" not in schema_data
    assert "encrypted_access_token" not in schema_data
    assert "encrypted_refresh_token" not in schema_data

    assert schema_data["account_name"] == "Official Channel"
    assert schema_data["platform"] == "youtube_shorts"
    assert schema_data["is_mock"] is True


def test_publishing_job_schemas_validation():
    """Tests Pydantic validation for job creation and queue telemetry schemas."""
    metadata = PublishingMetadata(
        title="Bellingham Masterclass vs City",
        caption="An in-depth vertical breakdown of the Madrid high-press escape.",
        hashtags=["#Shorts", "#Football", "#UCL"],
        privacy_level="public",
        platform_options={"tiktok_post_mode": "video.publish"},
    )
    assert metadata.title == "Bellingham Masterclass vs City"
    assert len(metadata.hashtags) == 3

    create_payload = PublishingJobCreate(
        video_project_id=10,
        platforms=["youtube_shorts", "tiktok"],
        metadata=metadata,
        requested_by="Admin",
        idempotency_key="unique_token_123",
    )
    assert create_payload.video_project_id == 10
    assert create_payload.platforms == ["youtube_shorts", "tiktok"]

    queue_status = PublishingQueueStatus(
        active_jobs=1,
        queue_length=3,
        worker_capacity=2,
        max_queue_size=10,
        is_mock_mode=True,
    )
    assert queue_status.active_jobs == 1
    assert queue_status.is_mock_mode is True


# ==========================================================================
# 4. Security & Audit Verification Tests
# ==========================================================================

def test_token_vault_invalid_configured_key_raises_invalid_key_error():
    """Configuring an invalid key in settings must raise InvalidKeyError, not MissingKeyError."""
    vault = TokenVault(key=None)
    with patch("backend.config.settings.PUBLISHING_TOKEN_ENCRYPTION_KEY", "malformed_key_string"):
        with pytest.raises(InvalidKeyError) as exc_info:
            vault.encrypt("secret_token")
        assert "256 bits" in str(exc_info.value) or "parse" in str(exc_info.value)


def test_social_account_repr_omits_tokens():
    """__repr__ must never leak encrypted or plaintext token credentials."""
    secret_access = "v1:0123456789abcdef:9876543210fedcba"
    secret_refresh = "v1:fedcba9876543210:0123456789abcdef"
    account = SocialAccount(
        id=42,
        platform="youtube_shorts",
        platform_account_id="UC_sec_channel",
        account_name="Secure Channel",
        encrypted_access_token=secret_access,
        encrypted_refresh_token=secret_refresh,
        account_status="connected",
        is_mock=True,
    )
    repr_str = repr(account)
    assert "UC_sec_channel" in repr_str
    assert "Secure Channel" in repr_str
    assert "connected" in repr_str
    # Verify no token ciphertext is leaked in string representation
    assert secret_access not in repr_str
    assert secret_refresh not in repr_str
    assert "encrypted_access_token" not in repr_str
    assert "encrypted_refresh_token" not in repr_str


def test_published_publication_deletion_protection(db_session, sample_video_project):
    """
    Completed publication records and their parent jobs cannot be deleted.
    Preserves audit history and prevents accidental destruction of live publication records.
    """
    job = PublishingJob(
        video_project_id=sample_video_project.id,
        requested_by="Compliance Auditor",
        execution_status=JobExecutionStatus.COMPLETED.value,
        idempotency_key=f"idemp_{uuid.uuid4().hex}",
    )
    db_session.add(job)
    db_session.flush()

    pub = PlatformPublication(
        publishing_job_id=job.id,
        platform="youtube_shorts",
        publication_status=PublicationStatus.PUBLISHED.value,
        platform_post_id="post_audit_123",
        published_url="https://youtube.com/shorts/post_audit_123",
    )
    db_session.add(pub)
    db_session.commit()

    # 1. Attempting to directly delete a published publication must fail
    db_session.delete(pub)
    with pytest.raises(ValueError) as exc_info:
        db_session.commit()
    assert "Cannot delete completed PlatformPublication" in str(exc_info.value)
    db_session.rollback()

    # 2. Attempting to delete the parent PublishingJob containing a published record must fail
    job_to_delete = db_session.get(PublishingJob, job.id)
    db_session.delete(job_to_delete)
    with pytest.raises(ValueError) as exc_info:
        db_session.commit()
    assert "Cannot delete" in str(exc_info.value)
    assert "preserved" in str(exc_info.value).lower()
    db_session.rollback()


def test_social_account_deletion_preserves_publication_history(db_session, sample_video_project):
    """
    Deleting or disconnecting a SocialAccount must NOT delete associated PlatformPublication records.
    Historical publications must be retained with social_account_id set to NULL.
    """
    key = TokenVault.generate_key()
    vault = TokenVault(key=key)
    account = SocialAccount(
        platform=PublishingPlatform.TIKTOK.value,
        platform_account_id=f"tt_user_{uuid.uuid4().hex[:8]}",
        account_name="TikTok Preserved History Account",
        encrypted_access_token=vault.encrypt("token_data"),
        account_status=AccountStatus.CONNECTED.value,
        is_mock=True,
    )
    db_session.add(account)
    db_session.commit()
    db_session.refresh(account)

    job = PublishingJob(
        video_project_id=sample_video_project.id,
        requested_by="Admin",
        idempotency_key=f"idemp_{uuid.uuid4().hex}",
    )
    db_session.add(job)
    db_session.flush()

    pub = PlatformPublication(
        publishing_job_id=job.id,
        social_account_id=account.id,
        platform="tiktok",
        publication_status=PublicationStatus.PENDING.value,
    )
    db_session.add(pub)
    db_session.commit()
    db_session.refresh(pub)

    pub_id = pub.id
    account_id = account.id

    # Delete the social account
    db_session.delete(account)
    db_session.commit()

    # The social account is removed, but publication remains intact with social_account_id set to None
    assert db_session.get(SocialAccount, account_id) is None
    persisted_pub = db_session.get(PlatformPublication, pub_id)
    assert persisted_pub is not None
    assert persisted_pub.social_account_id is None
