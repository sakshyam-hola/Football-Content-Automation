"""
FootyFlow AI - AI Scriptwriter Generator Service (Phase 4)
Master orchestrator for AI-driven vertical football script generation.
Integrates Ollama local LLM, deterministic template fallback, fact verification evidence,
rumour qualification, Policy Intelligence compliance pre-screening, and SQLite persistence.
"""
import json
import logging
import re
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional
import httpx
from sqlalchemy.orm import Session

from backend.config import settings
from backend.models.research import ResearchTopic
from backend.models.script import Script, ScriptVersion
from backend.services.ollama_service import ollama_service
from backend.services.script_templates import script_template_engine
from backend.services.script_validator import script_validator
from backend.services.policy_filter import research_policy_filter

logger = logging.getLogger("FootyFlow.ScriptGenerator")


class ScriptGeneratorService:
    """
    Orchestrates vertical video script generation, Ollama prompting, fallback heuristics,
    validation checks, and lifecycle persistence.
    """

    async def generate_script(
        self,
        db: Session,
        topic_id: int,
        duration_target_sec: int = 45,
        tone: str = "Conversational & Engaging",
        force_heuristic: bool = False,
        instructions: Optional[str] = None
    ) -> Script:
        """
        Generates an original vertical football script from an approved research topic.
        Rejects unapproved or rejected research topics with ValueError.
        """
        # Step 1: Validate research topic existence and approval status
        topic = db.query(ResearchTopic).filter(ResearchTopic.id == topic_id).first()
        if not topic:
            raise ValueError(f"Research topic with ID {topic_id} not found.")

        # STRICT GATEKEEPER: Only approved topics can proceed to script generation
        if topic.approval_status != "approved":
            raise ValueError(
                f"Topic ID {topic_id} ('{topic.title}') cannot be used for script generation. "
                f"Current approval status is '{topic.approval_status}'. "
                "Only topics explicitly marked 'approved' by the editorial review may proceed."
            )

        # Validate duration target
        if duration_target_sec not in [30, 45, 60]:
            duration_target_sec = 45

        # Target word count guidance
        target_words = {30: 70, 45: 110, 60: 150}.get(duration_target_sec, 110)

        # Step 2: Attempt generation via local Ollama if online and not forced heuristic
        raw_script_data: Optional[Dict[str, Any]] = None
        if not force_heuristic:
            try:
                status_info = await ollama_service.check_status()
                if status_info.get("available"):
                    raw_script_data = await self._call_ollama_for_script(
                        topic=topic,
                        duration_target_sec=duration_target_sec,
                        target_words=target_words,
                        tone=tone,
                        instructions=instructions
                    )
            except Exception as exc:
                logger.warning("Ollama script generation error (%s). Falling back to template engine.", exc)

        # Step 3: Deterministic template fallback if Ollama was skipped, offline, or failed
        if not raw_script_data:
            logger.info("Using deterministic football storytelling template for topic '%s' (%ds)", topic.title, duration_target_sec)
            raw_script_data = script_template_engine.generate_heuristic_script(
                title=topic.title,
                category=topic.category,
                primary_entity=topic.primary_entity or "Football Star",
                summary=topic.summary or topic.title,
                claim_evidence=topic.claim_evidence or [],
                duration_target_sec=duration_target_sec,
                is_rumour=bool(topic.is_rumour),
                tone=tone
            )

        # Step 4: Compute full narration and word count
        hook = raw_script_data.get("hook", "").strip()
        intro = raw_script_data.get("introduction", "").strip()
        main_story = raw_script_data.get("main_story", "").strip()
        detail = raw_script_data.get("interesting_detail", "").strip()
        conclusion = raw_script_data.get("conclusion", "").strip()
        cta = raw_script_data.get("call_to_action", "").strip()

        full_narration = raw_script_data.get("full_narration", "")
        if not full_narration:
            parts = [p for p in [hook, intro, main_story, detail, conclusion, cta] if p]
            full_narration = " ".join(parts).strip()

        words = re.findall(r"\b\w+\b", full_narration)
        word_count = len(words)
        est_duration = round(word_count / 2.4, 1)  # ~145 wpm = 2.4 words/sec

        # Ensure segments list is structured
        segments = raw_script_data.get("segments") or [
            {"segment_name": "hook", "text": hook, "est_seconds": 3.0, "order": 1},
            {"segment_name": "intro", "text": intro, "est_seconds": round(len(re.findall(r'\b\w+\b', intro)) / 2.4, 1) if intro else 4.0, "order": 2},
            {"segment_name": "main_story", "text": main_story, "est_seconds": round(len(re.findall(r'\b\w+\b', main_story)) / 2.4, 1), "order": 3},
            {"segment_name": "interesting_detail", "text": detail, "est_seconds": round(len(re.findall(r'\b\w+\b', detail)) / 2.4, 1) if detail else 6.0, "order": 4},
            {"segment_name": "conclusion", "text": conclusion, "est_seconds": round(len(re.findall(r'\b\w+\b', conclusion)) / 2.4, 1), "order": 5},
            {"segment_name": "call_to_action", "text": cta, "est_seconds": 3.0 if cta else 0.0, "order": 6},
        ]

        visual_directions = raw_script_data.get("visual_directions") or []

        # Step 5: Run Script Validation
        validation_results = script_validator.validate_script(
            script_data=raw_script_data,
            duration_target_sec=duration_target_sec,
            is_rumour=bool(topic.is_rumour)
        )

        # Step 6: Policy Intelligence Evaluation
        policy_warnings = research_policy_filter.evaluate_topic_policies(
            db=db,
            title=topic.title,
            category=topic.category,
            is_rumour=bool(topic.is_rumour),
            summary=full_narration
        )

        # Screen visual directions for copyright video compliance
        v_text_combined = " ".join([v.get("visual_description", "") for v in visual_directions]).lower()
        if any(term in v_text_combined for term in ["broadcast", "tv footage", "sky sports clip", "match stream"]):
            policy_warnings.append({
                "category": "copyright_fair_use",
                "severity": "caution",
                "title": "Visual Asset Copyright Notice",
                "notice": "Visual directions suggested broadcast video assets.",
                "guidance": "Video Production engine MUST replace TV match footage with animated 2D pitch diagrams, stat radar graphics, or licensed photo stills."
            })

        # Step 7: Preserve source references
        script_sources = []
        if topic.sources:
            for s in topic.sources:
                if isinstance(s, dict):
                    script_sources.append({
                        "name": s.get("name", "Reputable Sports Source"),
                        "url": s.get("url", ""),
                        "pub_date": str(s.get("pub_date", "")),
                        "claim": topic.title
                    })
                elif isinstance(s, str):
                    script_sources.append({
                        "name": "Football Source",
                        "url": s,
                        "pub_date": str(datetime.now(timezone.utc)),
                        "claim": topic.title
                    })

        # Step 8: Persist to SQLite
        script_record = Script(
            topic_id=topic.id,
            title=f"Script: {topic.title}",
            hook=hook,
            introduction=intro,
            main_story=main_story,
            interesting_detail=detail,
            conclusion=conclusion,
            call_to_action=cta,
            full_narration=full_narration,
            duration_target_sec=duration_target_sec,
            estimated_duration_sec=est_duration,
            word_count=word_count,
            speaking_rate_wpm=145,
            tone=tone,
            version=1,
            is_current=1,
            approval_status="draft",
            segments=segments,
            visual_directions=visual_directions,
            sources=script_sources,
            is_rumour=topic.is_rumour,
            verification_status=topic.verification_status,
            validation_results=validation_results,
            policy_warnings=policy_warnings
        )
        db.add(script_record)

        # Mark research topic as used
        topic.is_used = 1
        db.commit()
        db.refresh(script_record)

        return script_record

    async def _call_ollama_for_script(
        self,
        topic: ResearchTopic,
        duration_target_sec: int,
        target_words: int,
        tone: str,
        instructions: Optional[str] = None
    ) -> Optional[Dict[str, Any]]:
        """
        Sends structured JSON prompt to local Ollama instance and validates JSON schema.
        """
        entity = topic.primary_entity or "Football Star"
        claims_text = "\n".join([f"- {c['claim']}" for c in (topic.claim_evidence or [])[:3]])
        rumour_guidance = (
            "IMPORTANT: This story contains UNCONFIRMED TRANSFER RUMOURS / SPECULATION. "
            "You MUST qualify all claims with phrases like 'According to reports', 'Sources indicate', or 'Negotiations are reportedly ongoing'. "
            "NEVER state that a transfer is confirmed, done, or signed."
            if topic.is_rumour else
            "All claims are verified facts. Present the story confidently without inventing unverified quotes or statistics."
        )

        prompt = f"""You are a professional football scriptwriter creating a high-retention short-form video script for YouTube Shorts, Instagram Reels, and TikTok.

Story Information:
- Title: {topic.title}
- Competition: {topic.competition}
- Category: {topic.category}
- Key Subject: {entity}
- Summary: {topic.summary}
- Verified Claims:
{claims_text}
- Rumour Guidance: {rumour_guidance}
- Target Duration: {duration_target_sec} seconds (Target Word Count: exactly {target_words} words, +/- 10 words)
- Tone: {tone}
{f"- Special Creative Instructions: {instructions}" if instructions else ""}

Guidelines:
1. Hook (First 3 seconds, max 15 words): Must immediately grab football fans without generic clichés like "In this video" or "Welcome back".
2. Introduction: Give instant context in one natural sentence.
3. Main Story: Engaging, conversational football storytelling. No robotic phrases or fake suspense.
4. Interesting Detail: Include an important tactical, statistical, or verified factual detail.
5. Conclusion: A punchy, memorable conclusion.
6. Call to Action: Short and conversational question for viewers.
7. Visual Directions: For EVERY segment, provide a non-copyright visual instruction (use 2D tactical pitch diagrams, stat radar badges, kinetic typography, player photos). NEVER recommend raw TV match broadcast video footage.

Return ONLY a valid JSON object matching this schema:
{{
  "hook": "Opening 3-second hook line",
  "introduction": "Brief context line",
  "main_story": "The core storytelling narration body",
  "interesting_detail": "Surprising verified stat or tactical detail",
  "conclusion": "Punchy ending sentence",
  "call_to_action": "Engaging viewer question",
  "full_narration": "The full spoken voiceover text combining all segments",
  "segments": [
    {{"segment_name": "hook", "text": "...", "est_seconds": 3.0, "order": 1}},
    {{"segment_name": "intro", "text": "...", "est_seconds": 5.0, "order": 2}},
    {{"segment_name": "main_story", "text": "...", "est_seconds": 12.0, "order": 3}},
    {{"segment_name": "interesting_detail", "text": "...", "est_seconds": 6.0, "order": 4}},
    {{"segment_name": "conclusion", "text": "...", "est_seconds": 6.0, "order": 5}},
    {{"segment_name": "call_to_action", "text": "...", "est_seconds": 3.0, "order": 6}}
  ],
  "visual_directions": [
    {{
      "segment_idx": 1,
      "narration_text": "...",
      "visual_type": "Kinetic Typography & High-Contrast Portrait",
      "visual_description": "Artistic visual description with no raw broadcast video",
      "on_screen_text": "CAPTION OVERLAY",
      "transition": "Fast zoom with whoosh sound",
      "approx_duration_sec": 3.0
    }}
  ]
}}
"""
        payload = {
            "model": settings.OLLAMA_MODEL,
            "prompt": prompt,
            "stream": False,
            "format": "json"
        }

        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                f"{settings.OLLAMA_BASE_URL.rstrip('/')}/api/generate",
                json=payload
            )
            if response.status_code == 200:
                raw_json = response.json().get("response", "")
                data = json.loads(raw_json)
                if isinstance(data, dict) and "hook" in data and "main_story" in data:
                    return data

        return None

    async def regenerate_script(
        self,
        db: Session,
        script_id: int,
        duration_target_sec: Optional[int] = None,
        tone: Optional[str] = None,
        instructions: Optional[str] = None,
        force_heuristic: bool = False
    ) -> Script:
        """
        Regenerates a script, archiving the previous revision to ScriptVersion.
        """
        script = db.query(Script).filter(Script.id == script_id).first()
        if not script:
            raise ValueError(f"Script with ID {script_id} not found.")

        topic = db.query(ResearchTopic).filter(ResearchTopic.id == script.topic_id).first()
        if not topic:
            raise ValueError(f"Underlying research topic ID {script.topic_id} not found.")

        # Save previous version revision
        version_record = ScriptVersion(
            script_id=script.id,
            version_number=script.version,
            hook=script.hook,
            full_narration=script.full_narration,
            duration_target_sec=script.duration_target_sec,
            word_count=script.word_count,
            segments=script.segments,
            visual_directions=script.visual_directions,
            regeneration_reason=instructions or "User requested script regeneration"
        )
        db.add(version_record)

        target_duration = duration_target_sec or script.duration_target_sec
        target_tone = tone or script.tone

        # Generate new script draft
        raw_script_data: Optional[Dict[str, Any]] = None
        if not force_heuristic:
            try:
                status_info = await ollama_service.check_status()
                if status_info.get("available"):
                    target_words = {30: 70, 45: 110, 60: 150}.get(target_duration, 110)
                    raw_script_data = await self._call_ollama_for_script(
                        topic=topic,
                        duration_target_sec=target_duration,
                        target_words=target_words,
                        tone=target_tone,
                        instructions=instructions
                    )
            except Exception as exc:
                logger.warning("Regeneration error with Ollama: %s. Using template fallback.", exc)

        if not raw_script_data:
            raw_script_data = script_template_engine.generate_heuristic_script(
                title=topic.title,
                category=topic.category,
                primary_entity=topic.primary_entity or "Football Star",
                summary=topic.summary or topic.title,
                claim_evidence=topic.claim_evidence or [],
                duration_target_sec=target_duration,
                is_rumour=bool(topic.is_rumour),
                tone=target_tone
            )

        # Update script fields
        script.hook = raw_script_data.get("hook", "").strip()
        script.introduction = raw_script_data.get("introduction", "").strip()
        script.main_story = raw_script_data.get("main_story", "").strip()
        script.interesting_detail = raw_script_data.get("interesting_detail", "").strip()
        script.conclusion = raw_script_data.get("conclusion", "").strip()
        script.call_to_action = raw_script_data.get("call_to_action", "").strip()

        full_narration = raw_script_data.get("full_narration", "")
        if not full_narration:
            parts = [p for p in [script.hook, script.introduction, script.main_story, script.interesting_detail, script.conclusion, script.call_to_action] if p]
            full_narration = " ".join(parts).strip()
        script.full_narration = full_narration

        words = re.findall(r"\b\w+\b", full_narration)
        script.word_count = len(words)
        script.estimated_duration_sec = round(script.word_count / 2.4, 1)
        script.duration_target_sec = target_duration
        script.tone = target_tone
        script.version += 1
        script.approval_status = "draft"
        script.segments = raw_script_data.get("segments") or []
        script.visual_directions = raw_script_data.get("visual_directions") or []

        # Re-validate
        script.validation_results = script_validator.validate_script(
            script_data=raw_script_data,
            duration_target_sec=target_duration,
            is_rumour=bool(topic.is_rumour)
        )

        db.commit()
        db.refresh(script)
        return script

    def get_scripts(
        self,
        db: Session,
        topic_id: Optional[int] = None,
        approval_status: Optional[str] = None,
        duration_sec: Optional[int] = None,
        limit: int = 50
    ) -> List[Script]:
        """Queries generated scripts with flexible filters."""
        query = db.query(Script)
        if topic_id:
            query = query.filter(Script.topic_id == topic_id)
        if approval_status and approval_status.lower() != "all":
            query = query.filter(Script.approval_status == approval_status.lower())
        if duration_sec:
            query = query.filter(Script.duration_target_sec == duration_sec)

        return query.order_by(Script.created_at.desc()).limit(limit).all()

    def update_script_status(
        self,
        db: Session,
        script_id: int,
        approval_status: str,
        notes: Optional[str] = None
    ) -> Optional[Script]:
        """Approves or rejects a generated script."""
        script = db.query(Script).filter(Script.id == script_id).first()
        if not script:
            return None
        script.approval_status = approval_status.lower()
        if notes:
            script.approval_notes = notes
        db.commit()
        db.refresh(script)
        return script

    def get_script_sources(self, db: Session, script_id: int) -> Optional[Dict[str, Any]]:
        """Retrieves sources and verified claims for a script."""
        script = db.query(Script).filter(Script.id == script_id).first()
        if not script:
            return None

        topic = db.query(ResearchTopic).filter(ResearchTopic.id == script.topic_id).first()
        return {
            "script_id": script.id,
            "topic_id": script.topic_id,
            "is_rumour": script.is_rumour,
            "verification_status": script.verification_status,
            "sources": script.sources or [],
            "claim_evidence": topic.claim_evidence if topic else []
        }


script_generator = ScriptGeneratorService()
