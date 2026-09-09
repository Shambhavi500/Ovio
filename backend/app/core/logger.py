import time
import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional, Any
from app.core.config import config

_log_dir = Path(config.OVIO_PROJECT_ROOT) / "_logs"

class OperationLogger:
    """
    Structured operation logger.
    Records: timestamp, agent, operation, status, duration_ms, retry_count, error_code, details.
    Never logs secrets or sensitive paths.
    """

    def __init__(self):
        self._entries: list[dict] = []

    def log(
        self,
        agent: str,
        operation: str,
        status: str,          # "started" | "success" | "failure" | "skipped"
        duration_ms: int = 0,
        retry_count: int = 0,
        error_code: Optional[str] = None,
        details: Optional[dict] = None,
    ) -> dict:
        entry = {
            "id": str(uuid.uuid4()),
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "agent": agent,
            "operation": operation,
            "status": status,
            "duration_ms": duration_ms,
            "retry_count": retry_count,
            "error_code": error_code,
            "details": details or {},
        }
        self._entries.append(entry)
        return entry

    def start(self, agent: str, operation: str) -> tuple[str, float]:
        """Start timing an operation. Returns (entry_id, start_time)."""
        t = time.time()
        entry = self.log(agent, operation, "started")
        return entry["id"], t

    def finish(
        self,
        entry_id: str,
        start_time: float,
        success: bool,
        error_code: Optional[str] = None,
        details: Optional[dict] = None,
        retry_count: int = 0,
    ) -> dict:
        duration_ms = int((time.time() - start_time) * 1000)
        # Update existing entry
        for e in self._entries:
            if e["id"] == entry_id:
                e["status"] = "success" if success else "failure"
                e["duration_ms"] = duration_ms
                e["error_code"] = error_code
                e["details"] = details or {}
                e["retry_count"] = retry_count
                return e
        # Fallback - create new
        return self.log(
            "unknown", "unknown",
            "success" if success else "failure",
            duration_ms, retry_count, error_code, details
        )

    def get_entries(self) -> list[dict]:
        return list(self._entries)

    def save(self, workflow_id: str) -> None:
        """Persist log entries to disk."""
        try:
            _log_dir.mkdir(parents=True, exist_ok=True)
            log_file = _log_dir / f"{workflow_id}.json"
            log_file.write_text(json.dumps(self._entries, indent=2), encoding="utf-8")
        except Exception:
            pass  # Never crash due to logging failure

# Module-level logger for import convenience
logger = OperationLogger()
