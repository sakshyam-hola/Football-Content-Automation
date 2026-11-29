"""
FootyFlow AI - Monetization Guardian Agent (Phase 7 - Operational)
Coordinates comprehensive multi-platform monetization intelligence for football short-form videos.

Orchestrates:
1. OriginalityAnalyzer (creative depth, tactical commentary, bespoke graphics)
2. ReusedContentAnalyzer (narration duplication, footage repetition, branding exemptions)
3. CopyrightRiskAnalyzer (provenance, broadcast footage screening, CC-BY credit)
4. AIContentAnalyzer (synthetic voice & graphics, deepfake likeness, platform disclosures)
5. PlatformPolicyEvaluator (YouTube, Instagram, TikTok independent isolation & freshness)
6. FootballFactChecker (Phase 3 fact verification & transfer rumour integrity)
7. RiskScoringEngine (deterministic non-averaging risk scoring)
8. MonetizationLLMAdvisor (local GPT-OSS 120B explanation with offline fallback)
"""

import asyncio
import logging
from datetime import datetime, timezone
from typing import Dict, Any, Optional, List
from sqlalchemy.orm import Session

from backend.agents.base_agent import BaseAgent, AgentStatus, AgentExecutionResult
from backend.database import SessionLocal
from backend.models.video import VideoProject
from backend.models.policy import PolicySource
from backend.models.monetization import (
    MonetizationAssessment,
    PlatformAssessment,
    MonetizationFinding,
    ExecutionStatus,
    OverallRiskStatus,
    ReviewStatus,
    FindingSeverity,
    map_risk_category_to_status,
)
from backend.services.originality_analyzer import originality_analyzer
from backend.services.reused_content_analyzer import reused_content_analyzer
from backend.services.copyright_risk_analyzer import copyright_risk_analyzer
from backend.services.ai_content_analyzer import ai_content_analyzer
from backend.services.platform_policy_evaluator import platform_policy_evaluator
from backend.services.football_fact_checker import football_fact_checker
from backend.services.risk_scoring_engine import risk_scoring_engine, RiskCategory
from backend.services.monetization_llm_advisor import monetization_llm_advisor
from backend.services.monetization_queue import (
    monetization_worker_queue,
    MonetizationQueueFullException,
)

logger = logging.getLogger("FootyFlow.MonetizationAgent")


