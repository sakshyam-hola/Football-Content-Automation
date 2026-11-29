"""
FootyFlow AI - Pre-Publishing Gatekeeper (Phase 8 – Stage 2)
Centralized validation service enforcing strict readiness rules before any video
can be scheduled or dispatched to external publishing platforms.

Validation Domains:
1. Video Readiness:
   - Video project existence and status.
   - Rendered video output presence.
   - Video file existence on disk and accessibility.
   - Rendering completion and technical metadata (duration, aspect ratio, resolution).

2. Monetization Approval:
   - Associated MonetizationAssessment existence.
   - Assessment execution completion (COMPLETED status).
   - Human review status (APPROVED or OVERRIDDEN).
   - Low risk score alone is NEVER treated as approval.
   - BLOCKED, REJECTED, INCOMPLETE, or UNREVIEWED assessments are strictly blocked.

3. Account Validation:
   - Social account existence and platform matching.
   - Active connection status (CONNECTED; not EXPIRED, REAUTH_REQUIRED, or DISCONNECTED).
   - Mock account isolation (mock accounts permitted ONLY when PUBLISHING_MOCK_MODE=True).

4. Platform-Specific Constraints:
   - YouTube Shorts: Title length (<=100), description (<=5000), privacy level, duration.
   - Instagram Reels: Caption length (<=2200), vertical aspect ratio, duration.
   - TikTok: Caption length (<=2200), publishing mode ('video.publish' vs 'video.upload').

The Gatekeeper is strictly read-only and never performs publishing or network calls.
"""

import os
from datetime import datetime, timezone
from enum import Enum
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from backend.config import settings
from backend.models.video import VideoProject, VideoOutput
from backend.models.monetization import (
    MonetizationAssessment,
    ExecutionStatus as MonetizationExecutionStatus,
    ReviewStatus,
    OverallRiskStatus,
)
from backend.models.publishing import (
    PublishingPlatform,
    SocialAccount,
    AccountStatus,
)
from backend.schemas.publishing import PublishingMetadata


# --------------------------------------------------------------------------
# Gatekeeper Models & Schemas
# --------------------------------------------------------------------------

class CheckStatus(str, Enum):
    PASSED = "passed"
    FAILED = "failed"
    WARNING = "warning"


class GatekeeperCheck(BaseModel):
    name: str = Field(..., description="Unique check identifier")
    status: CheckStatus = Field(..., description="Outcome of the individual check")
    explanation: str = Field(..., description="Human-readable explanation of the check result")
    details: Optional[Dict[str, Any]] = Field(default=None, description="Optional diagnostic details")


class GatekeeperResult(BaseModel):
    allowed: bool = Field(..., description="True if all critical checks passed and publishing is authorized")
    overall_status: str = Field(..., description="'passed', 'failed', or 'warning'")
    platform: str = Field(..., description="Target platform evaluated")
    video_project_id: int = Field(..., description="ID of the video project evaluated")
    errors: List[str] = Field(default_factory=list, description="List of blocking failure reasons")
    warnings: List[str] = Field(default_factory=list, description="List of non-blocking warnings")
    checks: List[GatekeeperCheck] = Field(default_factory=list, description="Granular check-by-check breakdown")


# --------------------------------------------------------------------------
# Pre-Publishing Gatekeeper Service
# --------------------------------------------------------------------------

