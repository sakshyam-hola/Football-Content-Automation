"""
FootyFlow AI - Football Topic Scoring System
Evaluates discovered football narratives across 6 transparent factors (0.0 to 10.0).
Provides a clear composite score breakdown without claiming to predict actual views.
"""
from datetime import datetime, timezone
from typing import Dict, Any, Optional

DISCLAIMER = "Topic interest scores reflect content discovery signals and viral storytelling potential; they do not predict actual video views."


class TopicScorer:
    """
    Transparent 6-factor interest evaluation for football short-form video topics.
    """

    def score_topic(
        self,
        title: str,
        category_id: str,
        primary_entity: str,
        entities_count: int,
        is_rumour: bool,
        verification_status: str,
        pub_date: Optional[datetime] = None,
        category_priority_weight: float = 1.0
    ) -> Dict[str, Any]:
        """
        Calculates 6 component scores (0.0 to 10.0) and a weighted composite score.
        """
        title_lower = title.lower()

        # 1. Audience Interest (25%): High-profile clubs/players receive higher initial pull
        audience_score = 7.0
        high_draw_entities = ["real madrid", "barcelona", "messi", "ronaldo", "arsenal", "man city", "liverpool", "mbappe", "haaland", "champions league"]
        if any(h in title_lower or h in primary_entity.lower() for h in high_draw_entities):
            audience_score += 2.0
        if is_rumour:
            audience_score += 0.5  # Transfer gossip inherently drives high curiosity
        audience_score = min(10.0, round(audience_score, 1))

        # 2. Storytelling Potential (20%): Narrative depth, conflict, or overcoming adversity
        storytelling_score = 7.5
        if category_id in ["player_journeys", "rivalries_controversies", "football_history", "underrated_stories"]:
            storytelling_score += 1.5
        elif category_id == "tactical_analysis":
            storytelling_score += 1.0
        storytelling_score = min(10.0, round(storytelling_score, 1))

        # 3. Information Availability (15%): Multi-source verified facts score higher than vague gossip
        info_score = 8.0
        if verification_status == "verified_multi_source":
            info_score = 9.5
        elif verification_status == "speculation":
            info_score = 6.5
        info_score = min(10.0, round(info_score, 1))

        # 4. Timeliness (15%): Freshness of publication date
        timeliness_score = 8.5
        if pub_date:
            now = datetime.now(timezone.utc)
            pub_aware = pub_date if pub_date.tzinfo else pub_date.replace(tzinfo=timezone.utc)
            hours_old = max(0, (now - pub_aware).total_seconds() / 3600)
            if hours_old <= 6:
                timeliness_score = 9.8
            elif hours_old <= 24:
                timeliness_score = 9.0
            elif hours_old <= 72:
                timeliness_score = 7.5
            else:
                timeliness_score = 6.0
        timeliness_score = min(10.0, round(timeliness_score, 1))

        # 5. Originality (15%): Unique tactical angles or obscure records vs saturated general news
        originality_score = 7.0
        if category_id in ["tactical_analysis", "underrated_stories", "stats_records"]:
            originality_score += 2.0
        elif category_id in ["breaking_news"]:
            originality_score -= 0.5  # Everyone reports breaking news
        originality_score = min(10.0, max(4.0, round(originality_score, 1)))

        # 6. Football Relevance (10%): Specificity to matches, leagues, and sporting stakes
        relevance_score = 8.0
        if entities_count >= 2:
            relevance_score += 1.5
        relevance_score = min(10.0, round(relevance_score, 1))

        # Weighted Composite (0.0 to 10.0)
        raw_composite = (
            audience_score * 0.25
            + storytelling_score * 0.20
            + info_score * 0.15
            + timeliness_score * 0.15
            + originality_score * 0.15
            + relevance_score * 0.10
        )

        # Apply category priority weight (e.g. 1.2 for favored categories)
        weighted_composite = min(9.9, max(5.0, raw_composite * category_priority_weight))
        final_score = round(weighted_composite, 1)

        breakdown = {
            "audience_interest": audience_score,
            "storytelling_potential": storytelling_score,
            "information_availability": info_score,
            "timeliness": timeliness_score,
            "originality": originality_score,
            "football_relevance": relevance_score,
            "composite_score": final_score,
            "disclaimer": DISCLAIMER,
        }

        return {
            "trend_score": final_score,
            "score_breakdown": breakdown,
        }


topic_scorer = TopicScorer()
