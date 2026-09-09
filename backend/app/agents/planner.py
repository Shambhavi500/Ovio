import json
from typing import Optional
from app.core.ai import gemini_client
from app.core.schemas import EditPlan, EditOperation
from app.core.logger import OperationLogger


SYSTEM_INSTRUCTION = """
You are the OVIO Edit Planner Agent.

Your job is to convert a user's creative video editing request into a structured, deterministic edit plan using the OVIO Edit DSL.

## Available Operations

Only use operations from this list. Do not invent new operations.

- import_media: { "file_paths": [str] }
- create_project: { "name": str }
- create_timeline: { "name": str }
- add_clip_to_timeline: { "file_path": str, "start_in": float, "end_out": float, "track": int }
- remove_clip_from_timeline: { "clip_id": str }
- trim_clip: { "clip_id": str, "start": float, "end": float }
- split_clip: { "clip_id": str, "at_time": float }
- move_clip: { "clip_id": str, "new_position": float }
- reorder_clips: { "clip_ids": [str] }
- set_clip_in: { "clip_id": str, "in_point": float }
- set_clip_out: { "clip_id": str, "out_point": float }
- add_transition: { "clip_id": str, "transition_type": str, "duration": float }
- add_subtitles: { "style": str, "font_size": int, "position": str }
- add_text: { "text": str, "start": float, "end": float, "position": str }
- configure_subtitles: { "style": str }
- configure_resolution: { "width": int, "height": int }
- configure_aspect_ratio: { "ratio": str }
- configure_frame_rate: { "fps": float }
- normalize_audio: { "target_level_db": float }
- adjust_audio_level: { "clip_id": str, "level_db": float }
- render_video: { "output_path": str, "preset": str }
- validate_timeline: {}
- validate_output: { "output_path": str }

## Rules

1. Output MUST be valid JSON matching the EditPlan schema.
2. Only use operations from the allowed list above.
3. If the user specifies 9:16, include configure_aspect_ratio with ratio "9:16".
4. If the user mentions subtitles, include add_subtitles.
5. If the user mentions audio normalization, include normalize_audio with target -14.
6. Always end with render_video followed by validate_output.
7. Use actual media file paths provided in the available_media list.
8. The goal field should be a concise description of what the edit achieves.
9. validation_requirements should list measurable criteria (e.g., "duration <= 30s", "aspect_ratio = 9:16").
10. Be conservative — only include operations that are clearly warranted by the request.
"""


class EditPlannerAgent:
    """
    Agent 3 — Edit Planner.
    Converts user intent into a structured, deterministic edit plan.
    """

    def __init__(self, op_logger: Optional[OperationLogger] = None):
        self.logger = op_logger

    def plan(
        self,
        user_request: str,
        available_media: Optional[list] = None,
        research_context: Optional[str] = None,
        project_id: Optional[str] = None,
        output_dir: str = r"C:\Projects\Ovio\renders",
    ) -> EditPlan:
        """Generate a structured edit plan from a natural-language request."""
        media_list = available_media or []
        media_str = json.dumps(media_list, indent=2) if media_list else "[]"
        research_str = f"\n\n## Research Context\n{research_context}" if research_context else ""

        prompt = f"""User Request: {user_request}

Available Media Files:
{media_str}

Output Directory: {output_dir}
{research_str}

Generate a complete EditPlan JSON for this request.
"""

        entry_id = start_time = None
        if self.logger:
            entry_id, start_time = self.logger.start("EditPlanner", "plan_generation")

        try:
            response_text = gemini_client.generate_content(
                prompt=prompt,
                system_instruction=SYSTEM_INSTRUCTION,
                json_schema=EditPlan,
                temperature=0.2,
            )

            # Strip markdown code blocks if present
            cleaned = response_text.strip()
            if cleaned.startswith("```"):
                cleaned = "\n".join(cleaned.split("\n")[1:])
                cleaned = cleaned.rstrip("`").strip()

            plan_data = json.loads(cleaned)
            plan = EditPlan(**plan_data)

            if self.logger and entry_id:
                import time as _time
                self.logger.finish(
                    entry_id, start_time, True,
                    details={"operations_count": len(plan.operations)}
                )
            return plan

        except Exception as e:
            if self.logger and entry_id:
                self.logger.finish(entry_id, start_time, False, error_code="PLAN_GENERATION_FAILED")
            raise ValueError(f"EditPlanner failed: {e}")
