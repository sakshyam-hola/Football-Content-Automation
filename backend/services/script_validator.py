"""
FootyFlow AI - Script Validator (Phase 4)
Validates script length, speaking pacing, structural completeness, robotic phrase elimination,
fact and rumour qualification compliance, and visual direction pairing.
"""
import re
from typing import Dict, Any, List

# Robotic, repetitive, or cliché phrases that detract from high-retention vertical content
CLICHE_PHRASES = [
    "in this video",
    "welcome back to the channel",
    "today we are going to look at",
    "today we will look at",
    "make sure to smash that like button",
    "don't forget to like and subscribe",
    "let's dive into",
    "without further ado",
    "as an ai language model",
    "in conclusion,",
    "to sum it up,",
    "first of all,",
]

# Required qualification vocabulary for transfer gossip & speculation
SPECULATION_QUALIFIERS = [
    "report", "rumour", "speculation", "links", "linked",
    "monitoring", "interest", "talks", "claims", "sources", "alleged", "potential"
]

# Misleading words that must NEVER be used for transfer speculation
FORBIDDEN_CONFIRMATION_PHRASES = [
    "officially signed",
    "done deal confirmed",
    "has completed his transfer",
    "has officially joined",
    "contract signed and sealed",
    "here we go confirmed",
]


class ScriptValidator:
    """
    Validates generated football scripts for timing, structure, natural tone, and fact fidelity.
    """

    def validate_script(
        self,
        script_data: Dict[str, Any],
        duration_target_sec: int,
        is_rumour: bool = False
    ) -> Dict[str, Any]:
        """
        Runs comprehensive validation checks on generated script structure and content.
        Returns validation dictionary: {passed: bool, checks: {...}, warnings: [...], errors: [...]}
        """
        checks: Dict[str, bool] = {}
        warnings: List[str] = []
        errors: List[str] = []

        # 1. Structural Completeness Check
        required_keys = ["hook", "main_story", "conclusion"]
        has_required = all(bool(script_data.get(k, "").strip()) for k in required_keys)
        checks["required_segments_present"] = has_required
        if not has_required:
            errors.append("Script is missing core segments (hook, main_story, or conclusion).")

        # 2. Word Count & Duration Pacing Check
        full_text = script_data.get("full_narration", "")
        if not full_text:
            # Reconstruct from segments if needed
            full_text = " ".join([
                script_data.get("hook", ""),
                script_data.get("introduction", ""),
                script_data.get("main_story", ""),
                script_data.get("interesting_detail", ""),
                script_data.get("conclusion", ""),
                script_data.get("call_to_action", "")
            ]).strip()

        words = [w for w in re.findall(r"\b\w+\b", full_text)]
        word_count = len(words)
        
        # Pacing: ~145 words per minute = ~2.4 words per second
        # Tolerances by target duration
        target_bounds = {
            30: (45, 90),     # Ideal ~65-75 words
            45: (80, 135),    # Ideal ~100-115 words
            60: (120, 185)    # Ideal ~140-160 words
        }
        min_words, max_words = target_bounds.get(duration_target_sec, (70, 140))
        
        duration_in_bounds = min_words <= word_count <= max_words
        checks["duration_pacing_valid"] = duration_in_bounds
        if word_count < min_words:
            warnings.append(f"Script word count ({word_count} words) is below recommended minimum for {duration_target_sec}s ({min_words} words).")
        elif word_count > max_words:
            warnings.append(f"Script word count ({word_count} words) exceeds recommended maximum for {duration_target_sec}s ({max_words} words). Pacing may feel rushed.")

        # 3. 3-Second Hook Impact Check
        hook = script_data.get("hook", "").strip()
        hook_words = len(re.findall(r"\b\w+\b", hook))
        # 3-second hook should typically be between 5 and 18 words
        hook_valid = 4 <= hook_words <= 20
        checks["hook_duration_valid"] = hook_valid
        if hook_words > 20:
            warnings.append(f"Hook is too wordy ({hook_words} words). Vertical viewers decide to swipe within 3 seconds (~10-15 words).")

        # 4. Robotic / Cliché Phrases Filter
        text_lower = full_text.lower()
        found_cliches = [c for c in CLICHE_PHRASES if c in text_lower]
        checks["conversational_tone"] = len(found_cliches) == 0
        if found_cliches:
            warnings.append(f"Detected robotic or cliché phrases: {', '.join(found_cliches)}. Recommend natural human storytelling.")

        # 5. Rumour & Transfer Speculation Compliance
        if is_rumour:
            has_qualifier = any(q in text_lower for q in SPECULATION_QUALIFIERS)
            checks["speculation_qualified"] = has_qualifier
            if not has_qualifier:
                warnings.append("Transfer gossip/speculation lacks qualification phrases (e.g. 'according to reports', 'sources indicate').")

            found_false_confirms = [f for f in FORBIDDEN_CONFIRMATION_PHRASES if f in text_lower]
            checks["no_false_confirmations"] = len(found_false_confirms) == 0
            if found_false_confirms:
                errors.append(f"Unconfirmed rumour contains false confirmation statement: '{found_false_confirms[0]}'. Never present rumours as signed deals.")
        else:
            checks["speculation_qualified"] = True
            checks["no_false_confirmations"] = True

        # 6. Visual Directions Completeness Check
        v_dirs = script_data.get("visual_directions", [])
        has_visuals = isinstance(v_dirs, list) and len(v_dirs) >= 3
        checks["visual_directions_complete"] = has_visuals
        if not has_visuals:
            warnings.append("Visual directions are incomplete or have fewer than 3 scene prompts.")

        # Determine overall pass status
        passed = len(errors) == 0

        return {
            "passed": passed,
            "word_count": word_count,
            "estimated_seconds": round(word_count / 2.4, 1),
            "checks": checks,
            "warnings": warnings,
            "errors": errors
        }


script_validator = ScriptValidator()
