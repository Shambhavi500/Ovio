"""
OVIO Execution Engine.
Executes a validated edit plan operation by operation via the Resolve adapter.
Every operation returns a structured OperationResult. Never hides failures.
"""
import time
from typing import Callable, Optional
from app.core.schemas import EditPlan, EditOperation, OperationResult
from app.integrations.davinci.adapter import resolve_adapter
from app.core.logger import OperationLogger


ProgressCallback = Callable[[int, int, OperationResult], None]


class ExecutionEngine:
    """
    Executes edit plan operations sequentially against the Resolve adapter.
    """

    def __init__(self, op_logger: Optional[OperationLogger] = None):
        self.logger = op_logger

    def execute_plan(
        self,
        plan: EditPlan,
        progress_callback: Optional[ProgressCallback] = None,
    ) -> list[OperationResult]:
        """
        Execute all operations in the plan in order.
        Returns a list of OperationResult (one per operation).
        Continues on recoverable failures; stops on fatal failures.
        """
        results: list[OperationResult] = []
        total = len(plan.operations)

        for i, op in enumerate(plan.operations):
            result = self._execute_one(op)
            results.append(result)

            if progress_callback:
                progress_callback(i + 1, total, result)

            # If operation is not recoverable, stop execution
            if not result.success and not result.recoverable:
                # Append a synthetic "execution_halted" result
                results.append(OperationResult(
                    success=False,
                    operation="execution_halted",
                    message=f"Execution stopped after fatal error in '{op.operation}': {result.error_code}",
                    recoverable=False,
                ))
                break

        return results

    def _execute_one(self, op: EditOperation) -> OperationResult:
        """Execute a single operation with timing."""
        if self.logger:
            entry_id, start_time = self.logger.start("ExecutionEngine", op.operation)

        result = resolve_adapter.execute(op.operation, op.parameters)

        if self.logger:
            self.logger.finish(
                entry_id, start_time,
                result.success,
                error_code=result.error_code,
                details=result.result,
            )

        return result

    def execute_single(self, operation: str, parameters: dict) -> OperationResult:
        """Execute a single named operation outside of a plan."""
        op = EditOperation(operation=operation, parameters=parameters)
        return self._execute_one(op)

    @staticmethod
    def summarize(results: list[OperationResult]) -> dict:
        """Summarize execution results."""
        total = len(results)
        succeeded = sum(1 for r in results if r.success)
        failed = total - succeeded
        total_ms = sum(r.duration_ms for r in results)
        failed_ops = [r.operation for r in results if not r.success]
        return {
            "total": total,
            "succeeded": succeeded,
            "failed": failed,
            "total_duration_ms": total_ms,
            "failed_operations": failed_ops,
            "all_passed": failed == 0,
        }
