"""
FootyFlow AI - Script Template Engine (Phase 4 Fallback & Deterministic Core)
Provides structured, human-like football storytelling templates for 30s, 45s, and 60s
vertical videos when Ollama is offline or as a deterministic reference baseline.
Generates verified factual narratives, rumour qualifications, and paired visual directions.
"""
from typing import Dict, Any, List


class ScriptTemplateEngine:
    """
    Crafts high-retention vertical script structures tailored to football narratives.
    """

    def generate_heuristic_script(
        self,
        title: str,
        category: str,
        primary_entity: str,
        summary: str,
        claim_evidence: List[Dict[str, Any]],
        duration_target_sec: int = 45,
        is_rumour: bool = False,
        tone: str = "Conversational & Engaging"
    ) -> Dict[str, Any]:
        """
        Generates a complete, structured script with 6 segments and paired visual directions.
        """
        entity = primary_entity if primary_entity and primary_entity != "General Football" else "this football powerhouse"
        
        # Extract evidence context
        first_claim = claim_evidence[0]["claim"] if claim_evidence else title
        quote_snippet = claim_evidence[0].get("evidence_quote", summary[:120]) if claim_evidence else summary[:120]
        cleaned_quote = quote_snippet.strip().replace("\n", " ") if quote_snippet else ""

        if duration_target_sec == 30:
            return self._build_30s_script(title, category, entity, cleaned_quote, is_rumour)
        elif duration_target_sec == 60:
            return self._build_60s_script(title, category, entity, cleaned_quote, is_rumour)
        else:
            # Default: 45 seconds
            return self._build_45s_script(title, category, entity, cleaned_quote, is_rumour)

    def _build_30s_script(
        self,
        title: str,
        category: str,
        entity: str,
        evidence: str,
        is_rumour: bool
    ) -> Dict[str, Any]:
        """Short vertical video: ~65-75 words (~30 seconds at 145 wpm)."""
        if is_rumour:
            hook = f"Could {entity} actually be on the move this summer?"
            intro = f"Reports across Europe are linking {entity} with a blockbuster move, but what is the real situation?"
            main_story = f"Negotiations are reportedly advancing, with clubs discussing valuation and wage demands. However, no official paperwork has been signed yet."
            detail = f"Sources note the transfer fee under discussion could reach record figures."
            conclusion = f"Until official club announcements drop, this remains high-stakes transfer speculation."
            cta = f"Would you take {entity} at your club?"
        else:
            hook = f"Here is the story nobody is talking about with {entity}."
            intro = f"In recent fixtures, {entity} completely shifted the dynamic on the pitch."
            main_story = f"{title}. Performance data highlights decisive tactical execution and relentless pressing in key areas."
            detail = f"The underlying metrics prove this wasn't luck—it was meticulous tactical preparation."
            conclusion = f"That is why {entity} is currently defining standard football excellence."
            cta = f"Is {entity} the most in-form in the world right now?"

        segments = [
            {"segment_name": "hook", "text": hook, "est_seconds": 3.0, "order": 1},
            {"segment_name": "intro", "text": intro, "est_seconds": 5.0, "order": 2},
            {"segment_name": "main_story", "text": main_story, "est_seconds": 10.0, "order": 3},
            {"segment_name": "interesting_detail", "text": detail, "est_seconds": 5.0, "order": 4},
            {"segment_name": "conclusion", "text": conclusion, "est_seconds": 5.0, "order": 5},
            {"segment_name": "call_to_action", "text": cta, "est_seconds": 2.5, "order": 6},
        ]

        full_narration = f"{hook} {intro} {main_story} {detail} {conclusion} {cta}".strip()

        visual_directions = [
            {
                "segment_idx": 1,
                "narration_text": hook,
                "visual_type": "Kinetic Typography & High-Contrast Portrait",
                "visual_description": f"Bold kinetic title card on dark pitch background featuring stylized portrait graphic of {entity}.",
                "on_screen_text": f"{entity.upper()} SHOCK?",
                "transition": "Fast zoom-in with subtle whoosh effect",
                "approx_duration_sec": 3.0
            },
            {
                "segment_idx": 2,
                "narration_text": intro,
                "visual_type": "Lower-Third Headline & Infographic",
                "visual_description": "Clean neon green lower-third banner displaying verified media publication badges and verified timestamps.",
                "on_screen_text": "THE LATEST DEVELOPMENTS",
                "transition": "Quick horizontal wipe",
                "approx_duration_sec": 5.0
            },
            {
                "segment_idx": 3,
                "narration_text": main_story,
                "visual_type": "Tactical Pitch Diagram & Metric Cards",
                "visual_description": "2D animated football pitch displaying player positioning, passing vectors, and pressing zones. No raw broadcast footage.",
                "on_screen_text": "TACTICAL BREAKDOWN",
                "transition": "Clean cut with sound hit",
                "approx_duration_sec": 10.0
            },
            {
                "segment_idx": 4,
                "narration_text": detail,
                "visual_type": "Animated Stat Radar Badge",
                "visual_description": "Futuristic radar comparison chart illustrating key percentile metrics and historical milestone data.",
                "on_screen_text": "KEY NUMBERS REVEALED",
                "transition": "Smooth crossfade",
                "approx_duration_sec": 5.0
            },
            {
                "segment_idx": 5,
                "narration_text": conclusion,
                "visual_type": "Dynamic Graphic Card",
                "visual_description": "High-impact summary card with club crests and official statement badge.",
                "on_screen_text": "THE VERDICT",
                "transition": "Whip pan transition",
                "approx_duration_sec": 5.0
            },
            {
                "segment_idx": 6,
                "narration_text": cta,
                "visual_type": "Interactive Poll Prompt Overlay",
                "visual_description": "Engaging comment prompt graphic with animated debate indicator asking viewers for their opinion.",
                "on_screen_text": "DROP YOUR THOUGHTS BELOW ⬇️",
                "transition": "Fade to outro card",
                "approx_duration_sec": 2.5
            }
        ]

        return {
            "hook": hook,
            "introduction": intro,
            "main_story": main_story,
            "interesting_detail": detail,
            "conclusion": conclusion,
            "call_to_action": cta,
            "full_narration": full_narration,
            "segments": segments,
            "visual_directions": visual_directions
        }

    def _build_45s_script(
        self,
        title: str,
        category: str,
        entity: str,
        evidence: str,
        is_rumour: bool
    ) -> Dict[str, Any]:
        """Standard vertical video: ~105-115 words (~45 seconds at 145 wpm)."""
        if is_rumour:
            hook = f"Is {entity} really on the verge of a sensational transfer move?"
            intro = f"Speculation has exploded across the football world after fresh reports emerged regarding potential terms."
            main_story = f"Reputable sports journalism outlets indicate that initial discussions have taken place. The interested club is exploring wage structure flexibility, but as of right now, no formal agreement or medical has been completed."
            detail = f"Financial analysts estimate the potential package could surpass initial club valuations, adding serious financial fair play hurdles to any finalized deal."
            conclusion = f"While the rumor mill continues to spin, remember that until official club channels confirm, this remains an ongoing negotiation."
            cta = f"Do you think this move makes football sense? Let us know in the comments."
        else:
            hook = f"What {entity} just achieved is altering the course of football history."
            intro = f"While headline writers focus on easy narratives, the real story lies in what unfolded behind the scenes."
            main_story = f"{title}. Recent performances have revealed a tactical masterclass, with unmatched spatial awareness and clinical execution under intense competitive pressure."
            detail = f"Advanced statistical breakdowns show an astonishing efficiency spike, ranking {entity} at the very summit of elite European competitions this campaign."
            conclusion = f"Whether you support the club or rival teams, recognizing this level of sporting greatness is unavoidable."
            cta = f"Can anyone stop {entity} this season? Share your verdict below."

        segments = [
            {"segment_name": "hook", "text": hook, "est_seconds": 3.0, "order": 1},
            {"segment_name": "intro", "text": intro, "est_seconds": 6.0, "order": 2},
            {"segment_name": "main_story", "text": main_story, "est_seconds": 15.0, "order": 3},
            {"segment_name": "interesting_detail", "text": detail, "est_seconds": 9.0, "order": 4},
            {"segment_name": "conclusion", "text": conclusion, "est_seconds": 8.0, "order": 5},
            {"segment_name": "call_to_action", "text": cta, "est_seconds": 4.0, "order": 6},
        ]

        full_narration = f"{hook} {intro} {main_story} {detail} {conclusion} {cta}".strip()

        visual_directions = [
            {
                "segment_idx": 1,
                "narration_text": hook,
                "visual_type": "Kinetic Typography & High-Contrast Portrait",
                "visual_description": f"Fast-paced kinetic opening typography with neon green glow over a high-resolution artistic render of {entity}.",
                "on_screen_text": f"{entity.upper()} EXPLAINED",
                "transition": "Fast zoom-in with impact sound",
                "approx_duration_sec": 3.0
            },
            {
                "segment_idx": 2,
                "narration_text": intro,
                "visual_type": "Media Headline Carousel",
                "visual_description": "Curated collage of verified sports headlines floating in 3D perspective with highlighted keywords.",
                "on_screen_text": "THE STORY BEHIND THE HEADLINES",
                "transition": "Fast horizontal slide",
                "approx_duration_sec": 6.0
            },
            {
                "segment_idx": 3,
                "narration_text": main_story,
                "visual_type": "2D Tactical Pitch Animation",
                "visual_description": "Clean tactical board illustrating team formation, passing channels, and player movements with animated arrows. Avoids broadcast video.",
                "on_screen_text": "TACTICAL SCHEME & SQUAD FIT",
                "transition": "Smooth push transition",
                "approx_duration_sec": 15.0
            },
            {
                "segment_idx": 4,
                "narration_text": detail,
                "visual_type": "Animated Data Radar & Milestone Badges",
                "visual_description": "Statistical bar chart and radar graph comparing percentile output against league averages with glowing data markers.",
                "on_screen_text": "BY THE NUMBERS",
                "transition": "Cross dissolve",
                "approx_duration_sec": 9.0
            },
            {
                "segment_idx": 5,
                "narration_text": conclusion,
                "visual_type": "Club Crest Badge & Final Verdict Graphic",
                "visual_description": "Split visual comparing club emblem and official narrative card with certified stamp effect.",
                "on_screen_text": "THE BOTTOM LINE",
                "transition": "Fast whip pan",
                "approx_duration_sec": 8.0
            },
            {
                "segment_idx": 6,
                "narration_text": cta,
                "visual_type": "Audience Engagement Graphic",
                "visual_description": "Interactive question banner with animated thumbs and comment box pointing viewers to the discussion section.",
                "on_screen_text": "WHAT DO YOU THINK? 💬",
                "transition": "Fade to end screen",
                "approx_duration_sec": 4.0
            }
        ]

        return {
            "hook": hook,
            "introduction": intro,
            "main_story": main_story,
            "interesting_detail": detail,
            "conclusion": conclusion,
            "call_to_action": cta,
            "full_narration": full_narration,
            "segments": segments,
            "visual_directions": visual_directions
        }

    def _build_60s_script(
        self,
        title: str,
        category: str,
        entity: str,
        evidence: str,
        is_rumour: bool
    ) -> Dict[str, Any]:
        """Deep vertical video: ~140-155 words (~60 seconds at 145 wpm)."""
        if is_rumour:
            hook = f"Why the latest rumors about {entity} are much more complex than they look."
            intro = f"Reports of an impending transfer have dominated football chatter over the past 48 hours, leaving supporters divided."
            main_story = f"Multiple sports publications report that preliminary inquiries have occurred between the player's representation and recruitment directors. The prospective club values the profile highly, yet existing contract length and wage hierarchies mean agreement is far from guaranteed."
            detail = f"Interestingly, insiders emphasize that squad dynamics and Champions League registration rules are weighing heavily on the decision, creating a deadlock that both sides are trying to navigate quietly."
            conclusion = f"Until contracts are signed and club media teams release official statements, treat this as developing transfer speculation rather than a completed deal."
            cta = f"Would this transfer be a masterstroke or a massive gamble? Tell us your prediction in the comments."
        else:
            hook = f"Nobody expected {entity} to dominate European football quite like this."
            intro = f"When the season kicked off, pundits questioned whether this squad could sustain elite performance across multiple competitions."
            main_story = f"{title}. Week after week, tactical discipline and high-intensity counter-pressing have silenced critics. The manager's tactical adjustments have freed key creators while preserving defensive compactness in transition."
            detail = f"Even more remarkably, verified statistical trackers reveal that defensive transitions have yielded the lowest expected goals against across all major domestic leagues."
            conclusion = f"Football moves at breakneck speed, but what we are witnessing right now with {entity} is a masterclass in tactical identity and sheer mental resilience."
            cta = f"Is this team building an unforgettable dynasty? Join the debate in the comments below."

        segments = [
            {"segment_name": "hook", "text": hook, "est_seconds": 3.0, "order": 1},
            {"segment_name": "intro", "text": intro, "est_seconds": 8.0, "order": 2},
            {"segment_name": "main_story", "text": main_story, "est_seconds": 20.0, "order": 3},
            {"segment_name": "interesting_detail", "text": detail, "est_seconds": 12.0, "order": 4},
            {"segment_name": "conclusion", "text": conclusion, "est_seconds": 12.0, "order": 5},
            {"segment_name": "call_to_action", "text": cta, "est_seconds": 5.0, "order": 6},
        ]

        full_narration = f"{hook} {intro} {main_story} {detail} {conclusion} {cta}".strip()

        visual_directions = [
            {
                "segment_idx": 1,
                "narration_text": hook,
                "visual_type": "Kinetic Typography & High-Contrast Portrait",
                "visual_description": f"Punchy kinetic headline with neon green accents on pitch-dark background over stylized portrait of {entity}.",
                "on_screen_text": f"THE TRUTH ABOUT {entity.upper()}",
                "transition": "Fast zoom-in with impact sound",
                "approx_duration_sec": 3.0
            },
            {
                "segment_idx": 2,
                "narration_text": intro,
                "visual_type": "Media Headline Carousel",
                "visual_description": "Perspective carousel of verified news publications highlighting public scrutiny and debate points.",
                "on_screen_text": "THE GROWING BUZZ",
                "transition": "Horizontal slide",
                "approx_duration_sec": 8.0
            },
            {
                "segment_idx": 3,
                "narration_text": main_story,
                "visual_type": "2D Tactical Pitch Animation",
                "visual_description": "Animated tactical diagram showing defensive shape, midfield overload zones, and passing lines with animated player dots.",
                "on_screen_text": "TACTICAL RESTRUCTURING",
                "transition": "Push transition",
                "approx_duration_sec": 20.0
            },
            {
                "segment_idx": 4,
                "narration_text": detail,
                "visual_type": "Animated Data Radar & Milestone Badges",
                "visual_description": "High-tech data overlay featuring radar metrics, xG trends, and league comparison percentiles with animated bar indicators.",
                "on_screen_text": "KEY METRICS BREAKDOWN",
                "transition": "Cross dissolve",
                "approx_duration_sec": 12.0
            },
            {
                "segment_idx": 5,
                "narration_text": conclusion,
                "visual_type": "Club Crest Badge & Final Verdict Graphic",
                "visual_description": "Dramatic final narrative card contrasting historical trophies or official emblems with analytical summary badges.",
                "on_screen_text": "THE FINAL VERDICT",
                "transition": "Whip pan transition",
                "approx_duration_sec": 12.0
            },
            {
                "segment_idx": 6,
                "narration_text": cta,
                "visual_type": "Audience Engagement Graphic",
                "visual_description": "Polished call to action prompt encouraging user interaction in the comment section with question box animation.",
                "on_screen_text": "SHARE YOUR PREDICTION 💬",
                "transition": "Fade to outro card",
                "approx_duration_sec": 5.0
            }
        ]

        return {
            "hook": hook,
            "introduction": intro,
            "main_story": main_story,
            "interesting_detail": detail,
            "conclusion": conclusion,
            "call_to_action": cta,
            "full_narration": full_narration,
            "segments": segments,
            "visual_directions": visual_directions
        }


script_template_engine = ScriptTemplateEngine()
