import json
from typing import Optional
from app.core.ai import gemini_client
from app.core.schemas import EditPlan, QAResult, OperationResult
from app.core.logger import OperationLogger


SYSTEM_INSTRUCTION = """
You are the OVIO QA Critic Agent.

Your job is to evaluate whether an edit session achieved the user's requested outcome.

Given:
- The original user request
- The edit plan that was executed
- The execution results (success/failure of each operation)
- (Optional) The render output metadata

You must return a structured QA evaluation:

{
  "passed": bool,                     // Did the edit meet the user's requirements?
  "quality_score": float,             // 0.0 to 1.0
  "failures": [str],                  // What went wrong (if anything)
  "recommendations": [str],           // What to fix or improve
  "details": {                        // Any structured detail
    "duration_met": bool,
    "aspect_ratio_met": bool,
    "subtitles_present": bool,
    "audio_normalized": bool,
    "render_successful": bool
  }
}

Rules:
1. Be honest. If the render failed, quality_score should be low.
2. If all operations succeeded, evaluate whether the plan matched the user's intent.
3. passed = true only if quality_score >= 0.7 AND render was successful.
4. Failures list should be specific (e.g., "normalize_audio failed with RESOLVE_NOT_CONNECTED").
5. Recommendations should be actionable (e.g., "Retry normalize_audio with a fallback FFmpeg approach").
"""


class QACriticAgent:
    """
    Agent 7 — QA/Critic.
    Evaluates actual execution result against the user's requested outcome.
    """

    def __init__(self, op_logger: Optional[OperationLogger] = None):
        self.logger = op_logger

    def evaluate(
        self,
        user_request: str,
        edit_plan: EditPlan,
        execution_results: list[OperationResult],
        render_output_path: Optional[str] = None,
    ) -> QAResult:

        # Summarize execution results for Gemini
        results_summary = []
        for r in execution_results:
            results_summary.append({
                "operation": r.operation,
                "success": r.success,
                "error_code": r.error_code,
                "message": r.message,
            })

        prompt = f"""User Request: {user_request}

Edit Plan Goal: {edit_plan.goal}
Target Duration: {edit_plan.target_duration}s
Aspect Ratio: {edit_plan.aspect_ratio}
Validation Requirements: {edit_plan.validation_requirements}

Execution Results:
{json.dumps(results_summary, indent=2)}

Render Output: {render_output_path or "Not rendered yet"}

Evaluate whether this edit meets the user's requirements. Return a QAResult JSON.
"""

        entry_id = start_time = None
        if self.logger:
            entry_id, start_time = self.logger.start("QACritic", "evaluate")

        try:
            response_text = gemini_client.generate_content(
                prompt=prompt,
                system_instruction=SYSTEM_INSTRUCTION,
                json_schema=QAResult,
                temperature=0.1,
            )

            cleaned = response_text.strip()
            if cleaned.startswith("```"):
                cleaned = "\n".join(cleaned.split("\n")[1:])
                cleaned = cleaned.rstrip("`").strip()

            qa_data = json.loads(cleaned)
            result = QAResult(**qa_data)

            if self.logger and entry_id:
                self.logger.finish(entry_id, start_time, True,
                    details={"passed": result.passed, "score": result.quality_score})
            return result

        except Exception as e:
            if self.logger and entry_id:
                self.logger.finish(entry_id, start_time, False, error_code="QA_FAILED")
            # Conservative fallback — assume failed
            failed_ops = [r for r in execution_results if not r.success]
            return QAResult(
                passed=False,
                quality_score=0.0,
                failures=[f"QA evaluation error: {e}"] + [f"{r.operation}: {r.error_code}" for r in failed_ops],
                recommendations=["Retry the workflow or check logs for details."],
            )