class PrePublishingGatekeeper:
    """
    Centralized validation gatekeeper. Evaluates projects, monetization compliance,
    social accounts, and platform parameters before publishing authorization.
    """

    def evaluate(
        self,
        db: Session,
        video_project_id: int,
        platform: str,
        social_account_id: Optional[int] = None,
        metadata: Optional[PublishingMetadata] = None,
        scheduled_at: Optional[datetime] = None,
    ) -> GatekeeperResult:
        """
        Runs comprehensive pre-publishing evaluation for a target project and platform.
        """
        errors: List[str] = []
        warnings: List[str] = []
        checks: List[GatekeeperCheck] = []

        # Normalize platform
        try:
            target_platform = PublishingPlatform(platform).value
        except ValueError:
            target_platform = str(platform)
            errors.append(f"Unsupported publishing platform: '{platform}'.")
            checks.append(GatekeeperCheck(
                name="platform_supported",
                status=CheckStatus.FAILED,
                explanation=f"Platform '{platform}' is not supported by FootyFlow AI.",
            ))

        # 1. Video Readiness Checks
        video_project, video_output = self._check_video_readiness(
            db, video_project_id, errors, warnings, checks
        )

        # 2. Monetization Approval Checks
        self._check_monetization_approval(
            db, video_project_id, errors, warnings, checks
        )

        # 3. Social Account Validation Checks
        self._check_social_account(
            db, social_account_id, target_platform, errors, warnings, checks
        )

        # 4. Platform-Specific Metadata & Options Validation
        if metadata:
            self._check_platform_metadata(
                target_platform, metadata, video_output, scheduled_at, errors, warnings, checks
            )
        else:
            warnings.append("No publishing metadata supplied for validation; relying on defaults.")
            checks.append(GatekeeperCheck(
                name="metadata_provided",
                status=CheckStatus.WARNING,
                explanation="Publishing metadata was omitted; preliminary gate evaluation only.",
            ))

        # Determine overall status
        allowed = len(errors) == 0
        if not allowed:
            overall_status = "failed"
        elif len(warnings) > 0:
            overall_status = "warning"
        else:
            overall_status = "passed"

        return GatekeeperResult(
            allowed=allowed,
            overall_status=overall_status,
            platform=target_platform,
            video_project_id=video_project_id,
            errors=errors,
            warnings=warnings,
            checks=checks,
        )

    # ----------------------------------------------------------------------
    # 1. Video Readiness
    # ----------------------------------------------------------------------

    def _check_video_readiness(
        self,
        db: Session,
        video_project_id: int,
        errors: List[str],
        warnings: List[str],
        checks: List[GatekeeperCheck],
    ) -> tuple[Optional[VideoProject], Optional[VideoOutput]]:
        """Verifies project existence, rendering completion, file existence, and specs."""
        project = db.get(VideoProject, video_project_id)
        if not project:
            msg = f"VideoProject with ID {video_project_id} does not exist."
            errors.append(msg)
            checks.append(GatekeeperCheck(
                name="video_project_exists",
                status=CheckStatus.FAILED,
                explanation=msg,
            ))
            return None, None

        checks.append(GatekeeperCheck(
            name="video_project_exists",
            status=CheckStatus.PASSED,
            explanation=f"VideoProject '{project.title}' (ID {project.id}) found.",
            details={"title": project.title, "status": project.status},
        ))

        # Check project status
        if project.status not in ("completed", "approved"):
            msg = f"Video project status is '{project.status}'. Only 'completed' or 'approved' projects can be published."
            errors.append(msg)
            checks.append(GatekeeperCheck(
                name="video_project_status",
                status=CheckStatus.FAILED,
                explanation=msg,
            ))
        else:
            checks.append(GatekeeperCheck(
                name="video_project_status",
                status=CheckStatus.PASSED,
                explanation=f"Video project status '{project.status}' is ready for publishing.",
            ))

        # Locate non-preview rendered video output
        outputs = project.outputs or []
        master_outputs = [o for o in outputs if getattr(o, "is_preview", 0) == 0]
        chosen_output = master_outputs[-1] if master_outputs else (outputs[-1] if outputs else None)

        if not chosen_output:
            msg = f"No rendered video output found for VideoProject ID {video_project_id}."
            errors.append(msg)
            checks.append(GatekeeperCheck(
                name="video_output_exists",
                status=CheckStatus.FAILED,
                explanation=msg,
            ))
            return project, None

        checks.append(GatekeeperCheck(
            name="video_output_exists",
            status=CheckStatus.PASSED,
            explanation=f"Rendered video output (ID {chosen_output.id}) located.",
            details={"output_id": chosen_output.id, "resolution": chosen_output.resolution},
        ))

        # Check physical file existence and readability
        file_path = chosen_output.file_path
        if not file_path:
            msg = "Video output record does not contain a file_path."
            errors.append(msg)
            checks.append(GatekeeperCheck(
                name="video_file_accessible",
                status=CheckStatus.FAILED,
                explanation=msg,
            ))
        elif not os.path.exists(file_path):
            msg = f"Rendered video file not found on disk at '{file_path}'."
            errors.append(msg)
            checks.append(GatekeeperCheck(
                name="video_file_accessible",
                status=CheckStatus.FAILED,
                explanation=msg,
                details={"file_path": file_path},
            ))
        else:
            file_size = os.path.getsize(file_path)
            if file_size == 0:
                msg = f"Rendered video file at '{file_path}' is empty (0 bytes)."
                errors.append(msg)
                checks.append(GatekeeperCheck(
                    name="video_file_accessible",
                    status=CheckStatus.FAILED,
                    explanation=msg,
                ))
            else:
                checks.append(GatekeeperCheck(
                    name="video_file_accessible",
                    status=CheckStatus.PASSED,
                    explanation=f"Rendered video file exists and is accessible ({file_size} bytes).",
                    details={"file_path": file_path, "size_bytes": file_size},
                ))

        # Technical metadata validation
        duration = getattr(chosen_output, "duration_sec", 0.0) or 0.0
        aspect = getattr(chosen_output, "aspect_ratio", "") or ""

        if duration <= 0.0:
            msg = f"Video output duration is invalid ({duration}s)."
            errors.append(msg)
            checks.append(GatekeeperCheck(
                name="video_technical_specs",
                status=CheckStatus.FAILED,
                explanation=msg,
            ))
        else:
            checks.append(GatekeeperCheck(
                name="video_technical_specs",
                status=CheckStatus.PASSED,
                explanation=f"Technical metadata verified: duration={duration}s, aspect_ratio={aspect}.",
                details={"duration_sec": duration, "aspect_ratio": aspect},
            ))

        return project, chosen_output

    # ----------------------------------------------------------------------
    # 2. Monetization Approval
    # ----------------------------------------------------------------------

    def _check_monetization_approval(
        self,
        db: Session,
        video_project_id: int,
        errors: List[str],
        warnings: List[str],
        checks: List[GatekeeperCheck],
    ) -> None:
        """
        Verifies that a MonetizationAssessment exists, completed execution,
        and received explicit human review approval or override.
        """
        # Fetch the latest assessment for this project
        assessment = (
            db.query(MonetizationAssessment)
            .filter(MonetizationAssessment.video_project_id == video_project_id)
            .order_by(MonetizationAssessment.id.desc())
            .first()
        )

        if not assessment:
            msg = (
                f"No MonetizationAssessment found for VideoProject ID {video_project_id}. "
                "Content must undergo monetization assessment before publishing."
            )
            errors.append(msg)
            checks.append(GatekeeperCheck(
                name="monetization_assessment_exists",
                status=CheckStatus.FAILED,
                explanation=msg,
            ))
            return

        checks.append(GatekeeperCheck(
            name="monetization_assessment_exists",
            status=CheckStatus.PASSED,
            explanation=f"MonetizationAssessment (ID {assessment.id}) found.",
            details={"assessment_id": assessment.id},
        ))

        # Check execution status
        exec_status = getattr(assessment.execution_status, "value", assessment.execution_status)
        if exec_status != MonetizationExecutionStatus.COMPLETED.value:
            msg = (
                f"Monetization assessment execution is not completed (current status: '{exec_status}'). "
                "Assessment must finish execution before publishing."
            )
            errors.append(msg)
            checks.append(GatekeeperCheck(
                name="monetization_execution_status",
                status=CheckStatus.FAILED,
                explanation=msg,
                details={"execution_status": str(exec_status)},
            ))
            return

        checks.append(GatekeeperCheck(
            name="monetization_execution_status",
            status=CheckStatus.PASSED,
            explanation="Monetization assessment execution completed successfully.",
        ))

        # Check overall risk category
        risk_status = getattr(assessment.overall_risk, "value", assessment.overall_risk)
        review_status = getattr(assessment.review_status, "value", assessment.review_status)

        # Human Review Rule: Low risk score alone is NOT sufficient.
        # An explicit human review decision (approved or overridden) is mandatory.
        if review_status == ReviewStatus.PENDING.value:
            msg = (
                f"Monetization assessment (ID {assessment.id}) is pending human review. "
                "A low risk score alone does not authorize publishing; human editorial review is required."
            )
            errors.append(msg)
            checks.append(GatekeeperCheck(
                name="monetization_human_review",
                status=CheckStatus.FAILED,
                explanation=msg,
                details={"review_status": review_status, "risk_category": str(risk_status)},
            ))
            return

        if review_status == ReviewStatus.REJECTED.value:
            msg = f"Monetization assessment (ID {assessment.id}) was REJECTED during human review."
            errors.append(msg)
            checks.append(GatekeeperCheck(
                name="monetization_human_review",
                status=CheckStatus.FAILED,
                explanation=msg,
                details={"review_status": review_status},
            ))
            return

        if review_status not in (ReviewStatus.APPROVED.value, ReviewStatus.OVERRIDDEN.value):
            msg = f"Monetization assessment has invalid review status '{review_status}'."
            errors.append(msg)
            checks.append(GatekeeperCheck(
                name="monetization_human_review",
                status=CheckStatus.FAILED,
                explanation=msg,
            ))
            return

        # Check if project was blocked and whether override was applied
        if risk_status in (OverallRiskStatus.BLOCKED.value, "blocked"):
            if review_status != ReviewStatus.OVERRIDDEN.value:
                msg = (
                    f"Monetization assessment has risk status 'BLOCKED'. "
                    "Cannot publish blocked content unless explicitly OVERRIDDEN with compliance justification."
                )
                errors.append(msg)
                checks.append(GatekeeperCheck(
                    name="monetization_risk_status",
                    status=CheckStatus.FAILED,
                    explanation=msg,
                    details={"risk_status": str(risk_status), "review_status": review_status},
                ))
                return
            else:
                warnings.append(
                    f"Content had BLOCKED risk status but was explicitly OVERRIDDEN during editorial review."
                )
                checks.append(GatekeeperCheck(
                    name="monetization_risk_status",
                    status=CheckStatus.WARNING,
                    explanation="Content was overridden despite high policy/copyright risk. Proceed with caution.",
                    details={"risk_status": str(risk_status), "review_status": review_status},
                ))
        else:
            checks.append(GatekeeperCheck(
                name="monetization_risk_status",
                status=CheckStatus.PASSED,
                explanation=f"Monetization risk '{risk_status}' passed with review status '{review_status}'.",
                details={"risk_status": str(risk_status), "review_status": review_status},
            ))

        checks.append(GatekeeperCheck(
            name="monetization_human_review",
            status=CheckStatus.PASSED,
            explanation=f"Human editorial approval confirmed (status: '{review_status}').",
            details={"review_status": review_status},
        ))

    # ----------------------------------------------------------------------
    # 3. Social Account Validation
    # ----------------------------------------------------------------------

    def _check_social_account(
        self,
        db: Session,
        social_account_id: Optional[int],
        platform: str,
        errors: List[str],
        warnings: List[str],
        checks: List[GatekeeperCheck],
    ) -> Optional[SocialAccount]:
        """Validates social account presence, platform affinity, active connection, and mock isolation."""
        if social_account_id is None:
            # Check if any active account exists for the platform
            account = (
                db.query(SocialAccount)
                .filter(
                    SocialAccount.platform == platform,
                    SocialAccount.account_status == AccountStatus.CONNECTED.value,
                )
                .first()
            )
            if not account:
                msg = f"No active connected SocialAccount found for platform '{platform}'."
                errors.append(msg)
                checks.append(GatekeeperCheck(
                    name="social_account_available",
                    status=CheckStatus.FAILED,
                    explanation=msg,
                ))
                return None
            checks.append(GatekeeperCheck(
                name="social_account_available",
                status=CheckStatus.PASSED,
                explanation=f"Default active account '{account.account_name}' (ID {account.id}) selected for '{platform}'.",
            ))
            return account

        account = db.get(SocialAccount, social_account_id)
        if not account:
            msg = f"SocialAccount with ID {social_account_id} does not exist."
            errors.append(msg)
            checks.append(GatekeeperCheck(
                name="social_account_exists",
                status=CheckStatus.FAILED,
                explanation=msg,
            ))
            return None

        checks.append(GatekeeperCheck(
            name="social_account_exists",
            status=CheckStatus.PASSED,
            explanation=f"SocialAccount '{account.account_name}' (ID {account.id}) found.",
        ))

        # Platform affinity check
        if account.platform != platform:
            msg = (
                f"SocialAccount '{account.account_name}' belongs to platform '{account.platform}', "
                f"not requested platform '{platform}'."
            )
            errors.append(msg)
            checks.append(GatekeeperCheck(
                name="social_account_platform_match",
                status=CheckStatus.FAILED,
                explanation=msg,
                details={"account_platform": account.platform, "requested_platform": platform},
            ))
        else:
            checks.append(GatekeeperCheck(
                name="social_account_platform_match",
                status=CheckStatus.PASSED,
                explanation=f"Account platform matches target platform '{platform}'.",
            ))

        # Connection status check
        if account.account_status != AccountStatus.CONNECTED.value:
            msg = (
                f"SocialAccount '{account.account_name}' is not connected "
                f"(current status: '{account.account_status}'). Reauthorization required."
            )
            errors.append(msg)
            checks.append(GatekeeperCheck(
                name="social_account_active",
                status=CheckStatus.FAILED,
                explanation=msg,
                details={"account_status": account.account_status},
            ))
        else:
            checks.append(GatekeeperCheck(
                name="social_account_active",
                status=CheckStatus.PASSED,
                explanation="Social account is connected and active.",
            ))

        # Token expiration check (if token_expiry is tracked)
        if account.token_expiry:
            expiry_dt = account.token_expiry
            if expiry_dt.tzinfo is None:
                expiry_dt = expiry_dt.replace(tzinfo=timezone.utc)
            now_dt = datetime.now(timezone.utc)
            if expiry_dt < now_dt:
                msg = f"SocialAccount OAuth token expired at {account.token_expiry.isoformat()}."
                errors.append(msg)
                checks.append(GatekeeperCheck(
                    name="social_account_token_expiry",
                    status=CheckStatus.FAILED,
                    explanation=msg,
                ))
            else:
                checks.append(GatekeeperCheck(
                    name="social_account_token_expiry",
                    status=CheckStatus.PASSED,
                    explanation="OAuth token is within valid lifetime.",
                    details={"token_expiry": account.token_expiry.isoformat()},
                ))

        # Mock isolation check: Mock accounts permitted only in mock mode
        if account.is_mock and not getattr(settings, "PUBLISHING_MOCK_MODE", True):
            msg = (
                f"SocialAccount '{account.account_name}' is a mock account. "
                "Mock accounts are strictly prohibited when PUBLISHING_MOCK_MODE is disabled."
            )
            errors.append(msg)
            checks.append(GatekeeperCheck(
                name="mock_account_isolation",
                status=CheckStatus.FAILED,
                explanation=msg,
            ))
        else:
            checks.append(GatekeeperCheck(
                name="mock_account_isolation",
                status=CheckStatus.PASSED,
                explanation="Account mock flag is consistent with environment mock mode.",
                details={"is_mock": account.is_mock, "mock_mode": getattr(settings, "PUBLISHING_MOCK_MODE", True)},
            ))

        return account

    # ----------------------------------------------------------------------
    # 4. Platform-Specific Constraints
    # ----------------------------------------------------------------------

    def _check_platform_metadata(
        self,
        platform: str,
        metadata: PublishingMetadata,
        video_output: Optional[VideoOutput],
        scheduled_at: Optional[datetime],
        errors: List[str],
        warnings: List[str],
        checks: List[GatekeeperCheck],
    ) -> None:
        """Dispatches to platform-specific validation logic."""
        # Generic title and caption checks
        if not metadata.title.strip():
            msg = "Publication title cannot be empty."
            errors.append(msg)
            checks.append(GatekeeperCheck(
                name="metadata_title_present",
                status=CheckStatus.FAILED,
                explanation=msg,
            ))
        else:
            checks.append(GatekeeperCheck(
                name="metadata_title_present",
                status=CheckStatus.PASSED,
                explanation=f"Title verified: '{metadata.title[:40]}...'",
            ))

        # Scheduling check
        if scheduled_at:
            sched_dt = scheduled_at if scheduled_at.tzinfo else scheduled_at.replace(tzinfo=timezone.utc)
            now_dt = datetime.now(timezone.utc)
            if sched_dt <= now_dt:
                msg = f"Scheduled publication time ({sched_dt.isoformat()}) must be in the future."
                errors.append(msg)
                checks.append(GatekeeperCheck(
                    name="scheduling_future",
                    status=CheckStatus.FAILED,
                    explanation=msg,
                ))
            else:
                checks.append(GatekeeperCheck(
                    name="scheduling_future",
                    status=CheckStatus.PASSED,
                    explanation=f"Publication scheduled for {sched_dt.isoformat()}.",
                ))

        # Platform specific checks
        if platform == PublishingPlatform.YOUTUBE_SHORTS.value:
            self._validate_youtube(metadata, video_output, errors, warnings, checks)
        elif platform == PublishingPlatform.INSTAGRAM_REELS.value:
            self._validate_instagram(metadata, video_output, errors, warnings, checks)
        elif platform == PublishingPlatform.TIKTOK.value:
            self._validate_tiktok(metadata, video_output, errors, warnings, checks)
        else:
            warnings.append(f"No specialized platform validation defined for '{platform}'.")

    def _validate_youtube(
        self,
        metadata: PublishingMetadata,
        video_output: Optional[VideoOutput],
        errors: List[str],
        warnings: List[str],
        checks: List[GatekeeperCheck],
    ) -> None:
        """
        YouTube Shorts validation:
        - Title <= 100 characters (YouTube Data API v3 limit).
        - Description <= 5000 characters.
        - Privacy level: 'public', 'unlisted', 'private'.
        - Duration <= 60 seconds (standard YouTube Shorts vertical format).
        """
        if len(metadata.title) > 100:
            msg = f"YouTube Shorts title exceeds 100 characters ({len(metadata.title)} chars)."
            errors.append(msg)
            checks.append(GatekeeperCheck(
                name="youtube_title_length",
                status=CheckStatus.FAILED,
                explanation=msg,
            ))
        else:
            checks.append(GatekeeperCheck(
                name="youtube_title_length",
                status=CheckStatus.PASSED,
                explanation=f"YouTube title length valid ({len(metadata.title)}/100).",
            ))

        if len(metadata.caption) > 5000:
            msg = f"YouTube description exceeds 5000 characters ({len(metadata.caption)} chars)."
            errors.append(msg)
            checks.append(GatekeeperCheck(
                name="youtube_description_length",
                status=CheckStatus.FAILED,
                explanation=msg,
            ))
        else:
            checks.append(GatekeeperCheck(
                name="youtube_description_length",
                status=CheckStatus.PASSED,
                explanation=f"YouTube description length valid ({len(metadata.caption)}/5000).",
            ))

        valid_privacy = ("public", "unlisted", "private")
        if metadata.privacy_level.lower() not in valid_privacy:
            msg = f"Invalid YouTube privacy level '{metadata.privacy_level}'. Expected one of {valid_privacy}."
            errors.append(msg)
            checks.append(GatekeeperCheck(
                name="youtube_privacy_level",
                status=CheckStatus.FAILED,
                explanation=msg,
            ))
        else:
            checks.append(GatekeeperCheck(
                name="youtube_privacy_level",
                status=CheckStatus.PASSED,
                explanation=f"YouTube privacy level '{metadata.privacy_level}' is supported.",
            ))

        # Shorts format duration check
        if video_output and getattr(video_output, "duration_sec", 0.0) > 60.0:
            duration = video_output.duration_sec
            if duration > 180.0:
                msg = f"Video duration ({duration}s) exceeds YouTube Shorts maximum (180s)."
                errors.append(msg)
                checks.append(GatekeeperCheck(
                    name="youtube_shorts_duration",
                    status=CheckStatus.FAILED,
                    explanation=msg,
                ))
            else:
                warnings.append(
                    f"Video duration is {duration}s. Traditional YouTube Shorts are <= 60s (extended Shorts <= 180s)."
                )
                checks.append(GatekeeperCheck(
                    name="youtube_shorts_duration",
                    status=CheckStatus.WARNING,
                    explanation="Duration is between 60s and 180s. Fits extended Shorts specification.",
                ))

    def _validate_instagram(
        self,
        metadata: PublishingMetadata,
        video_output: Optional[VideoOutput],
        errors: List[str],
        warnings: List[str],
        checks: List[GatekeeperCheck],
    ) -> None:
        """
        Instagram Reels validation:
        - Caption <= 2200 characters (Meta Graph API limit).
        - Recommended aspect ratio 9:16 (1080x1920).
        - Recommended duration <= 90 seconds for Reels API.
        - Note: Meta Graph API requires Instagram Professional (Creator/Business) account.
        """
        if len(metadata.caption) > 2200:
            msg = f"Instagram Reel caption exceeds 2200 characters ({len(metadata.caption)} chars)."
            errors.append(msg)
            checks.append(GatekeeperCheck(
                name="instagram_caption_length",
                status=CheckStatus.FAILED,
                explanation=msg,
            ))
        else:
            checks.append(GatekeeperCheck(
                name="instagram_caption_length",
                status=CheckStatus.PASSED,
                explanation=f"Instagram caption length valid ({len(metadata.caption)}/2200).",
            ))

        if video_output:
            aspect = getattr(video_output, "aspect_ratio", "")
            if aspect and aspect != "9:16":
                warnings.append(f"Video aspect ratio is '{aspect}'. Instagram Reels strongly recommend '9:16'.")
                checks.append(GatekeeperCheck(
                    name="instagram_aspect_ratio",
                    status=CheckStatus.WARNING,
                    explanation=f"Aspect ratio '{aspect}' is non-standard for Reels.",
                ))
            duration = getattr(video_output, "duration_sec", 0.0)
            if duration > 90.0:
                warnings.append(f"Reel duration ({duration}s) exceeds 90s standard Reels API recommendation.")
                checks.append(GatekeeperCheck(
                    name="instagram_duration",
                    status=CheckStatus.WARNING,
                    explanation="Reel duration > 90s may be restricted by some Instagram API tiers.",
                ))

        checks.append(GatekeeperCheck(
            name="instagram_account_type_assumption",
            status=CheckStatus.PASSED,
            explanation="Requires Instagram Professional/Creator account connected to a Facebook Page in live mode.",
        ))

    def _validate_tiktok(
        self,
        metadata: PublishingMetadata,
        video_output: Optional[VideoOutput],
        errors: List[str],
        warnings: List[str],
        checks: List[GatekeeperCheck],
    ) -> None:
        """
        TikTok validation:
        - Caption <= 2200 characters (TikTok Direct Post API limit).
        - Publishing mode: 'video.publish' (Direct Post) vs 'video.upload' (Draft to creator inbox).
        - Privacy options: 'PUBLIC_TO_EVERYONE', 'MUTUAL_FOLLOW_FRIENDS', 'FOLLOWER_OF_CREATOR', 'SELF_ONLY'.
        """
        if len(metadata.caption) > 2200:
            msg = f"TikTok caption exceeds 2200 characters ({len(metadata.caption)} chars)."
            errors.append(msg)
            checks.append(GatekeeperCheck(
                name="tiktok_caption_length",
                status=CheckStatus.FAILED,
                explanation=msg,
            ))
        else:
            checks.append(GatekeeperCheck(
                name="tiktok_caption_length",
                status=CheckStatus.PASSED,
                explanation=f"TikTok caption length valid ({len(metadata.caption)}/2200).",
            ))

        # Check publishing mode
        opts = metadata.platform_options or {}
        post_mode = opts.get("tiktok_post_mode", "video.publish")
        valid_modes = ("video.publish", "video.upload")
        if post_mode not in valid_modes:
            msg = f"Invalid TikTok post mode '{post_mode}'. Supported modes: {valid_modes}."
            errors.append(msg)
            checks.append(GatekeeperCheck(
                name="tiktok_post_mode",
                status=CheckStatus.FAILED,
                explanation=msg,
            ))
        else:
            mode_desc = "Direct Post to feed" if post_mode == "video.publish" else "Draft upload to Creator Inbox"
            checks.append(GatekeeperCheck(
                name="tiktok_post_mode",
                status=CheckStatus.PASSED,
                explanation=f"TikTok mode '{post_mode}' verified ({mode_desc}).",
                details={"post_mode": post_mode},
            ))


# Default singleton instance
publishing_gatekeeper = PrePublishingGatekeeper()
