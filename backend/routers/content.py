"""
Content & Topic Management Router.
"""
from typing import List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from backend.database import get_db
from backend.models.content import ResearchTopic, ContentItem
from backend.schemas.content import (
    TopicCreate,
    TopicResponse,
    ContentItemCreate,
    ContentItemResponse,
)

router = APIRouter(prefix="/api/v1/content", tags=["Content"])


@router.get("/topics", response_model=List[TopicResponse])
async def list_topics(db: Session = Depends(get_db)):
    """Fetches researched football topics."""
    topics = db.query(ResearchTopic).order_by(ResearchTopic.created_at.desc()).limit(50).all()
    return topics


@router.post("/topics", response_model=TopicResponse)
async def create_topic(topic_in: TopicCreate, db: Session = Depends(get_db)):
    """Creates a new football topic."""
    topic = ResearchTopic(**topic_in.model_dump())
    db.add(topic)
    db.commit()
    db.refresh(topic)
    return topic


@router.get("/items", response_model=List[ContentItemResponse])
async def list_content_items(db: Session = Depends(get_db)):
    """Fetches scripted and produced content items."""
    items = db.query(ContentItem).order_by(ContentItem.created_at.desc()).limit(50).all()
    return items


@router.post("/items", response_model=ContentItemResponse)
async def create_content_item(item_in: ContentItemCreate, db: Session = Depends(get_db)):
    """Creates a new content draft."""
    item = ContentItem(**item_in.model_dump())
    db.add(item)
    db.commit()
    db.refresh(item)
    return item
