"""
FootyFlow AI - Master Football Research Service Orchestrator
Implements the 10-step research workflow: collection, extraction, entity recognition,
deduplication, 12-category classification, claim verification, angle generation,
transparent scoring, Policy Intelligence checks, and database persistence.
"""
import hashlib
import logging
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session

from backend.models.research import ResearchTopic, ResearchSource, ResearchCategoryConfig
from backend.services.research_registry import (
    RESEARCH_CATEGORIES,
    RELIABLE_RESEARCH_SOURCES,
    get_category_by_id,
    get_all_category_ids,
)
from backend.services.research_collector import research_collector
from backend.services.entity_extractor import entity_extractor
from backend.services.fact_checker import fact_checker
from backend.services.angle_generator import angle_generator
from backend.services.topic_scorer import topic_scorer
from backend.services.policy_filter import research_policy_filter

logger = logging.getLogger("FootyFlow.ResearchService")


class ResearchService:
    @staticmethod
    def seed_defaults(db: Session):
        """
        Populates default 12 categories and initial reliable research feeds into SQLite.
        """
        # 1. Categories
        for cat in RESEARCH_CATEGORIES:
            existing = db.query(ResearchCategoryConfig).filter(ResearchCategoryConfig.category_id == cat["id"]).first()
            if not existing:
                cfg = ResearchCategoryConfig(
                    category_id=cat["id"],
                    name=cat["name"],
                    description=cat.get("description", ""),
                    is_enabled=1 if cat.get("default_enabled", True) else 0,
                    priority_weight=1.0,
                )
                db.add(cfg)

        # 2. Feeds
        for src in RELIABLE_RESEARCH_SOURCES:
            existing_src = db.query(ResearchSource).filter(ResearchSource.url == src["url"]).first()
            if not existing_src:
                new_src = ResearchSource(
                    name=src["name"],
                    url=src["url"],
                    source_type=src.get("source_type", "rss"),
                    category_focus=src.get("category_focus", "General Football"),
                    reliability_tier=src.get("reliability_tier", "tier_1_official"),
                    description=src.get("description", ""),
                    is_active=1,
                    last_status="pending",
                )
                db.add(new_src)

        db.commit()

    @staticmethod
    def classify_category(title: str, summary: str, entities: Dict[str, Any], enabled_cat_ids: List[str]) -> Tuple_Category:
        """
        Classifies an article into one of the 12 categories based on keyword weighting and entity context.
        Only selects among enabled categories.
        """
        text = f"{title} {summary}".lower()

        # Check special entity-based categories first
        if "messi_ronaldo" in enabled_cat_ids:
            if any(k in text for k in ["messi", "ronaldo", "cr7", "lionel messi"]):
                return "messi_ronaldo", "Messi & Ronaldo-Related Stories"

        if "el_clasico_giants" in enabled_cat_ids:
            if any(k in text for k in ["real madrid", "barcelona", "el clasico", "bernabeu", "camp nou"]):
                return "el_clasico_giants", "Real Madrid & Barcelona Content"

        if "champions_league" in enabled_cat_ids:
            if any(k in text for k in ["champions league", "ucl", "european cup"]):
                return "champions_league", "Champions League Stories"

        # Check keyword matches across remaining enabled categories
        best_cat_id = "breaking_news"
        best_cat_name = "Breaking Football News"
        max_matches = 0

        for cat in RESEARCH_CATEGORIES:
            cat_id = cat["id"]
            if cat_id not in enabled_cat_ids:
                continue
            keywords = cat.get("keywords", [])
            matches = sum(1 for kw in keywords if kw in text)
            if matches > max_matches:
                max_matches = matches
                best_cat_id = cat_id
                best_cat_name = cat["name"]

        return best_cat_id, best_cat_name

    @staticmethod
    async def discover_topics(
        db: Session,
        category_ids: Optional[List[str]] = None,
        max_topics: int = 10,
        force_refresh: bool = False,
        feed_items_override: Optional[List[Dict[str, Any]]] = None
    ) -> Dict[str, Any]:
        """
        Master discovery workflow executing the 10-step football research pipeline.
        """
        ResearchService.seed_defaults(db)

        # Get enabled categories
        cat_configs = db.query(ResearchCategoryConfig).filter(ResearchCategoryConfig.is_enabled == 1).all()
        enabled_cat_ids = [c.category_id for c in cat_configs]
        if category_ids:
            enabled_cat_ids = [cid for cid in category_ids if cid in enabled_cat_ids]
        if not enabled_cat_ids:
            enabled_cat_ids = get_all_category_ids()

        weights_map = {c.category_id: c.priority_weight for c in cat_configs}

        # Step 1: Collect football articles
        collected_articles: List[Dict[str, Any]] = []

        if feed_items_override is not None:
            # Allows automated tests to inject mocked feed items directly
            collected_articles = feed_items_override
            active_sources = []
        else:
            active_sources = db.query(ResearchSource).filter(ResearchSource.is_active == 1).all()
            for src in active_sources:
                items = await research_collector.fetch_feed_items(
                    source_name=src.name,
                    feed_url=src.url,
                    max_items=8
                )
                src.last_fetched_at = datetime.now(timezone.utc)
                src.last_status = "success" if items else "unchanged"
                collected_articles.extend(items)
            db.commit()

        # Step 2-4: Extract, entity recognition, deduplication
        discovered_topics = []
        duplicates_skipped = 0

        # Existing hashes to prevent duplicates
        existing_hashes = {
            h[0] for h in db.query(ResearchTopic.content_hash).filter(ResearchTopic.content_hash.isnot(None)).all()
        }

        for article in collected_articles:
            if len(discovered_topics) >= max_topics:
                break

            title = article["title"].strip()
            summary = article.get("summary", "").strip()

            # Deterministic hash for deduplication
            content_hash = hashlib.sha256(f"{title}".lower().encode("utf-8")).hexdigest()

            if content_hash in existing_hashes and not force_refresh:
                duplicates_skipped += 1
                continue

            existing_hashes.add(content_hash)

            # Step 3: Entity identification
            entities_info = entity_extractor.extract_entities(f"{title} {summary}")
            primary_entity = entities_info["primary_entity"]
            all_entities = entities_info["all_entities"]
            competition = entities_info["competition"]

            # Step 5: Categorization
            cat_id, cat_name = ResearchService.classify_category(title, summary, entities_info, enabled_cat_ids)
            if cat_id not in enabled_cat_ids:
                continue

            # Step 6: Fact verification & Rumour labeling
            is_rumour, rumour_flag = fact_checker.classify_rumour_status(title, summary)
            claims = fact_checker.extract_claims(title, summary, article["source_name"], article["url"])

            # Step 7: Cross-verify with other collected sources
            verif_status, corroborating = fact_checker.cross_verify_with_sources(
                candidate_title=title,
                candidate_entities=all_entities,
                all_collected_articles=collected_articles,
                current_source_url=article["url"]
            )
            if is_rumour:
                verif_status = "speculation"

            # Combine source links
            sources_list = [{
                "name": article["source_name"],
                "url": article["url"],
                "pub_date": str(article.get("publication_date") or datetime.now(timezone.utc))
            }]
            for c in corroborating:
                sources_list.append({
                    "name": c["name"],
                    "url": c["url"],
                    "pub_date": str(datetime.now(timezone.utc))
                })

            # Step 8: Generate original video angles
            angles = await angle_generator.generate_angles(
                title=title,
                category=cat_name,
                primary_entity=primary_entity,
                summary=summary,
                is_rumour=is_rumour
            )

            # Step 9: Score topic across 6 factors
            cat_weight = weights_map.get(cat_id, 1.0)
            score_data = topic_scorer.score_topic(
                title=title,
                category_id=cat_id,
                primary_entity=primary_entity,
                entities_count=len(all_entities),
                is_rumour=is_rumour,
                verification_status=verif_status,
                pub_date=article.get("publication_date"),
                category_priority_weight=cat_weight
            )

            # Step 10: Policy Intelligence check
            policy_flags = research_policy_filter.evaluate_topic_policies(
                db=db,
                title=title,
                category=cat_name,
                is_rumour=is_rumour,
                summary=summary
            )

            # Persist to SQLite
            topic_obj = ResearchTopic(
                title=title,
                competition=competition,
                category=cat_name,
                category_id=cat_id,
                primary_entity=primary_entity,
                entities=all_entities,
                summary=summary,
                content_hash=content_hash,
                publication_date=article.get("publication_date") or datetime.now(timezone.utc),
                trend_score=score_data["trend_score"],
                score_breakdown=score_data["score_breakdown"],
                is_rumour=1 if is_rumour else 0,
                verification_status=verif_status,
                claim_evidence=claims,
                video_angles=angles,
                policy_flags=policy_flags,
                sources=sources_list,
                approval_status="pending",
                is_used=0
            )
            db.add(topic_obj)
            discovered_topics.append(topic_obj)

        db.commit()
        for t in discovered_topics:
            db.refresh(t)

        return {
            "total_sources_checked": len(active_sources) if not feed_items_override else len(feed_items_override),
            "articles_collected": len(collected_articles),
            "topics_discovered": len(discovered_topics),
            "duplicates_skipped": duplicates_skipped,
            "topics": discovered_topics
        }

    @staticmethod
    def get_topics(
        db: Session,
        category_id: Optional[str] = None,
        approval_status: Optional[str] = None,
        verification_status: Optional[str] = None,
        search: Optional[str] = None,
        limit: int = 50
    ) -> List[ResearchTopic]:
        """Queries discovered topics with flexible filtering."""
        query = db.query(ResearchTopic)

        if category_id and category_id.lower() != "all":
            query = query.filter(ResearchTopic.category_id == category_id.lower())
        if approval_status and approval_status.lower() != "all":
            query = query.filter(ResearchTopic.approval_status == approval_status.lower())
        if verification_status and verification_status.lower() != "all":
            query = query.filter(ResearchTopic.verification_status == verification_status.lower())
        if search:
            search_fmt = f"%{search.strip()}%"
            query = query.filter(
                (ResearchTopic.title.ilike(search_fmt))
                | (ResearchTopic.summary.ilike(search_fmt))
                | (ResearchTopic.primary_entity.ilike(search_fmt))
            )

        return query.order_by(ResearchTopic.trend_score.desc(), ResearchTopic.created_at.desc()).limit(limit).all()

    @staticmethod
    def update_topic_approval(db: Session, topic_id: int, approval_status: str, notes: Optional[str] = None) -> Optional[ResearchTopic]:
        """Approves or rejects a research topic."""
        topic = db.query(ResearchTopic).filter(ResearchTopic.id == topic_id).first()
        if not topic:
            return None
        topic.approval_status = approval_status.lower()
        if notes:
            topic.approval_notes = notes
        db.commit()
        db.refresh(topic)
        return topic


# Type alias for category tuple
Tuple_Category = tuple[str, str]

research_service = ResearchService()
