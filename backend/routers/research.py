"""
FootyFlow AI - Football Research Router (Phase 3)
REST API endpoints for automated topic discovery, fact verification evidence,
video angle generation, topic approval/rejection, and category management.
"""
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models.research import ResearchTopic, ResearchSource, ResearchCategoryConfig
from backend.services.research_service import research_service
from backend.services.angle_generator import angle_generator
from backend.schemas.research import (
    ResearchTopicResponse,
    TopicDiscoverRequest,
    TopicDiscoverResponse,
    TopicApprovalRequest,
    CategoryConfigResponse,
    CategoryToggleRequest,
    ResearchSourceResponse,
    ResearchSourceCreate,
    ResearchSourceToggle,
    RegenerateAnglesResponse,
)

router = APIRouter(prefix="/api/v1/research", tags=["Football Research"])


@router.post("/discover", response_model=TopicDiscoverResponse)
async def discover_topics(
    request: TopicDiscoverRequest = TopicDiscoverRequest(),
    db: Session = Depends(get_db)
):
    """
    Executes the 10-step AI football research workflow.
    Discovers articles from reputable sources, extracts entities, eliminates duplicates,
    cross-checks claims, generates original vertical video angles, and screens against Policy rules.
    """
    result = await research_service.discover_topics(
        db=db,
        category_ids=request.category_ids,
        max_topics=request.max_topics,
        force_refresh=request.force_refresh
    )
    return TopicDiscoverResponse(
        total_sources_checked=result["total_sources_checked"],
        articles_collected=result["articles_collected"],
        topics_discovered=result["topics_discovered"],
        duplicates_skipped=result["duplicates_skipped"],
        topics=result["topics"]
    )


@router.get("/topics", response_model=List[ResearchTopicResponse])
def list_topics(
    category_id: Optional[str] = Query(None, description="Filter by category ID"),
    approval_status: Optional[str] = Query(None, description="Filter by status (pending, approved, rejected)"),
    verification_status: Optional[str] = Query(None, description="Filter by verification status"),
    search: Optional[str] = Query(None, description="Search keyword in title, summary, or entity"),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db)
):
    """
    Lists discovered football topics with comprehensive filtering.
    """
    return research_service.get_topics(
        db=db,
        category_id=category_id,
        approval_status=approval_status,
        verification_status=verification_status,
        search=search,
        limit=limit
    )


@router.get("/topics/{topic_id}", response_model=ResearchTopicResponse)
def get_topic_detail(topic_id: int, db: Session = Depends(get_db)):
    """
    Retrieves complete topic detail including claim evidence, video angles, and Policy flags.
    """
    topic = db.query(ResearchTopic).filter(ResearchTopic.id == topic_id).first()
    if not topic:
        raise HTTPException(status_code=404, detail=f"Research topic with ID {topic_id} not found.")
    return topic


@router.patch("/topics/{topic_id}/status", response_model=ResearchTopicResponse)
def update_topic_approval_status(
    topic_id: int,
    payload: TopicApprovalRequest,
    db: Session = Depends(get_db)
):
    """
    Approves or rejects a research topic for production pipeline progression.
    """
    if payload.approval_status not in ["approved", "rejected", "pending"]:
        raise HTTPException(
            status_code=400,
            detail="Invalid approval status. Allowed: 'approved', 'rejected', 'pending'."
        )

    updated = research_service.update_topic_approval(
        db=db,
        topic_id=topic_id,
        approval_status=payload.approval_status,
        notes=payload.approval_notes
    )
    if not updated:
        raise HTTPException(status_code=404, detail=f"Research topic with ID {topic_id} not found.")
    return updated


@router.post("/topics/{topic_id}/angles", response_model=RegenerateAnglesResponse)
async def regenerate_angles(topic_id: int, db: Session = Depends(get_db)):
    """
    Regenerates creative vertical video angles for a specific research topic using Ollama or heuristic engine.
    """
    topic = db.query(ResearchTopic).filter(ResearchTopic.id == topic_id).first()
    if not topic:
        raise HTTPException(status_code=404, detail=f"Research topic with ID {topic_id} not found.")

    new_angles = await angle_generator.generate_angles(
        title=topic.title,
        category=topic.category,
        primary_entity=topic.primary_entity or "Football Star",
        summary=topic.summary or topic.title,
        is_rumour=bool(topic.is_rumour)
    )

    topic.video_angles = new_angles
    db.commit()
    db.refresh(topic)

    return RegenerateAnglesResponse(topic_id=topic.id, video_angles=new_angles)


@router.get("/categories", response_model=List[CategoryConfigResponse])
def list_categories(db: Session = Depends(get_db)):
    """
    Lists the 12 core football research categories and their enabled status.
    """
    research_service.seed_defaults(db)
    return db.query(ResearchCategoryConfig).order_by(ResearchCategoryConfig.id.asc()).all()


@router.patch("/categories/{category_id}", response_model=CategoryConfigResponse)
def toggle_category(
    category_id: str,
    payload: CategoryToggleRequest,
    db: Session = Depends(get_db)
):
    """
    Enables or disables an individual research category.
    """
    research_service.seed_defaults(db)
    cat = db.query(ResearchCategoryConfig).filter(ResearchCategoryConfig.category_id == category_id).first()
    if not cat:
        raise HTTPException(status_code=404, detail=f"Category '{category_id}' not found.")

    cat.is_enabled = 1 if payload.is_enabled else 0
    if payload.priority_weight is not None:
        cat.priority_weight = max(0.2, min(3.0, payload.priority_weight))

    db.commit()
    db.refresh(cat)
    return cat


@router.get("/sources", response_model=List[ResearchSourceResponse])
def list_research_sources(db: Session = Depends(get_db)):
    """
    Lists configured reliable official & sports journalism sources.
    """
    research_service.seed_defaults(db)
    return db.query(ResearchSource).order_by(ResearchSource.is_active.desc(), ResearchSource.name.asc()).all()


@router.post("/sources", response_model=ResearchSourceResponse)
def create_research_source(
    payload: ResearchSourceCreate,
    db: Session = Depends(get_db)
):
    """
    Adds a new reliable research feed or source URL.
    """
    existing = db.query(ResearchSource).filter(ResearchSource.url == payload.url).first()
    if existing:
        raise HTTPException(status_code=400, detail="Research source with this URL already exists.")

    new_source = ResearchSource(**payload.model_dump())
    db.add(new_source)
    db.commit()
    db.refresh(new_source)
    return new_source


@router.patch("/sources/{source_id}/toggle", response_model=ResearchSourceResponse)
def toggle_research_source(
    source_id: int,
    payload: ResearchSourceToggle,
    db: Session = Depends(get_db)
):
    """
    Enables or pauses a research feed.
    """
    src = db.query(ResearchSource).filter(ResearchSource.id == source_id).first()
    if not src:
        raise HTTPException(status_code=404, detail=f"Research source with ID {source_id} not found.")

    src.is_active = 1 if payload.is_active else 0
    db.commit()
    db.refresh(src)
    return src
