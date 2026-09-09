import json
from typing import Optional
from app.core.ai import gemini_client
from app.core.schemas import EditPlan, QAResult, OperationResult
from app.core.logger import OperationLogger


SYSTEM_INSTRUCTION = """
You are the OVIO Correction Agent.

Your job is to diagnose why an edit workflow failed and produce a corrected edit plan that avoids the exact same failure.

Given:
- The original user request
- The original edit plan that failed
- The QA evaluation (failures and recommendations)
- The failed operation results
- The attempt number (to avoid repeating the same fix)

You must:
1. Diagnose the root cause of each failure.
2. Produce a modified edit plan that addresses the failures.
3. Do NOT simply repeat the failed commands.
4. Find alternative approaches where possible.
5. If an operation is genuinely unsupported, remove it and add a note in the goal.
6. Prioritize what can actually work over completeness.

Return the corrected EditPlan JSON.

Important rules:
- Never claim a failed operation succeeded.
- Do NOT strip or delete essential media import or timeline operations if an external connection issue occurred; preserve the required operations so infrastructure blocks are truthfully surfaced.
- If normalize_audio failed, consider using a fallback audio level adjustment.
- If subtitle insertion failed due to format, try a simpler subtitle style.
- Document what was changed in the goal field by appending "[Corrected: ...]".
"""


class CorrectionAgent:
    """
    Agent 8 — Correction Agent.
    Diagnoses failures and produces a corrected edit plan.
    """

    def __init__(self, op_logger: Optional[OperationLogger] = None):
        self.logger = op_logger

    def correct(
        self,
        user_request: str,
        original_plan: EditPlan,
        qa_result: QAResult,
        failed_results: list[OperationResult],
        attempt: int = 1,
    ) -> EditPlan:
        """
        Generate a corrected edit plan.
        Returns the corrected EditPlan.
        """

        failures_summary = json.dumps(
            [{"op": r.operation, "error": r.error_code, "msg": r.message} for r in failed_results],
            indent=2,
        )

        prompt = f"""Original User Request: {user_request}

Original Plan Goal: {original_plan.goal}
Original Operations:
{json.dumps([{"op": op.operation, "params": op.parameters} for op in original_plan.operations], indent=2)}

QA Failures:
{json.dumps(qa_result.failures, indent=2)}

QA Recommendations:
{json.dumps(qa_result.recommendations, indent=2)}

Failed Operations:
{failures_summary}

Attempt Number: {attempt} (of 3 max)

Diagnose and produce a corrected EditPlan that addresses these failures.
Do NOT repeat the exact same failed approach.
Return corrected EditPlan JSON.
"""

        entry_id = start_time = None
        if self.logger:
            entry_id, start_time = self.logger.start("CorrectionAgent", f"correct_attempt_{attempt}")

        try:
            response_text = gemini_client.generate_content(
                prompt=prompt,
                system_instruction=SYSTEM_INSTRUCTION,
                json_schema=EditPlan,
                temperature=0.3,
            )

            cleaned = response_text.strip()
            if cleaned.startswith("```"):
                cleaned = "\n".join(cleaned.split("\n")[1:])
                cleaned = cleaned.rstrip("`").strip()

            plan_data = json.loads(cleaned)
            corrected_plan = EditPlan(**plan_data)

            if self.logger and entry_id:
                self.logger.finish(entry_id, start_time, True,
                    details={"ops": len(corrected_plan.operations), "attempt": attempt})

            return corrected_plan

        except Exception as e:
            if self.logger and entry_id:
                self.logger.finish(entry_id, start_time, False, error_code="CORRECTION_FAILED")

            # Minimal fallback: strip all failed operations from original plan
            failed_ops = {r.operation for r in failed_results}
            surviving_ops = [op for op in original_plan.operations if op.operation not in failed_ops]
            return EditPlan(
                goal=original_plan.goal + f" [Corrected attempt {attempt}: removed {len(failed_ops)} failed ops]",
                target_duration=original_plan.target_duration,
                aspect_ratio=original_plan.aspect_ratio,
                operations=surviving_ops,
                validation_requirements=original_plan.validation_requirements,
            )
