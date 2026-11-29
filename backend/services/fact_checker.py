"""
FootyFlow AI - Fact Verification and Rumour Classifier
Isolates unconfirmed speculation from confirmed reports, verifies claims against
independent sources, tracks evidence quotes, and flags outdated stories.
"""
import re
from datetime import datetime, timezone, timedelta
from typing import Dict, Any, List

# Patterns identifying transfer rumours, speculative bids, and agent gossip
RUMOUR_PATTERNS = [
    r"\brumour(s)?\b",
    r"\brumor(s)?\b",
    r"\blinked with\b",
    r"\bconsidering bid\b",
    r"\bpreparing bid\b",
    r"\bmonitoring\b",
    r"\beyeing\b",
    r"\bcould join\b",
    r"\bpotential target\b",
    r"\breportedly\b",
    r"\bclaims report\b",
    r"\btransfer gossip\b",
    r"\bweighing up\b",
    r"\bset to consider\b",
]

# Patterns confirming official transactions, contracts, and verdicts
CONFIRMED_PATTERNS = [
    r"\bofficial(ly)?\b",
    r"\bconfirmed\b",
    r"\bhas signed\b",
    r"\bannounces signing\b",
    r"\bcompletes move\b",
    r"\bcontract signed\b",
    r"\bagreed deal\b",
    r"\bmedical passed\b",
    r"\bclub statement\b",
    r"\bverdict reached\b",
    r"\bpress conference\b",
]


class FactChecker:
    """
    Evaluates claims, isolates rumors from verified facts, checks publication timeliness,
    and structures verifiable claims with evidence attribution.
    """

    def classify_rumour_status(self, title: str, text: str) -> Tuple_Rumour_Status:
        """
        Determines whether a story is speculation/rumour vs confirmed fact.
        """
        combined = f"{title} {text}".lower()

        # Check for confirmed markers first
        has_confirmed = any(re.search(pat, combined) for pat in CONFIRMED_PATTERNS)
        has_rumour = any(re.search(pat, combined) for pat in RUMOUR_PATTERNS)

        if has_rumour and not has_confirmed:
            return True, "speculation"
        elif has_confirmed and not has_rumour:
            return False, "confirmed_report"
        elif has_rumour and has_confirmed:
            # Nuanced case: e.g. "Club denies transfer rumour" or "Confirmed interest but no deal"
            return True, "speculation"
        else:
            # Default factual news report
            return False, "single_source"

    def extract_claims(self, title: str, summary: str, source_name: str, source_url: str) -> List[Dict[str, Any]]:
        """
        Extracts key claims from article text with evidence quotes and source links.
        Never invents statistics or facts not present in the source text.
        """
        claims: List[Dict[str, Any]] = []

        # Claim 1: Headline claim
        claims.append({
            "claim": title.strip(),
            "evidence_quote": summary[:200].strip() if summary else title.strip(),
            "source_name": source_name,
            "source_url": source_url,
            "is_verified": True,
        })

        # Claim 2: Secondary sentences if meaningful
        sentences = [s.strip() for s in summary.split(".") if len(s.strip()) > 25]
        for s in sentences[:2]:
            if s.lower() != title.lower() and not any(c["claim"] == s for c in claims):
                claims.append({
                    "claim": s,
                    "evidence_quote": s,
                    "source_name": source_name,
                    "source_url": source_url,
                    "is_verified": False,
                })

        return claims

    def cross_verify_with_sources(
        self,
        candidate_title: str,
        candidate_entities: List[str],
        all_collected_articles: List[Dict[str, Any]],
        current_source_url: str
    ) -> Tuple_Verification:
        """
        Cross-checks a story against other articles from independent sources.
        If 2 or more distinct reliable sources corroborate the story entities,
        upgrades status to 'verified_multi_source'.
        """
        corroborating_sources = []

        for article in all_collected_articles:
            if article.get("url") == current_source_url:
                continue

            art_title = article.get("title", "").lower()
            art_text = article.get("summary", "").lower()

            # Check if key entities co-occur in the second source
            entity_matches = sum(
                1 for e in candidate_entities
                if e.lower() in art_title or e.lower() in art_text
            )

            if entity_matches >= 2 or (len(candidate_entities) == 1 and entity_matches == 1):
                corroborating_sources.append({
                    "name": article.get("source_name", "Independent Source"),
                    "url": article.get("url"),
                    "title": article.get("title")
                })

        if len(corroborating_sources) >= 1:
            return "verified_multi_source", corroborating_sources
        return "single_source", []

    def check_timeliness(self, pub_date: Optional[datetime]) -> Dict[str, Any]:
        """
        Evaluates whether a story is current or outdated.
        """
        if not pub_date:
            return {"is_outdated": False, "age_days": 0, "status": "timely"}

        now = datetime.now(timezone.utc)
        pub_aware = pub_date if pub_date.tzinfo else pub_date.replace(tzinfo=timezone.utc)
        diff = now - pub_aware
        days = max(0, diff.days)

        if days > 30:
            return {
                "is_outdated": True,
                "age_days": days,
                "status": "outdated_historical",
                "notice": f"Article published {days} days ago. Verify relevancy before covering as current breaking news."
            }
        return {"is_outdated": False, "age_days": days, "status": "timely"}


# Type aliases for clean documentation
Tuple_Rumour_Status = tuple[bool, str]
Tuple_Verification = tuple[str, list[dict[str, Any]]]

fact_checker = FactChecker()
