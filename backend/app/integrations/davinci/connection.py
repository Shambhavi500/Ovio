import os
import sys
import time
from typing import Optional
from app.integrations.davinci.errors import ResolveErrorCode


_resolve_instance = None
_connection_error: Optional[str] = None


def _find_resolve_module() -> bool:
    """
    Add DaVinci Resolve scripting module to sys.path.
    Supports Windows, macOS, and Linux.
    Returns True if the module path was found and added.
    """
    paths_to_try = []

    if sys.platform == "win32":
        programdata = os.environ.get("PROGRAMDATA", r"C:\ProgramData")
        paths_to_try = [
            os.path.join(programdata, "Blackmagic Design", "DaVinci Resolve", "Support", "Developer", "Scripting", "Modules"),
            r"C:\ProgramData\Blackmagic Design\DaVinci Resolve\Support\Developer\Scripting\Modules",
        ]
        # Also check RESOLVE_SCRIPT_API env variable
        env_path = os.environ.get("RESOLVE_SCRIPT_API", "")
        if env_path:
            paths_to_try.insert(0, os.path.join(env_path, "Modules"))

    elif sys.platform == "darwin":
        paths_to_try = [
            "/Library/Application Support/Blackmagic Design/DaVinci Resolve/Developer/Scripting/Modules",
        ]

    else:  # Linux
        paths_to_try = [
            "/opt/resolve/libs/Fusion/",
            "/opt/resolve/Developer/Scripting/Modules/",
        ]

    for path in paths_to_try:
        if os.path.exists(path):
            if path not in sys.path:
                sys.path.append(path)
            return True

    return False


_last_check_time: float = 0.0
_check_cooldown: float = 20.0


def is_resolve_process_running() -> bool:
    """Check if Resolve.exe is in running processes."""
    try:
        import subprocess
        output = subprocess.check_output('tasklist /FI "IMAGENAME eq Resolve.exe" /NH', shell=True, text=True)
        return "Resolve.exe" in output
    except Exception:
        return False


def get_resolve_instance():
    """
    Get the DaVinci Resolve scripting instance.
    Returns None and sets _connection_error if not available.
    Uses backoff cooldown so failed attempts don't freeze the backend repeatedly.
    """
    global _resolve_instance, _connection_error, _last_check_time

    if _resolve_instance is not None:
        # Verify it's still alive
        try:
            _ = _resolve_instance.GetProductName()
            return _resolve_instance
        except Exception:
            _resolve_instance = None

    now = time.time()
    if _connection_error and (now - _last_check_time) < _check_cooldown:
        return None

    _last_check_time = now
    proc_running = is_resolve_process_running()

    if proc_running:
        # Check if Free edition (which disables external IPC by design)
        exe_path = r"C:\Program Files\Blackmagic Design\DaVinci Resolve\Resolve.exe"
        is_studio = False
        if os.path.exists(exe_path):
            try:
                with open(exe_path, "rb") as f:
                    chunk = f.read(5 * 1024 * 1024)
                    is_studio = b"DaVinci Resolve Studio" in chunk
            except Exception:
                pass

        if not is_studio:
            _connection_error = (
                "DaVinci Resolve is running, but external scripting IPC is restricted (Free edition). "
                "In DaVinci Resolve, run 'Workspace > Scripts > Utility > ovio_worker' to connect via OVIO Worker."
            )
            return None

    module_found = _find_resolve_module()
    if not module_found:
        _connection_error = (
            f"DaVinci Resolve scripting modules not found. "
            f"Ensure DaVinci Resolve is installed and the scripting API is enabled. "
            f"Error code: {ResolveErrorCode.RESOLVE_API_NOT_FOUND}"
        )
        return None

    try:
        import DaVinciResolveScript as bmd  # type: ignore
        resolve = bmd.scriptapp("Resolve")

        if resolve is None:
            if proc_running:
                _connection_error = (
                    "DaVinci Resolve is running, but external scripting IPC is restricted (Free edition). "
                    "In DaVinci Resolve, run 'Workspace > Scripts > Utility > ovio_worker' to connect via OVIO Worker."
                )
            else:
                _connection_error = (
                    f"DaVinci Resolve is not running. "
                    f"Please start DaVinci Resolve and try again. "
                    f"Error code: {ResolveErrorCode.RESOLVE_NOT_RUNNING}"
                )
            return None

        _resolve_instance = resolve
        _connection_error = None
        return resolve

    except ImportError as e:
        _connection_error = (
            f"Failed to import DaVinciResolveScript: {e}. "
            f"Error code: {ResolveErrorCode.RESOLVE_API_NOT_FOUND}"
        )
        return None

    except Exception as e:
        _connection_error = (
            f"Failed to connect to DaVinci Resolve: {e}. "
            f"Error code: {ResolveErrorCode.RESOLVE_NOT_CONNECTED}"
        )
        return None


def get_connection_error() -> Optional[str]:
    """Return the last connection error message."""
    return _connection_error


def reset_connection() -> None:
    """Force a reconnection on the next call."""
    global _resolve_instance, _connection_error, _last_check_time
    _resolve_instance = None
    _connection_error = None
    _last_check_time = 0.0



def test_connection() -> tuple[bool, Optional[str]]:
    """
    Test the connection to DaVinci Resolve.
    Checks worker on port 7799 first, then direct API.
    Returns (success, error_message).
    """
    import requests
    from app.core.config import config

    # 1. Try worker
    worker_url = getattr(config, "RESOLVE_WORKER_URL", "http://127.0.0.1:7799")
    worker_token = getattr(config, "OVIO_WORKER_TOKEN", "ovio-local-worker-token")
    try:
        resp = requests.post(
            f"{worker_url}/execute",
            json={"operation": "ping", "parameters": {}},
            headers={"X-OVIO-Token": worker_token, "Content-Type": "application/json"},
            timeout=0.5,
        )
        if resp.status_code == 200:
            data = resp.json()
            if data.get("success"):
                prod = data.get("result", {}).get("product", "DaVinci Resolve")
                return True, f"Connected to {prod} via OVIO Worker (port 7799)"
            else:
                return False, f"Worker active, but Resolve not connected: {data.get('message')}"
    except requests.exceptions.RequestException:
        pass

    # 2. Try direct in-process
    resolve = get_resolve_instance()
    if resolve is None:
        return False, _connection_error
    try:
        name = resolve.GetProductName()
        version = resolve.GetVersionString()
        return True, f"Connected to {name} {version}"
    except Exception as e:
        reset_connection()
        return False, str(e)

