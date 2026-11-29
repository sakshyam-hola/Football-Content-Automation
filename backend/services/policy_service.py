"""
FootyFlow AI - Policy Service Orchestrator
Coordinates official source registration, crawling, deduplicated snapshot storage,
diff change detection, rule extraction, and human review verification.
"""
import logging
from datetime import datetime, timezone, timedelta
from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session

from backend.models.policy import PolicySource, PolicySnapshot, PolicyChange, PolicyRule
from backend.services.policy_registry import OFFICIAL_POLICY_SOURCES
from backend.services.policy_crawler import policy_crawler
from backend.services.policy_diff import policy_diff_analyzer
from backend.services.policy_interpreter import policy_interpreter

logger = logging.getLogger("FootyFlow.PolicyService")


class PolicyService:
    @staticmethod
    def seed_official_sources(db: Session) -> int:
        """
        Populates database with official policy sources from the centralized registry
        if they are not already present.
        """
        added_count = 0
        for entry in OFFICIAL_POLICY_SOURCES:
            existing = db.query(PolicySource).filter(PolicySource.url == entry["url"]).first()
            if not existing:
                source = PolicySource(
                    platform=entry["platform"],
                    category=entry["category"],
                    name=entry["name"],
                    url=entry["url"],
                    description=entry.get("description", ""),
                    is_active=1,
                    last_status="pending"
                )
                db.add(source)
                added_count += 1
        
        if added_count > 0:
            db.commit()
            logger.info("Seeded %d official policy sources into database.", added_count)
        return added_count

    @staticmethod
    def get_sources(db: Session, platform: Optional[str] = None, active_only: bool = True) -> List[PolicySource]:
        """Fetches registered sources, optionally filtered by platform."""
        query = db.query(PolicySource)
        if platform and platform.lower() != "all":
            query = query.filter(PolicySource.platform == platform.lower())
        if active_only:
            query = query.filter(PolicySource.is_active == 1)
        return query.order_by(PolicySource.platform.asc(), PolicySource.name.asc()).all()

    @staticmethod
    async def collect_policies(
        db: Session,
        platform: Optional[str] = None,
        source_id: Optional[int] = None,
        run_interpretation: bool = True,
    ) -> Dict[str, Any]:
        """
        Executes a policy collection crawl for specified sources.
        Guarantees deduplication, records diffs on changes, and extracts actionable rules.
        """
        # Ensure official registry sources are present
        PolicyService.seed_official_sources(db)

        # Build candidate sources
        query = db.query(PolicySource).filter(PolicySource.is_active == 1)
        if source_id:
            query = query.filter(PolicySource.id == source_id)
        elif platform and platform.lower() != "all":
            query = query.filter(PolicySource.platform == platform.lower())

        sources = query.all()

        results = {
            "total_sources": len(sources),
            "sources_crawled": 0,
            "new_snapshots": 0,
            "unchanged_snapshots": 0,
            "errors": 0,
            "changes_detected": 0,
            "rules_generated": 0,
            "details": [],
        }

        for source in sources:
            crawl_res = await policy_crawler.fetch_policy(source.url)
            source.last_crawled_at = datetime.now(timezone.utc)
            results["sources_crawled"] += 1

            if not crawl_res.get("success"):
                source.last_status = crawl_res.get("status", "error")
                source.last_error = crawl_res.get("error", "Failed to fetch policy")
                results["errors"] += 1
                results["details"].append({
                    "source_id": source.id,
                    "platform": source.platform,
                    "name": source.name,
                    "status": source.last_status,
                    "error": source.last_error,
                })
                continue

            # Check latest existing snapshot for deduplication
            latest_snapshot = (
                db.query(PolicySnapshot)
                .filter(PolicySnapshot.source_id == source.id)
                .order_by(PolicySnapshot.retrieved_at.desc())
                .first()
            )

            current_hash = crawl_res["content_hash"]

            # If content hash is identical to latest snapshot, do not store duplicate snapshot
            if latest_snapshot and latest_snapshot.content_hash == current_hash:
                source.last_status = "unchanged"
                source.last_error = None
                results["unchanged_snapshots"] += 1
                results["details"].append({
                    "source_id": source.id,
                    "platform": source.platform,
                    "name": source.name,
                    "status": "unchanged",
                    "content_hash": current_hash,
                })
                continue

            # Store new snapshot
            new_snapshot = PolicySnapshot(
                source_id=source.id,
                platform=source.platform,
                retrieved_at=crawl_res["retrieved_at"],
                content_hash=current_hash,
                title=crawl_res.get("title", source.name),
                cleaned_text=crawl_res["cleaned_text"],
                raw_html=crawl_res.get("raw_html"),
                status="success",
                char_count=crawl_res["char_count"],
                word_count=crawl_res["word_count"],
            )
            db.add(new_snapshot)
            db.flush() # Populate new_snapshot.id
            results["new_snapshots"] += 1
            source.last_status = "success"
            source.last_error = None

            # Detect differences if a previous snapshot exists
            if latest_snapshot:
                diff_analysis = policy_diff_analyzer.analyze_diff(
                    old_text=latest_snapshot.cleaned_text,
                    new_text=new_snapshot.cleaned_text,
                )
                if diff_analysis["has_changes"]:
                    policy_change = PolicyChange(
                        source_id=source.id,
                        previous_snapshot_id=latest_snapshot.id,
                        current_snapshot_id=new_snapshot.id,
                        diff_summary=diff_analysis["diff_summary"],
                        added_sections=diff_analysis["added_sections"],
                        removed_sections=diff_analysis["removed_sections"],
                        modified_sections=diff_analysis["modified_sections"],
                        importance_level=diff_analysis["importance_level"],
                        is_reviewed=0,
                        verification_status=diff_analysis["verification_status"],
                    )
                    db.add(policy_change)
                    results["changes_detected"] += 1

            # Extract structured creator rules
            if run_interpretation:
                extracted_rules = await policy_interpreter.interpret_policy(
                    platform=source.platform,
                    category=source.category,
                    source_url=source.url,
                    cleaned_text=new_snapshot.cleaned_text,
                    snapshot_id=new_snapshot.id,
                    source_id=source.id,
                )
                for r in extracted_rules:
                    # Avoid duplicate identical rule descriptions for this source
                    existing_rule = (
                        db.query(PolicyRule)
                        .filter(
                            PolicyRule.source_id == source.id,
                            PolicyRule.rule_description == r["rule_description"],
                        )
                        .first()
                    )
                    if not existing_rule:
                        rule_obj = PolicyRule(**r)
                        db.add(rule_obj)
                        results["rules_generated"] += 1

            results["details"].append({
                "source_id": source.id,
                "platform": source.platform,
                "name": source.name,
                "status": "new_snapshot_created",
                "snapshot_id": new_snapshot.id,
                "content_hash": current_hash,
            })

        db.commit()
        return results

    @staticmethod
    def get_status_overview(db: Session) -> Dict[str, Any]:
        """
        Computes overall policy intelligence health and status metrics.
        Includes verification of collection currency (outdated warning).
        """
        PolicyService.seed_official_sources(db)

        total_sources = db.query(PolicySource).filter(PolicySource.is_active == 1).count()
        total_snapshots = db.query(PolicySnapshot).count()
        total_rules = db.query(PolicyRule).filter(PolicyRule.is_active == 1).count()
        unreviewed_changes = db.query(PolicyChange).filter(PolicyChange.is_reviewed == 0).count()

        latest_snap = db.query(PolicySnapshot).order_by(PolicySnapshot.retrieved_at.desc()).first()
        last_collection = latest_snap.retrieved_at if latest_snap else None

        # Check if policies are older than 7 days or have never been collected
        is_outdated = False
        warning = None
        if not last_collection:
            is_outdated = True
            warning = "No policy snapshots collected yet. Run initial collection to ingest official policies."
        elif datetime.now(timezone.utc) - last_collection.replace(tzinfo=timezone.utc) > timedelta(days=7):
            is_outdated = True
            warning = "Policy data is older than 7 days. Scheduled collection recommended to stay current."

        # Platform breakdown
        platforms = ["youtube", "instagram", "tiktok"]
        platform_breakdown = {}
        for p in platforms:
            p_sources = db.query(PolicySource).filter(PolicySource.platform == p).count()
            p_rules = db.query(PolicyRule).filter(PolicyRule.platform == p, PolicyRule.is_active == 1).count()
            p_changes = db.query(PolicyChange).join(PolicySource).filter(PolicySource.platform == p, PolicyChange.is_reviewed == 0).count()
            platform_breakdown[p] = {
                "sources": p_sources,
                "rules": p_rules,
                "unreviewed_changes": p_changes,
            }

        return {
            "last_successful_collection": last_collection,
            "is_outdated": is_outdated,
            "warning": warning,
            "total_sources": total_sources,
            "total_snapshots": total_snapshots,
            "total_rules": total_rules,
            "unreviewed_changes": unreviewed_changes,
            "platform_breakdown": platform_breakdown,
        }


policy_service = PolicyService()