class MonetizationGuardianAgent(BaseAgent):
    """
    Operational agent coordinating monetization risk screening, platform policy evaluation,
    and background worker assessment execution.
    """

    def __init__(self):
        super().__init__(
            agent_id="monetization_guardian",
            name="monetization_guardian_agent",
            display_name="Monetization Guardian Agent",
            description=(
                "Evaluates completed football short-form videos for originality, reused-content, "
                "copyright, platform policies, AI disclosure requirements, and factual accuracy "
                "before entering the publishing pipeline."
            ),
            capabilities=[
                "Originality & creative depth analysis (tactical commentary & bespoke graphics)",
                "Reused & mass-produced content detection with branding exemption",
                "Copyright & football broadcast footage screening (Content ID prevention)",
                "Platform-specific policy isolation (YouTube Shorts, Instagram Reels, TikTok)",
                "AI voiceover & synthetic likeness disclosure auditing",
                "Football fact-checking & transfer rumour verification (Phase 3 integration)",
                "Deterministic non-averaging risk scoring (low_risk, needs_review, high_risk, blocked, incomplete)",
                "Local Ollama (GPT-OSS 120B) advisory summary with offline heuristic fallback",
                "Bounded asynchronous worker queue with restart recovery",
            ],
            is_placeholder=False,  # Operational in Phase 7
        )
        self.status = AgentStatus.READY

        # Injected service references
        self.originality_analyzer = originality_analyzer
        self.reused_content_analyzer = reused_content_analyzer
        self.copyright_risk_analyzer = copyright_risk_analyzer
        self.ai_content_analyzer = ai_content_analyzer
        self.platform_policy_evaluator = platform_policy_evaluator
        self.football_fact_checker = football_fact_checker
        self.risk_scoring_engine = risk_scoring_engine
        self.monetization_llm_advisor = monetization_llm_advisor
        self.worker_queue = monetization_worker_queue

    def get_default_config(self) -> Dict[str, Any]:
        return {
            "supported_platforms": ["youtube", "instagram", "tiktok"],
            "max_concurrent_workers": self.worker_queue.max_workers,
            "max_queue_size": self.worker_queue.max_queue_size,
            "strict_broadcast_rights": True,
            "require_editorial_human_review": True,
        }

    def enqueue_assessment(self, project_id: int, db: Session) -> MonetizationAssessment:
        """
        Creates a 'queued' assessment record and submits it to the bounded worker queue.
        Enforces strict queue-first reservation to prevent orphaned database records.
        Raises MonetizationQueueFullException if queue capacity is exceeded.
        """
        # Validate that VideoProject exists
        project = db.get(VideoProject, project_id)
        if not project:
            raise ValueError(f"VideoProject #{project_id} not found.")

        # 1. Atomically reserve pending queue permit first BEFORE writing DB record
        self.worker_queue.reserve_permit()

        assessment = None
        try:
            # 2. Persist assessment record in QUEUED state
            assessment = MonetizationAssessment(
                video_project_id=project_id,
                execution_status=ExecutionStatus.QUEUED,
                overall_risk=OverallRiskStatus.INCOMPLETE,
                review_status=ReviewStatus.PENDING,
                risk_score=0,
            )
            db.add(assessment)
            db.commit()
            db.refresh(assessment)

            logger.info(
                "Created assessment #%d in queued state for VideoProject #%d.",
                assessment.id,
                project_id,
            )

            # 3. Submit to executor with permit already acquired
            self.worker_queue.submit_assessment(
                assessment_id=assessment.id,
                project_id=project_id,
                worker_fn=self.process_assessment,
                permit_already_acquired=True,
            )
            return assessment

        except Exception as exc:
            # Release the reserved permit if anything fails before successful submission
            self.worker_queue.release_reserved_permit()
            # Clean up partially persisted assessment record if it exists
            if assessment and assessment.id:
                try:
                    db.delete(assessment)
                    db.commit()
                except Exception as rollback_exc:
                    db.rollback()
                    logger.error(
                        "Failed to delete aborted assessment #%d: %s",
                        assessment.id,
                        rollback_exc,
                    )
            logger.warning(
                "Failed to enqueue assessment for project #%d: %s. Queue permit rolled back.",
                project_id,
                exc,
            )
            raise exc

    def process_assessment(
        self,
        assessment_id: int,
        project_id: int,
        db: Session,
    ) -> MonetizationAssessment:
        """
        Executes end-to-end monetization screening across all platforms.
        Ensures strict database transaction safety and error boundary preservation.
        """
        assessment = db.get(MonetizationAssessment, assessment_id)
        if not assessment:
            raise ValueError(f"MonetizationAssessment #{assessment_id} not found in database.")

        # Transition to RUNNING
        assessment.execution_status = ExecutionStatus.RUNNING
        db.commit()
        logger.info("Assessment #%d transitioned to RUNNING.", assessment_id)

        try:
            project = db.get(VideoProject, project_id)
            if not project:
                assessment.execution_status = ExecutionStatus.FAILED
                db.commit()
                raise ValueError(f"VideoProject #{project_id} not found during worker execution.")

            # Check if essential project information exists
            is_incomplete = not bool(project.script_id and project.scenes)

            # ---------------------------------------------------------
            # 1. Run Core Analyzers
            # ---------------------------------------------------------
            orig_result = self.originality_analyzer.analyze(project, session=db)
            reused_result = self.reused_content_analyzer.analyze(db, project)
            copyright_result = self.copyright_risk_analyzer.analyze(db, project)
            ai_result = self.ai_content_analyzer.analyze(db, project)
            fact_result = self.football_fact_checker.audit_project_facts(db, project)
            platform_policies = self.platform_policy_evaluator.evaluate_all(db, project)

            general_findings = (
                orig_result.get("findings", []) +
                reused_result.get("findings", []) +
                copyright_result.get("findings", []) +
                ai_result.get("findings", []) +
                fact_result.get("findings", [])
            )

            # Gather valid IDs belonging to this project for foreign key sanitization
            valid_visual_ids = {scene.asset_id for scene in (project.scenes or []) if scene.asset_id}
            valid_audio_id = project.audio_asset_id
            valid_script_id = project.script_id
            valid_policy_ids = {p[0] for p in db.query(PolicySource.id).all()}

            # ---------------------------------------------------------
            # 2. Persist Platform Assessments and Findings
            # ---------------------------------------------------------
            for platform_name in ["youtube", "instagram", "tiktok"]:
                plat_policy_findings = platform_policies.get(platform_name, [])
                all_plat_findings = general_findings + plat_policy_findings

                platform_assessment = PlatformAssessment(
                    assessment_id=assessment.id,
                    platform=platform_name,
                    execution_status=ExecutionStatus.RUNNING,
                )
                db.add(platform_assessment)
                db.flush()  # Allocate platform_assessment.id

                for f in all_plat_findings:
                    sev_str = (f.get("severity") or "info").lower()
                    try:
                        severity_enum = FindingSeverity(sev_str)
                    except ValueError:
                        severity_enum = FindingSeverity.INFO

                    # Foreign-key field validation & sanitization
                    va_id = f.get("visual_asset_id")
                    if va_id is not None:
                        try:
                            va_id = int(va_id)
                            if va_id not in valid_visual_ids:
                                va_id = None
                        except (ValueError, TypeError):
                            va_id = None

                    aud_id = f.get("audio_asset_id")
                    if aud_id is not None:
                        try:
                            aud_id = int(aud_id)
                            if aud_id != valid_audio_id:
                                aud_id = None
                        except (ValueError, TypeError):
                            aud_id = None

                    sc_id = f.get("script_id")
                    if sc_id is not None:
                        try:
                            sc_id = int(sc_id)
                            if sc_id != valid_script_id:
                                sc_id = None
                        except (ValueError, TypeError):
                            sc_id = None

                    pol_id = f.get("policy_source_id")
                    if pol_id is not None:
                        try:
                            pol_id = int(pol_id)
                            if pol_id not in valid_policy_ids:
                                pol_id = None
                        except (ValueError, TypeError):
                            pol_id = None

                    finding_record = MonetizationFinding(
                        platform_assessment_id=platform_assessment.id,
                        severity=severity_enum,
                        description=f.get("description", ""),
                        location=f.get("location"),
                        visual_asset_id=va_id,
                        audio_asset_id=aud_id,
                        script_id=sc_id,
                        policy_source_id=pol_id,
                        resolved=False,
                    )
                    db.add(finding_record)

                platform_assessment.execution_status = ExecutionStatus.COMPLETED

            # ---------------------------------------------------------
            # 3. Overall Deterministic Risk Scoring
            # ---------------------------------------------------------
            scored = self.risk_scoring_engine.combine_platform_assessments(
                platform_findings=platform_policies,
                general_findings=general_findings,
                is_missing_essential_evidence=is_incomplete,
            )

            overall_data = scored.get("overall", {})
            score_val = overall_data.get("risk_score", 0)
            category_val = overall_data.get("risk_category", "needs_review")

            assessment.risk_score = int(score_val)

            # Map deterministic risk category to approved OverallRiskStatus
            assessment.overall_risk = map_risk_category_to_status(category_val)

            # Human review status remains strictly PENDING - agent cannot approve videos
            assessment.review_status = ReviewStatus.PENDING

            # ---------------------------------------------------------
            # 4. LLM Advisory Explanation (Non-Blocking Safeguard)
            # ---------------------------------------------------------
            try:
                # Synchronous-safe LLM invocation
                try:
                    loop = asyncio.get_event_loop()
                except RuntimeError:
                    loop = asyncio.new_event_loop()
                    asyncio.set_event_loop(loop)

                if loop.is_running():
                    advice = self.monetization_llm_advisor._generate_heuristic_summary(
                        video_title=project.title,
                        overall_risk=category_val,
                        findings=general_findings,
                    )
                else:
                    advice = loop.run_until_complete(
                        self.monetization_llm_advisor.generate_explanation(
                            video_title=project.title,
                            overall_risk=category_val,
                            findings=general_findings,
                        )
                    )
            except Exception as llm_exc:
                logger.warning(
                    "LLM advisory generation failed for assessment #%d: %s. Using heuristic summary.",
                    assessment.id,
                    llm_exc,
                )
                advice = self.monetization_llm_advisor._generate_heuristic_summary(
                    video_title=project.title,
                    overall_risk=category_val,
                    findings=general_findings,
                )

            # ---------------------------------------------------------
            # 5. Complete Assessment
            # ---------------------------------------------------------
            assessment.execution_status = ExecutionStatus.COMPLETED
            db.commit()
            db.refresh(assessment)

            logger.info(
                "Assessment #%d completed successfully (score: %d, risk: %s).",
                assessment.id,
                assessment.risk_score,
                assessment.overall_risk.value,
            )
            return assessment

        except Exception as exc:
            db.rollback()
            logger.error(
                "Execution error during assessment #%d: %s",
                assessment_id,
                exc,
                exc_info=True,
            )
            # Persist failed state cleanly in an isolated update
            try:
                failed_assessment = db.get(MonetizationAssessment, assessment_id)
                if failed_assessment:
                    failed_assessment.execution_status = ExecutionStatus.FAILED
                    db.commit()
            except Exception as persist_exc:
                logger.error(
                    "Failed to persist failure status for assessment #%d: %s",
                    assessment_id,
                    persist_exc,
                )
            raise exc

    def execute(self, payload: Dict[str, Any]) -> AgentExecutionResult:
        """
        BaseAgent standard execution interface for the Monetization Guardian.
        Supports 'assess' (sync or async) and 'status' actions.
        """
        action = payload.get("action", "assess")
        project_id = payload.get("project_id")
        async_mode = payload.get("async_mode", False)

        if action == "status":
            queue_status = self.worker_queue.get_status()
            return AgentExecutionResult(
                agent_id=self.agent_id,
                status=AgentStatus.READY,
                message="Monetization Guardian worker queue telemetry retrieved.",
                data=queue_status,
            )

        if action == "assess":
            if not project_id:
                return AgentExecutionResult(
                    agent_id=self.agent_id,
                    status=AgentStatus.ERROR,
                    message="Parameter 'project_id' is required for assessment.",
                    data={},
                )

            db = SessionLocal()
            try:
                if async_mode:
                    assessment = self.enqueue_assessment(project_id=project_id, db=db)
                    return AgentExecutionResult(
                        agent_id=self.agent_id,
                        status=AgentStatus.RUNNING,
                        message=f"Monetization assessment #{assessment.id} enqueued for background processing.",
                        data={
                            "assessment_id": assessment.id,
                            "video_project_id": project_id,
                            "execution_status": assessment.execution_status.value,
                        },
                    )
                else:
                    # Synchronous execution
                    assessment = MonetizationAssessment(
                        video_project_id=project_id,
                        execution_status=ExecutionStatus.QUEUED,
                        overall_risk=OverallRiskStatus.UNKNOWN,
                        review_status=ReviewStatus.PENDING,
                        risk_score=0,
                    )
                    db.add(assessment)
                    db.commit()
                    db.refresh(assessment)

                    completed = self.process_assessment(
                        assessment_id=assessment.id,
                        project_id=project_id,
                        db=db,
                    )
                    return AgentExecutionResult(
                        agent_id=self.agent_id,
                        status=AgentStatus.READY,
                        message=f"Monetization assessment #{completed.id} completed synchronously.",
                        data={
                            "assessment_id": completed.id,
                            "video_project_id": project_id,
                            "execution_status": completed.execution_status.value,
                            "overall_risk": completed.overall_risk.value,
                            "risk_score": completed.risk_score,
                            "review_status": completed.review_status.value,
                        },
                    )
            except MonetizationQueueFullException as qf_exc:
                return AgentExecutionResult(
                    agent_id=self.agent_id,
                    status=AgentStatus.ERROR,
                    message=qf_exc.message,
                    data=qf_exc.to_dict(),
                )
            except Exception as exc:
                return AgentExecutionResult(
                    agent_id=self.agent_id,
                    status=AgentStatus.ERROR,
                    message=f"Monetization assessment failed: {str(exc)}",
                    data={"error": str(exc)},
                )
            finally:
                db.close()

        return AgentExecutionResult(
            agent_id=self.agent_id,
            status=AgentStatus.ERROR,
            message=f"Unknown action '{action}' requested.",
            data={},
        )


monetization_guardian_agent = MonetizationGuardianAgent()
