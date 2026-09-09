import os
from pathlib import Path
from typing import Optional
from app.core.schemas import EditPlan, EditOperation
from app.core.logger import OperationLogger
from app.core.config import config


SUPPORTED_OPERATIONS = {
    "import_media", "create_project", "create_timeline",
    "add_clip_to_timeline", "remove_clip_from_timeline",
    "trim_clip", "split_clip", "move_clip", "reorder_clips",
    "set_clip_in", "set_clip_out", "add_transition",
    "add_subtitles", "add_text", "configure_subtitles",
    "configure_resolution", "configure_aspect_ratio", "configure_frame_rate",
    "normalize_audio", "adjust_audio_level",
    "render_video", "validate_timeline", "validate_output",
}

VALID_ASPECT_RATIOS = {"16:9", "9:16", "1:1", "4:3", "3:4", "21:9"}
VALID_PRESETS = {"H.264 Master", "YouTube 1080p", "Vimeo 1080p", "Instagram 1080p"}
MAX_DURATION = 3600.0  # 1 hour max


class PlanValidatorAgent:
    """
    Agent 5 — Plan Validator.
    Validates the edit plan before execution.
    Rejects unsafe or impossible plans.
    """

    def __init__(self, op_logger: Optional[OperationLogger] = None):
        self.logger = op_logger

    def validate(
        self,
        plan: EditPlan,
        available_media_paths: list[str],
    ) -> tuple[bool, list[str]]:
        """
        Validate the edit plan.
        Returns (passed: bool, errors: list[str]).
        """
        errors: list[str] = []

        entry_id = start_time = None
        if self.logger:
            entry_id, start_time = self.logger.start("PlanValidator", "validate_plan")

        # 1. Plan structure
        if not plan.goal:
            errors.append("Plan has no goal.")
        if not plan.operations:
            errors.append("Plan has no operations.")

        # 2. Duration
        if plan.target_duration is not None:
            if plan.target_duration <= 0:
                errors.append(f"Invalid target_duration: {plan.target_duration}")
            elif plan.target_duration > MAX_DURATION:
                errors.append(f"Target duration {plan.target_duration}s exceeds maximum {MAX_DURATION}s.")

        # 3. Aspect ratio
        if plan.aspect_ratio and plan.aspect_ratio not in VALID_ASPECT_RATIOS:
            errors.append(f"Unsupported aspect ratio: '{plan.aspect_ratio}'. Valid: {VALID_ASPECT_RATIOS}")

        # 4. Operations
        for i, op in enumerate(plan.operations):
            op_errors = self._validate_operation(op, i, available_media_paths)
            errors.extend(op_errors)

        # 5. Must end with render_video
        if plan.operations:
            last_ops = [op.operation for op in plan.operations[-3:]]
            if "render_video" not in last_ops:
                errors.append("Plan must include render_video operation.")

        passed = len(errors) == 0

        if self.logger and entry_id:
            self.logger.finish(
                entry_id, start_time, passed,
                error_code=None if passed else "VALIDATION_FAILED",
                details={"errors": errors, "operations_checked": len(plan.operations)},
            )

        return passed, errors

    def _validate_operation(
        self,
        op: EditOperation,
        index: int,
        available_media: list[str],
    ) -> list[str]:
        errors = []
        prefix = f"Operation[{index}] '{op.operation}'"

        # Supported?
        if op.operation not in SUPPORTED_OPERATIONS:
            errors.append(f"{prefix}: unsupported operation.")
            return errors

        params = op.parameters

        # Operation-specific validation
        if op.operation == "import_media":
            file_paths = params.get("file_paths", [])
            if not file_paths:
                errors.append(f"{prefix}: file_paths is required and must be non-empty.")
            for fp in file_paths:
                if not fp:
                    errors.append(f"{prefix}: empty file path in file_paths.")
                elif ".." in Path(fp).parts:
                    errors.append(f"{prefix}: path traversal detected in '{fp}'.")

        elif op.operation in ("trim_clip", "set_clip_in", "set_clip_out"):
            start = params.get("start", params.get("in_point"))
            end = params.get("end", params.get("out_point"))
            if start is not None and end is not None and start >= end:
                errors.append(f"{prefix}: start ({start}) must be < end ({end}).")
            if start is not None and start < 0:
                errors.append(f"{prefix}: start time cannot be negative.")

        elif op.operation == "add_clip_to_timeline":
            start_in = params.get("start_in", 0)
            end_out = params.get("end_out")
            if end_out is not None and start_in >= end_out:
                errors.append(f"{prefix}: start_in ({start_in}) must be < end_out ({end_out}).")

        elif op.operation == "configure_aspect_ratio":
            ratio = params.get("ratio", "")
            if ratio and ratio not in VALID_ASPECT_RATIOS:
                errors.append(f"{prefix}: unsupported ratio '{ratio}'. Valid: {VALID_ASPECT_RATIOS}")

        elif op.operation == "normalize_audio":
            level = params.get("target_level_db", -14)
            if not (-60 <= level <= 0):
                errors.append(f"{prefix}: target_level_db ({level}) must be between -60 and 0.")

        elif op.operation == "render_video":
            output = params.get("output_path", "")
            if not output:
                errors.append(f"{prefix}: output_path is required.")
            elif ".." in output:
                errors.append(f"{prefix}: path traversal in output_path.")

        return errors
