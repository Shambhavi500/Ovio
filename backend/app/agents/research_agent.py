"""
OVIO Agent 4: Parallel Research Agent.
Queries the Parallel Partner Search API and MCP tools to retrieve grounded
specifications for video platforms, cinematic grammar, audio targets, and pacing.
"""
from typing import Optional, Dict, Any
from app.integrations.parallel.client import parallel_client
from app.core.logger import OperationLogger


class ParallelResearchAgent:
    """
    Agent 4: Parallel Research Agent.
    Bridges real-world video industry standards and platform specifications
    into the autonomous planning loop using the Parallel partner technology.
    """

    def __init__(self, op_logger: Optional[OperationLogger] = None):
        self.logger = op_logger
        self.client = parallel_client

    def research(self, user_request: str) -> Dict[str, Any]:
        """
        Execute grounded research via Parallel.
        Returns a dictionary containing synthesized research context and raw specifications.
        """
        entry_id = start_time = None
        if self.logger:
            entry_id, start_time = self.logger.start("ParallelResearcher", "parallel_search")

        try:
            # Query Parallel client for platform guidelines and cinema conventions
            result = self.client.search_media_specs(user_request)

            context_lines = [
                f"Source: {result.get('source', 'parallel')}",
                f"Platform Reference: {result.get('platform_matched', 'General Video')}",
            ]

            spec = result.get("specifications") or result.get("synthesized_specs") or {}
            if "aspect_ratio" in spec:
                context_lines.append(f"Target Aspect Ratio: {spec['aspect_ratio']}")
            if "resolution" in spec:
                res = spec["resolution"]
                context_lines.append(f"Target Resolution: {res.get('width', 1920)}x{res.get('height', 1080)}")
            if "audio_loudness_target_lufs" in spec:
                context_lines.append(f"Audio Normalization Target: {spec['audio_loudness_target_lufs']} LUFS")
            if "recommended_pacing_seconds_per_cut" in spec:
                context_lines.append(f"Editorial Pacing Target: {spec['recommended_pacing_seconds_per_cut']}s per cut")
            if "editorial_rules" in spec and spec["editorial_rules"]:
                context_lines.append("Editorial Constraints:")
                for rule in spec["editorial_rules"]:
                    context_lines.append(f"  - {rule}")

            formatted_context = "\n".join(context_lines)

            if self.logger and entry_id:
                self.logger.finish(entry_id, start_time, True, details={
                    "partner": "Parallel",
                    "source": result.get("source"),
                    "matched": result.get("platform_matched"),
                })

            return {
                "success": True,
                "research_context": formatted_context,
                "raw_result": result,
            }

        except Exception as ex:
            if self.logger and entry_id:
                self.logger.finish(entry_id, start_time, False, error=str(ex))

            # Resilient fallback so workflow continues safely
            fallback_context = (
                "Source: Parallel Built-in Baseline\n"
                "Target Aspect Ratio: 16:9 (or 9:16 if requested)\n"
                "Audio Normalization Target: -14.0 LUFS\n"
                "Editorial Pacing Target: 3.0s per cut"
            )
            return {
                "success": False,
                "research_context": fallback_context,
                "error": str(ex),
            }
