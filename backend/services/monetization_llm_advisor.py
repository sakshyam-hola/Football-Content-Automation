"""
FootyFlow AI - Monetization LLM Advisor (Phase 7 – Stage 2)
Integrates local Ollama LLM (GPT-OSS 120B) to generate plain-language creator explanations,
risk summaries, and actionable remediation steps from deterministic analysis findings.

CRITICAL ARCHITECTURAL SAFEGUARDS:
1. Deterministic checks remain completely independent of the LLM.
2. The LLM can NEVER invent licenses, policy rules, or copyright claims.
3. If Ollama is offline or returns an error, deterministic findings remain 100% intact.
4. LLM failure never changes the risk score or overall risk level.
5. All LLM outputs are explicitly flagged as 'is_ai_generated: True'.
"""

import logging
from typing import List, Dict, Any, Optional
import httpx

from backend.config import settings
from backend.services.ollama_service import ollama_service

logger = logging.getLogger("FootyFlow.MonetizationLLMAdvisor")


class MonetizationLLMAdvisor:
    """
    Synthesizes deterministic findings into creator-friendly guidance using local Ollama LLM.
    """

    async def generate_explanation(
        self,
        video_title: str,
        overall_risk: str,
        findings: List[Dict[str, Any]],
        platform: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Generates an advisory explanation and suggested creator actions.
        Falls back safely if Ollama is unavailable or fails.
        """
        # Default deterministic fallback explanation
        fallback_summary = self._generate_heuristic_summary(video_title, overall_risk, findings, platform)

        # Check if Ollama is reachable
        try:
            status = await ollama_service.check_status()
            if not status.get("available") or status.get("status") != "online":
                return fallback_summary
        except Exception as exc:
            logger.debug("Ollama status check skipped: %s", exc)
            return fallback_summary

        # Build prompt from verified evidence only (grounding LLM)
        evidence_summary = []
        for f in findings:
            sev = f.get("severity", "info").upper()
            desc = f.get("description", "")
            rec = f.get("recommendation")
            line = f"- [{sev}] {desc}"
            if rec:
                line += f" -> Recommendation: {rec}"
            evidence_summary.append(line)

        evidence_text = "\n".join(evidence_summary[:15]) if evidence_summary else "No severe risk findings."

        prompt = (
            f"You are the Monetization Guardian advisor for FootyFlow AI football short-form videos.\n"
            f"Video Title: {video_title}\n"
            f"Risk Level: {overall_risk.upper()}\n"
            f"Target Platform: {platform or 'All Platforms'}\n\n"
            f"VERIFIED DETERMINISTIC FINDINGS (Do NOT contradict or invent new policies):\n"
            f"{evidence_text}\n\n"
            f"Provide a brief (3-4 sentences) creator-friendly summary explaining the key monetization considerations "
            f"and 2 clear action items for the creator to safely monetize this video.\n"
            f"Response format:\n"
            f"Summary: <explanation>\n"
            f"Action Items:\n"
            f"1. <action 1>\n"
            f"2. <action 2>"
        )

        try:
            async with httpx.AsyncClient(timeout=8.0) as client:
                res = await client.post(
                    f"{ollama_service.base_url}/api/generate",
                    json={
                        "model": settings.OLLAMA_MODEL,
                        "prompt": prompt,
                        "stream": False,
                        "options": {"temperature": 0.3}
                    }
                )
                if res.status_code == 200:
                    data = res.json()
                    response_text = data.get("response", "").strip()
                    if response_text:
                        return {
                            "summary": response_text,
                            "is_ai_generated": True,
                            "model_used": settings.OLLAMA_MODEL,
                            "status": "success"
                        }
        except Exception as exc:
            logger.warning("Ollama LLM advice generation failed (%s). Retaining heuristic summary.", exc)

        return fallback_summary

    def _generate_heuristic_summary(
        self,
        video_title: str,
        overall_risk: str,
        findings: List[Dict[str, Any]],
        platform: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Deterministic, offline-safe explanation generator based strictly on findings.
        """
        critical_count = sum(1 for f in findings if f.get("severity") == "critical")
        high_count = sum(1 for f in findings if f.get("severity") == "high")
        medium_count = sum(1 for f in findings if f.get("severity") == "medium")

        target = f"for {platform.capitalize()}" if platform else "across target platforms"

        if critical_count > 0:
            summary = (
                f"Critical monetization blocker(s) detected {target} on '{video_title}'. "
                "Copyrighted football broadcast footage or flagged unlicensed assets were identified. "
                "Publishing without replacing these assets will trigger immediate content strikes."
            )
        elif high_count > 0:
            summary = (
                f"High monetization risk detected {target} on '{video_title}'. "
                "Potential unverified third-party assets, uncredited CC-BY media, or exact script repetition "
                "were flagged by deterministic policy checks."
            )
        elif medium_count > 0:
            summary = (
                f"Editorial review recommended {target} on '{video_title}'. "
                "Minor script brevity, transfer rumour speculation, or required platform AI disclosure "
                "toggles should be checked before publication."
            )
        else:
            summary = (
                f"Clean evaluation {target} on '{video_title}'. "
                "All assets show verified licenses or synthetic origin, original narration was confirmed, "
                "and no platform copyright markers were triggered."
            )

        recommendations = [
            f.get("recommendation") for f in findings
            if f.get("recommendation")
        ][:3]

        return {
            "summary": summary,
            "is_ai_generated": False,
            "model_used": "deterministic_heuristic",
            "status": "heuristic_fallback",
            "action_items": recommendations
        }


monetization_llm_advisor = MonetizationLLMAdvisor()
