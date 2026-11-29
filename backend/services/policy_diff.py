"""
FootyFlow AI - Policy Change Detection & Diff Analysis Service
Detects changes between policy snapshots, analyzes added/modified/removed sections,
and computes importance levels for creators.
"""
import difflib
import re
from typing import Dict, Any, List


# Critical keywords that directly impact video monetization, strikes, and channel standing
CRITICAL_KEYWORDS = [
    r"\bmonetiz(ation|e|ed|ing)\b",
    r"\breused content\b",
    r"\brepetitious\b",
    r"\bcopyright strike\b",
    r"\btermination\b",
    r"\bsuspended\b",
    r"\binfringement\b",
    r"\bdemoneti(z|s)\b",
    r"\bcreator rewards\b",
    r"\beligibility\b",
]

HIGH_KEYWORDS = [
    r"\baltered\b",
    r"\bsynthetic\b",
    r"\bartificial intelligence\b",
    r"\baigc\b",
    r"\bdisclosure\b",
    r"\bfair use\b",
    r"\bwatermark\b",
    r"\bcommercial music\b",
    r"\bminimum duration\b",
    r"\bcommunity guidelines\b",
]

MEDIUM_KEYWORDS = [
    r"\brecommendation\b",
    r"\bfor you\b",
    r"\bshorts\b",
    r"\breels\b",
    r"\bengagement bait\b",
    r"\blooping\b",
    r"\bstatic\b",
]


class PolicyDiffAnalyzer:
    """
    Analyzes differences between two text versions of an official policy.
    """

    @staticmethod
    def split_paragraphs(text: str) -> List[str]:
        """Splits text into trimmed paragraphs."""
        return [p.strip() for p in text.split("\n\n") if p.strip()]

    def analyze_diff(self, old_text: str, new_text: str) -> Dict[str, Any]:
        """
        Performs detailed semantic and paragraph-level diffing.
        Identifies added, removed, and modified sections, and calculates importance.
        """
        old_paras = self.split_paragraphs(old_text)
        new_paras = self.split_paragraphs(new_text)

        matcher = difflib.SequenceMatcher(None, old_paras, new_paras)
        added_sections: List[str] = []
        removed_sections: List[str] = []
        modified_sections: List[Dict[str, Any]] = []

        for tag, i1, i2, j1, j2 in matcher.get_opcodes():
            if tag == "insert":
                for item in new_paras[j1:j2]:
                    added_sections.append(item)
            elif tag == "delete":
                for item in old_paras[i1:i2]:
                    removed_sections.append(item)
            elif tag == "replace":
                old_chunk = " ".join(old_paras[i1:i2])
                new_chunk = " ".join(new_paras[j1:j2])
                modified_sections.append({
                    "previous": old_chunk,
                    "updated": new_chunk,
                })

        # Calculate importance level
        all_changed_text = " ".join(
            added_sections
            + removed_sections
            + [m["updated"] for m in modified_sections]
        )

        importance_level = self.evaluate_importance(all_changed_text)

        # Build readable human summary
        total_changes = len(added_sections) + len(removed_sections) + len(modified_sections)
        summary_parts = []
        if added_sections:
            summary_parts.append(f"{len(added_sections)} new section(s) added")
        if modified_sections:
            summary_parts.append(f"{len(modified_sections)} section(s) revised")
        if removed_sections:
            summary_parts.append(f"{len(removed_sections)} section(s) removed (flagged for verification)")

        diff_summary = ", ".join(summary_parts) if summary_parts else "No significant textual changes detected."

        # Flag ambiguous changes: If sections were removed, always flag for human verification
        verification_status = "flagged_for_manual_review" if removed_sections else "pending"

        return {
            "has_changes": total_changes > 0,
            "diff_summary": diff_summary,
            "added_sections": added_sections,
            "removed_sections": removed_sections,
            "modified_sections": modified_sections,
            "importance_level": importance_level,
            "verification_status": verification_status,
        }

    def evaluate_importance(self, text: str) -> str:
        """
        Determines the importance level ('critical', 'high', 'medium', 'low')
        based on domain keywords affecting creators.
        """
        lower = text.lower()

        for pattern in CRITICAL_KEYWORDS:
            if re.search(pattern, lower):
                return "critical"

        for pattern in HIGH_KEYWORDS:
            if re.search(pattern, lower):
                return "high"

        for pattern in MEDIUM_KEYWORDS:
            if re.search(pattern, lower):
                return "medium"

        return "low"


policy_diff_analyzer = PolicyDiffAnalyzer()
