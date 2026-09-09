"""
OVIO DaVinci Local Resolve Worker.
Standalone server that runs INSIDE DaVinci Resolve's Python environment
and accepts operation commands from the OVIO backend.

Start this from within DaVinci Resolve's Script menu, or from a shell
that has the Resolve Python environment configured.

Architecture:
  OVIO Backend ──HTTP──> Worker Server ──> DaVinci Resolve API

Security:
  - Only accepts connections from localhost
  - Has an allowlist of permitted operations
  - No arbitrary shell execution
  - All paths validated
  - Request token authentication
"""

import json
import os
import sys
import time
import uuid
import logging
from http.server import HTTPServer, BaseHTTPRequestHandler
from typing import Optional

# ── Logging ───────────────────────────────────────────────────────────────────

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [Worker] %(levelname)s %(message)s",
)
log = logging.getLogger("OVIOWorker")

# ── Config ─────────────────────────────────────────────────────────────────────

PORT = int(os.environ.get("OVIO_WORKER_PORT", 7799))
AUTH_TOKEN = os.environ.get("OVIO_WORKER_TOKEN", "ovio-local-worker-token")

# ── Resolve Connection ────────────────────────────────────────────────────────

def get_resolve():
    """Get the DaVinci Resolve scripting instance."""
    # Check if 'resolve' was globally injected (e.g. running inside Resolve)
    if "resolve" in globals() and globals()["resolve"] is not None:
        return globals()["resolve"]
    import builtins
    if hasattr(builtins, "resolve") and getattr(builtins, "resolve") is not None:
        return getattr(builtins, "resolve")

    try:
        import DaVinciResolveScript as bmd  # type: ignore
        resolve = bmd.scriptapp("Resolve")
        if resolve is not None:
            return resolve
        
        # In some contexts, Resolve is accessible via Fusion
        fusion = bmd.scriptapp("Fusion")
        if fusion is not None and hasattr(fusion, "GetResolve"):
            resolve = fusion.GetResolve()
            if resolve is not None:
                return resolve

        raise RuntimeError("DaVinci Resolve is not running or external scripting is not permitted by this edition.")
    except ImportError:
        raise RuntimeError(
            "DaVinciResolveScript module not found. "
            "Ensure DaVinci Resolve scripting modules are installed."
        )


# ── Allowed Operations ────────────────────────────────────────────────────────

ALLOWED_OPERATIONS = {
    "ping", "get_version", "get_capabilities",
    "create_project", "open_project", "list_projects", "inspect_project",
    "import_media", "create_bin", "inspect_media",
    "create_timeline", "configure_resolution", "configure_aspect_ratio", "configure_frame_rate",
    "add_clip_to_timeline", "trim_clip", "add_transition",
    "add_subtitles", "normalize_audio", "adjust_audio_level",
    "render_video", "monitor_render", "validate_output",
}


