import os
import json

from typing import Optional, Callable
from app.core.ai import gemini_client
from app.core.schemas import MediaFile, MediaAnalysis
from app.core.logger import OperationLogger


SYSTEM_INSTRUCTION = """
You are the OVIO Media Analyst Agent.

Your job is to analyze video footage and extract structured metadata that will help the Edit Planner make intelligent decisions.

Given information about a media file (filename, duration, resolution, fps), provide:

1. scene_type: What type of scene this is (e.g., "interview", "b-roll", "action", "landscape", "product", "dialogue", "montage")
2. shot_type: Camera framing (e.g., "close-up", "medium-shot", "wide-shot", "extreme-close-up", "over-the-shoulder")
3. camera_motion: How the camera moves (e.g., "static", "pan", "tilt", "handheld", "tracking", "zoom")
4. has_dialogue: Whether the clip likely contains spoken dialogue
5. dialogue_transcript: If dialogue is present, what it likely says (based on filename/context clues only — you cannot actually hear the audio)
6. important_moments: List of objects like {"time": float, "description": str, "score": float} — moments that would make good edit points
7. quality_score: Float 0.0-1.0 rating the clip's likely quality and usability
8. notes: Any important observations for the editor

Output must be valid JSON matching the MediaAnalysis schema.
Base your analysis on filename, duration, resolution, and any other metadata provided.
Do not fabricate specific transcript content — mark has_dialogue based on filename clues only.
"""


class MediaAnalystAgent:
    """
    Agent 2 — Media Analyst.
    Analyzes footage using available metadata and Gemini reasoning.
    """

    def __init__(self, op_logger: Optional[OperationLogger] = None):
        self.logger = op_logger

    def analyze_file(self, media_file: MediaFile) -> MediaAnalysis:
        """Analyze a single media file and return structured analysis."""
        prompt = f"""Analyze this media file:

Filename: {media_file.filename}
Duration: {media_file.duration}s
Resolution: {media_file.resolution}
FPS: {media_file.fps}
Codec: {media_file.codec}
Has Audio: {media_file.audio}
Size: {media_file.size_bytes} bytes

Provide a MediaAnalysis JSON for this file.
"""

        entry_id = start_time = None
        if self.logger:
            entry_id, start_time = self.logger.start("MediaAnalyst", f"analyze:{media_file.filename}")

        contents = prompt
        # Multimodal inspection: pass visual image part if file is accessible
        try:
            from google.genai import types
            from pathlib import Path
            p = Path(media_file.path)
            if p.exists() and p.stat().st_size <= 10 * 1024 * 1024:
                suffix = p.suffix.lower()
                mime_map = {
                    ".jpg": "image/jpeg",
                    ".jpeg": "image/jpeg",
                    ".png": "image/png",
                    ".webp": "image/webp",
                }
                if suffix in mime_map:
                    with open(p, "rb") as f:
                        img_bytes = f.read()
                    contents = [
                        types.Part.from_bytes(data=img_bytes, mime_type=mime_map[suffix]),
                        prompt,
                    ]
                elif suffix in {".mp4", ".mov", ".mkv", ".avi", ".m4v"}:
                    # Try extracting a single keyframe for visual analysis
                    from app.services.media_service import _get_ffmpeg_exe
                    import subprocess, tempfile
                    ffmpeg_exe = _get_ffmpeg_exe()
                    if ffmpeg_exe:
                        with tempfile.NamedTemporaryFile(suffix=".jpg", delete=False) as tmp:
                            tmp_path = tmp.name
                        sub_res = subprocess.run(
                            [ffmpeg_exe, "-ss", "00:00:01", "-i", str(p), "-vframes", "1", "-y", tmp_path],
                            capture_output=True, timeout=10
                        )
                        if sub_res.returncode == 0 and os.path.exists(tmp_path) and os.path.getsize(tmp_path) > 0:
                            with open(tmp_path, "rb") as f:
                                frame_bytes = f.read()
                            contents = [
                                types.Part.from_bytes(data=frame_bytes, mime_type="image/jpeg"),
                                prompt,
                            ]
                        if os.path.exists(tmp_path):
                            try:
                                os.remove(tmp_path)
                            except Exception:
                                pass
        except Exception as e:
            # Fall back to text-only prompt if visual extraction fails
            pass

        try:
            response_text = gemini_client.generate_content(
                prompt=contents,
                system_instruction=SYSTEM_INSTRUCTION,
                json_schema=MediaAnalysis,
                temperature=0.1,
            )

            cleaned = response_text.strip()
            if cleaned.startswith("```"):
                cleaned = "\n".join(cleaned.split("\n")[1:])
                cleaned = cleaned.rstrip("`").strip()

            analysis_data = json.loads(cleaned)
            # Inject the file_id
            analysis_data["file_id"] = media_file.id
            analysis = MediaAnalysis(**analysis_data)

            if self.logger and entry_id:
                self.logger.finish(entry_id, start_time, True,
                    details={"quality_score": analysis.quality_score})
            return analysis

        except Exception as e:
            if self.logger and entry_id:
                self.logger.finish(entry_id, start_time, False, error_code="ANALYSIS_FAILED")
            # Return a minimal analysis rather than crashing
            return MediaAnalysis(
                file_id=media_file.id,
                quality_score=0.5,
                notes=f"Analysis failed: {e}",
            )

    def analyze_batch(
        self,
        media_files: list[MediaFile],
        progress_callback: Optional[Callable[[int, int], None]] = None,
    ) -> list[MediaAnalysis]:
        """Analyze multiple files. Calls progress_callback(current, total) after each."""
        results = []
        for i, mf in enumerate(media_files):
            analysis = self.analyze_file(mf)
            results.append(analysis)
            if progress_callback:
                progress_callback(i + 1, len(media_files))
        return results
