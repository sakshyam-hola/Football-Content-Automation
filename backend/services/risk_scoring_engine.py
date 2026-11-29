"""
FootyFlow AI - Risk Scoring Engine (Phase 7 – Stage 2)
Combines deterministic findings across originality, reused content, copyright,
AI disclosures, fact verification, and platform policies into an overall risk assessment.

APPROVED RISK CATEGORIES:
- 'blocked': Critical copyright or platform violations detected (immediate publication blocker)
- 'high_risk': Substantial strike or demonetization risks (e.g. unverified third-party footage)
- 'needs_review': Minor policy warnings, unverified rumours, or missing platform disclosures
- 'low_risk': All assets verified, original narration, no policy markers detected
- 'incomplete': Essential evidence (script, audio, or scenes) is missing

CRITICAL RULES:
1. Critical findings must NEVER be averaged away by low-risk or positive indicators.
2. Informational findings (INFO) contribute 0 to the risk score.
3. Missing essential evidence results in 'incomplete' status.
4. Platform assessments remain strictly separated.
5. All risk classification reasons are preserved in the output.
"""

from typing import List, Dict, Any, Optional
from enum import Enum


class RiskCategory(str, Enum):
    LOW_RISK = "low_risk"
    NEEDS_REVIEW = "needs_review"
    HIGH_RISK = "high_risk"
    BLOCKED = "blocked"
    INCOMPLETE = "incomplete"


# Configurable weights for finding severities
DEFAULT_SEVERITY_WEIGHTS: Dict[str, int] = {
    "critical": 50,
    "high": 25,
    "medium": 10,
    "low": 3,
    "info": 0,
}

# Configurable score thresholds for categorization
DEFAULT_RISK_THRESHOLDS: Dict[str, int] = {
    "blocked_threshold": 50,
    "high_risk_threshold": 25,
    "needs_review_threshold": 10,
}


class RiskScoringEngine:
    """
    Deterministic scoring and risk classification engine.
    """

    def __init__(
        self,
        weights: Optional[Dict[str, int]] = None,
        thresholds: Optional[Dict[str, int]] = None
    ):
        self.weights = weights or DEFAULT_SEVERITY_WEIGHTS
        self.thresholds = thresholds or DEFAULT_RISK_THRESHOLDS

    def score_findings(
        self,
        findings: List[Dict[str, Any]],
        is_missing_essential_evidence: bool = False
    ) -> Dict[str, Any]:
        """
        Calculates a risk score (0-100) and assigns an approved RiskCategory
        based on a list of findings.

        Enforces non-averaging: a single CRITICAL immediately escalates to 'blocked',
        and a single HIGH immediately escalates to at least 'high_risk'.
        """
        if is_missing_essential_evidence:
            return {
                "risk_score": 0,
                "risk_category": RiskCategory.INCOMPLETE.value,
                "severity_counts": {"critical": 0, "high": 0, "medium": 0, "low": 0, "info": 0},
                "escalation_reasons": ["Essential video assets or script metadata are missing."],
                "disclaimer": "Assessment is incomplete. Low risk cannot be inferred."
            }

        severity_counts = {
            "critical": 0,
            "high": 0,
            "medium": 0,
            "low": 0,
            "info": 0,
        }
        total_score = 0
        escalation_reasons: List[str] = []

        for f in findings:
            sev = (f.get("severity") or "info").lower()
            if sev in severity_counts:
                severity_counts[sev] += 1
                total_score += self.weights.get(sev, 0)

        # Cap score at 100
        score = min(100, total_score)

        # -------------------------------------------------------------
        # Non-Averaging Escalation Logic
        # -------------------------------------------------------------
        if severity_counts["critical"] > 0:
            category = RiskCategory.BLOCKED.value
            escalation_reasons.append(
                f"Blocked: Detected {severity_counts['critical']} CRITICAL finding(s) (e.g. copyrighted broadcast footage or flagged assets)."
            )
        elif severity_counts["high"] > 0 or score >= self.thresholds["high_risk_threshold"]:
            category = RiskCategory.HIGH_RISK.value
            escalation_reasons.append(
                f"High Risk: Detected {severity_counts['high']} HIGH severity finding(s) or aggregate score {score} >= {self.thresholds['high_risk_threshold']}."
            )
        elif severity_counts["medium"] > 0 or score >= self.thresholds["needs_review_threshold"]:
            category = RiskCategory.NEEDS_REVIEW.value
            escalation_reasons.append(
                f"Needs Review: Detected {severity_counts['medium']} MEDIUM severity finding(s) or aggregate score {score} >= {self.thresholds['needs_review_threshold']}."
            )
        else:
            category = RiskCategory.LOW_RISK.value
            escalation_reasons.append(
                "Low Risk: No critical, high, or medium policy risks identified."
            )

        return {
            "risk_score": score,
            "risk_category": category,
            "severity_counts": severity_counts,
            "escalation_reasons": escalation_reasons,
            "disclaimer": "A low-risk score is an automated advisory assessment and does not constitute guaranteed monetization clearance or human editorial approval."
        }

    def combine_platform_assessments(
        self,
        platform_findings: Dict[str, List[Dict[str, Any]]],
        general_findings: List[Dict[str, Any]],
        is_missing_essential_evidence: bool = False
    ) -> Dict[str, Any]:
        """
        Produces both per-platform risk results and an overall multi-platform summary.
        """
        platform_results: Dict[str, Dict[str, Any]] = {}
        all_findings = list(general_findings)

        for plat, findings in platform_findings.items():
            combined_plat_findings = general_findings + findings
            platform_results[plat] = self.score_findings(
                combined_plat_findings,
                is_missing_essential_evidence=is_missing_essential_evidence
            )
            all_findings.extend(findings)

        overall = self.score_findings(
            all_findings,
            is_missing_essential_evidence=is_missing_essential_evidence
        )

        return {
            "overall": overall,
            "platforms": platform_results
        }


risk_scoring_engine = RiskScoringEngine()