def execute_operation(operation: str, parameters: dict) -> dict:
    """Execute a Resolve operation. Returns structured result dict."""
    if operation not in ALLOWED_OPERATIONS:
        return {
            "success": False,
            "error_code": "UNSUPPORTED_OPERATION",
            "message": f"Operation '{operation}' is not in the allowed list.",
        }

    t0 = time.time()

    try:
        resolve = get_resolve()
    except RuntimeError as e:
        return {"success": False, "error_code": "RESOLVE_NOT_RUNNING", "message": str(e)}

    try:
        if operation == "ping":
            return {"success": True, "result": {"pong": True, "product": resolve.GetProductName()}}

        if operation == "get_version":
            return {"success": True, "result": {"version": resolve.GetVersionString(), "product": resolve.GetProductName()}}

        if operation == "get_capabilities":
            pm = resolve.GetProjectManager()
            curr_proj = pm.GetCurrentProject() if pm else None
            pool = curr_proj.GetMediaPool() if curr_proj else None
            tl = curr_proj.GetCurrentTimeline() if curr_proj else None
            return {"success": True, "result": {
                "connected": True,
                "version": resolve.GetVersionString(),
                "product": resolve.GetProductName(),
                "project_management": pm is not None,
                "media_import": pool is not None,
                "timeline_creation": hasattr(pool, "CreateEmptyTimeline") if pool else False,
                "clip_operations": tl is not None and hasattr(tl, "GetItemsInTrack") if tl else False,
                "subtitle_operations": tl is not None and hasattr(tl, "CreateSubtitlesFromAudio") if tl else False,
                "audio_operations": tl is not None,
                "render": curr_proj is not None and hasattr(curr_proj, "StartRendering") if curr_proj else False,
            }}

        # Delegate to integration modules
        backend_path = os.environ.get("OVIO_BACKEND_PATH", "C:/Projects/Ovio/backend")
        if os.path.exists(backend_path) and backend_path not in sys.path:
            sys.path.insert(0, backend_path)
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) + "/../backend")
        from app.integrations.davinci import project as proj_mod
        from app.integrations.davinci import media as media_mod
        from app.integrations.davinci import timeline as tl_mod
        from app.integrations.davinci import clips as clip_mod
        from app.integrations.davinci import subtitles as subs_mod
        from app.integrations.davinci import audio as audio_mod
        from app.integrations.davinci import render as render_mod

        HANDLER_MAP = {
            "create_project": proj_mod.create_project,
            "open_project": proj_mod.open_project,
            "list_projects": proj_mod.list_projects,
            "inspect_project": proj_mod.inspect_project,
            "import_media": media_mod.import_media,
            "create_bin": media_mod.create_bin,
            "inspect_media": media_mod.inspect_media,
            "create_timeline": tl_mod.create_timeline,
            "configure_resolution": tl_mod.configure_resolution,
            "configure_aspect_ratio": tl_mod.configure_aspect_ratio,
            "configure_frame_rate": tl_mod.configure_frame_rate,
            "add_clip_to_timeline": clip_mod.add_clip_to_timeline,
            "trim_clip": clip_mod.trim_clip,
            "add_transition": clip_mod.add_transition,
            "add_subtitles": subs_mod.add_subtitles,
            "normalize_audio": audio_mod.normalize_audio,
            "adjust_audio_level": audio_mod.adjust_audio_level,
            "render_video": render_mod.render_video,
            "monitor_render": render_mod.monitor_render,
            "validate_output": render_mod.validate_output,
        }

        handler = HANDLER_MAP.get(operation)
        if handler:
            result_data = handler(resolve, **parameters)
            duration_ms = int((time.time() - t0) * 1000)
            return {"success": True, "result": result_data, "duration_ms": duration_ms}

        return {"success": False, "error_code": "NOT_IMPLEMENTED", "message": f"Handler for '{operation}' not found."}

    except Exception as e:
        return {
            "success": False,
            "operation": operation,
            "error_code": "OPERATION_FAILED",
            "message": str(e),
            "duration_ms": int((time.time() - t0) * 1000),
        }


# ── HTTP Server ───────────────────────────────────────────────────────────────

class WorkerHandler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        log.info(fmt, *args)

    def _send_json(self, data: dict, status: int = 200):
        body = json.dumps(data).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _check_auth(self) -> bool:
        token = self.headers.get("X-OVIO-Token", "")
        return token == AUTH_TOKEN

    def do_GET(self):
        if self.path == "/health":
            try:
                resolve = get_resolve()
                self._send_json({"status": "ok", "resolve": resolve.GetProductName()})
            except Exception as e:
                self._send_json({"status": "error", "message": str(e)}, 503)
        else:
            self._send_json({"error": "Not found"}, 404)

    def do_POST(self):
        if self.path != "/execute":
            self._send_json({"error": "Not found"}, 404)
            return

        # Auth
        if not self._check_auth():
            self._send_json({"error": "Unauthorized"}, 401)
            return

        # Parse body
        try:
            length = int(self.headers.get("Content-Length", 0))
            body = json.loads(self.rfile.read(length))
        except Exception as e:
            self._send_json({"error": f"Invalid JSON: {e}"}, 400)
            return

        operation = body.get("operation", "")
        parameters = body.get("parameters", {})

        log.info("Execute: %s params=%s", operation, list(parameters.keys()))
        result = execute_operation(operation, parameters)
        self._send_json(result)


def run_worker():
    log.info("OVIO DaVinci Local Worker starting on port %d", PORT)
    log.info("Auth token: %s", AUTH_TOKEN[:8] + "..." if len(AUTH_TOKEN) > 8 else AUTH_TOKEN)
    log.info("Allowed operations: %d", len(ALLOWED_OPERATIONS))

    # Verify Resolve is running
    try:
        resolve = get_resolve()
        log.info("Connected to DaVinci Resolve: %s %s", resolve.GetProductName(), resolve.GetVersionString())
    except RuntimeError as e:
        log.warning("Resolve not connected at startup: %s", e)
        log.warning("Worker will continue - connect Resolve before executing operations.")

    server = HTTPServer(("127.0.0.1", PORT), WorkerHandler)
    log.info("Worker ready at http://127.0.0.1:%d", PORT)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        log.info("Worker stopped.")
        server.shutdown()


if __name__ == "__main__":
    run_worker()
