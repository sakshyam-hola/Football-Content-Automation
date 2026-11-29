"""
FootyFlow AI - Pydantic Schemas for AI Scriptwriter (Phase 4)
"""
from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field, ConfigDict


class ScriptSegmentSchema(BaseModel):
    segment_name: str = Field(description="Segment key: hook, intro, main_story, interesting_detail, conclusion, call_to_action")
    text: str = Field(description="Spoken narration text")
    est_seconds: float = Field(description="Estimated spoken duration in seconds")
    order: int = Field(description="Playback sequence order")


class VisualDirectionSchema(BaseModel):
    segment_idx: int = Field(description="Corresponding segment index (1 to 6)")
    narration_text: str = Field(description="Spoken voiceover text for this scene")
    visual_type: str = Field(description="Type: Tactical Diagram, Animated Stat Radar, Photo Montage, Lower-Third Graphic, Split Screen")
    visual_description: str = Field(description="Actionable art & visual instruction for video editor/render engine")
    on_screen_text: str = Field(description="Kinetic typography / caption text overlay")
    transition: str = Field(description="Transition suggestion (e.g. fast whip pan, hard cut, whoosh)")
    approx_duration_sec: float = Field(description="Visual display duration matching audio")


class ScriptSourceSchema(BaseModel):
    name: str
    url: str
    pub_date: Optional[str] = None
    claim: Optional[str] = None


class ScriptPolicyWarningSchema(BaseModel):
    category: str
    severity: str
    title: str
    notice: str
    guidance: str
    rule_id: Optional[int] = None
    platform: Optional[str] = None


class ScriptGenerateRequest(BaseModel):
    topic_id: int = Field(description="ID of an approved ResearchTopic from Phase 3")
    duration_target_sec: int = Field(default=45, description="Target duration: 30 (Short), 45 (Medium), or 60 (Long)")
    tone: Optional[str] = Field(default="Conversational & Engaging", description="Tone adaptation")
    force_heuristic: Optional[bool] = Field(default=False, description="Force deterministic template fallback")


class ScriptStatusUpdateRequest(BaseModel):
    approval_status: str = Field(description="'approved', 'rejected', or 'draft'")
    approval_notes: Optional[str] = None


class ScriptRegenerateRequest(BaseModel):
    duration_target_sec: Optional[int] = Field(default=None, description="Optional new duration target (30, 45, or 60)")
    tone: Optional[str] = Field(default=None, description="Optional new tone")
    instructions: Optional[str] = Field(default=None, description="Creative adjustment instructions")
    force_heuristic: Optional[bool] = Field(default=False)


class ScriptResponse(BaseModel):
    id: int
    topic_id: int
    title: str
    hook: str
    introduction: Optional[str] = None
    main_story: str
    interesting_detail: Optional[str] = None
    conclusion: str
    call_to_action: Optional[str] = None
    full_narration: str
    duration_target_sec: int
    estimated_duration_sec: float
    word_count: int
    speaking_rate_wpm: int
    tone: str
    version: int
    is_current: int
    approval_status: str
    approval_notes: Optional[str] = None
    segments: List[Dict[str, Any]] = Field(default_factory=list)
    visual_directions: List[Dict[str, Any]] = Field(default_factory=list)
    sources: List[Dict[str, Any]] = Field(default_factory=list)
    is_rumour: int
    verification_status: str
    validation_results: Dict[str, Any] = Field(default_factory=dict)
    policy_warnings: List[Dict[str, Any]] = Field(default_factory=list)
    created_at: datetime
    updated_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


class ScriptSourcesResponse(BaseModel):
    script_id: int
    topic_id: int
    is_rumour: int
    verification_status: str
    sources: List[Dict[str, Any]]
    claim_evidence: List[Dict[str, Any]]
