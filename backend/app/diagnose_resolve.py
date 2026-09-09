"""
OVIO - DaVinci Resolve Diagnostic Tool
Checks and reports all 14 points of the DaVinci Resolve integration environment.
Can be run via:
    python backend/app/diagnose_resolve.py
    or through the CLI: ovio resolve diagnose
"""

import os
import sys
import json
import time
import platform
import subprocess
from pathlib import Path
from typing import Dict, Any

# Ensure backend directory is in sys.path
backend_dir = Path(__file__).resolve().parent.parent
if str(backend_dir) not in sys.path:
    sys.path.insert(0, str(backend_dir))

from app.core.config import config


def check_point_1_os_arch() -> Dict[str, Any]:
    return {
        "point": 1,
        "name": "Operating System & Architecture",
        "os": platform.system(),
        "release": platform.release(),
        "version": platform.version(),
        "architecture": platform.machine(),
        "python_version": platform.python_version(),
        "python_executable": sys.executable,
        "status": "PASS" if platform.system() == "Windows" else "WARN",
    }


def check_point_2_install_path() -> Dict[str, Any]:
    candidates = [
        r"C:\Program Files\Blackmagic Design\DaVinci Resolve\Resolve.exe",
        r"C:\Program Files (x86)\Blackmagic Design\DaVinci Resolve\Resolve.exe",
    ]
    resolved_path = None
    for p in candidates:
        if os.path.exists(p):
            resolved_path = p
            break

    return {
        "point": 2,
        "name": "DaVinci Resolve Installation Path",
        "path": resolved_path,
        "exists": resolved_path is not None,
        "status": "PASS" if resolved_path else "FAIL",
    }


def check_point_3_version_and_edition(exe_path: str | None) -> Dict[str, Any]:
    if not exe_path or not os.path.exists(exe_path):
        return {
            "point": 3,
            "name": "DaVinci Resolve Version & Edition",
            "version": None,
            "edition": "Not Installed",
            "is_studio": False,
            "status": "FAIL",
        }

    is_studio = False
    version = "Unknown"
    product_name = "DaVinci Resolve"

    try:
        with open(exe_path, "rb") as f:
            chunk = f.read(5 * 1024 * 1024)
            is_studio = b"DaVinci Resolve Studio" in chunk
    except Exception:
        pass

    try:
        cmd = f"(Get-Item '{exe_path}').VersionInfo | Select-Object -Property FileVersion, ProductVersion, ProductName | ConvertTo-Json"
        out = subprocess.check_output(["powershell", "-NoProfile", "-Command", cmd], text=True, timeout=3)
        info = json.loads(out)
        version = info.get("FileVersion") or info.get("ProductVersion") or "Unknown"
        product_name = info.get("ProductName") or ("DaVinci Resolve Studio" if is_studio else "DaVinci Resolve")
    except Exception:
        pass

    edition = "Studio" if is_studio else "Free"

    return {
        "point": 3,
        "name": "DaVinci Resolve Version & Edition",
        "version": version,
        "product_name": product_name,
        "edition": edition,
        "is_studio": is_studio,
        "notes": "External IPC is disabled by design in DaVinci Resolve Free edition. OVIO Worker required." if not is_studio else "Studio edition supports external IPC.",
        "status": "PASS",
    }


def check_point_4_process_status() -> Dict[str, Any]:
    pids = []
    try:
        output = subprocess.check_output('tasklist /FI "IMAGENAME eq Resolve.exe" /FO CSV /NH', shell=True, text=True)
        for line in output.strip().splitlines():
            parts = [p.strip('"') for p in line.split(",")]
            if len(parts) >= 2 and "Resolve.exe" in parts[0]:
                try:
                    pids.append(int(parts[1]))
                except ValueError:
                    pass
    except Exception:
        pass

    running = len(pids) > 0
    return {
        "point": 4,
        "name": "DaVinci Resolve Process Status",
        "running": running,
        "pids": pids,
        "status": "PASS" if running else "FAIL",
        "message": f"Resolve is running (PID: {pids[0]})" if running else "Resolve is not running. Please start DaVinci Resolve.",
    }


def check_point_5_worker_status() -> Dict[str, Any]:
    import requests
    worker_url = getattr(config, "RESOLVE_WORKER_URL", "http://127.0.0.1:7799")
    worker_token = getattr(config, "OVIO_WORKER_TOKEN", "ovio-local-worker-token")
    
    t0 = time.time()
    try:
        resp = requests.get(f"{worker_url}/health", timeout=1.0)
        latency_ms = round((time.time() - t0) * 1000, 2)
        if resp.status_code == 200:
            data = resp.json()
            return {
                "point": 5,
                "name": "OVIO Local Worker Status",
                "running": True,
                "port": 7799,
                "latency_ms": latency_ms,
                "response": data,
                "status": "PASS",
                "message": f"Worker online and healthy on port 7799 ({latency_ms}ms).",
            }
        else:
            return {
                "point": 5,
                "name": "OVIO Local Worker Status",
                "running": True,
                "port": 7799,
                "status": "WARN",
                "message": f"Worker responded with HTTP {resp.status_code}: {resp.text}",
            }
    except Exception as e:
        return {
            "point": 5,
            "name": "OVIO Local Worker Status",
            "running": False,
            "port": 7799,
            "error": str(e),
            "status": "FAIL",
            "message": "Worker is offline on port 7799. Start ovio_worker inside DaVinci Resolve: Workspace > Scripts > Utility > ovio_worker",
        }


def check_point_6_scripting_api_modules() -> Dict[str, Any]:
    modules_dir = r"C:\ProgramData\Blackmagic Design\DaVinci Resolve\Support\Developer\Scripting\Modules"
    script_file = os.path.join(modules_dir, "DaVinciResolveScript.py")
    dll_path = r"C:\Program Files\Blackmagic Design\DaVinci Resolve\fusionscript.dll"

    script_exists = os.path.exists(script_file)
    dll_exists = os.path.exists(dll_path)

    return {
        "point": 6,
        "name": "Scripting API Modules",
        "modules_dir": modules_dir,
        "davinci_resolve_script_py": script_exists,
        "fusionscript_dll": dll_exists,
        "status": "PASS" if script_exists and dll_exists else "FAIL",
    }


def check_point_7_python_abi_compatibility(is_studio: bool) -> Dict[str, Any]:
    py_ver = sys.version_info
    ver_str = f"{py_ver.major}.{py_ver.minor}.{py_ver.micro}"
    
    direct_ipc_supported = is_studio and (py_ver.major == 3 and py_ver.minor in (10, 11, 12))
    worker_supported = True

    recommendation = (
        "DaVinci Resolve Free edition restricts external IPC. Use the OVIO Worker architecture (port 7799) "
        "which decouples Python runtimes and works seamlessly with all Python versions."
        if not is_studio else
        "Studio edition detected. External IPC supported on matching Python versions."
    )

    return {
        "point": 7,
        "name": "Python Environment & ABI Compatibility",
        "current_python": ver_str,
        "direct_ipc_compatible": direct_ipc_supported,
        "worker_ipc_compatible": worker_supported,
        "recommendation": recommendation,
        "status": "PASS",
    }


def query_worker_op(op: str, params: dict = None) -> Dict[str, Any]:
    import requests
    worker_url = getattr(config, "RESOLVE_WORKER_URL", "http://127.0.0.1:7799")
    worker_token = getattr(config, "OVIO_WORKER_TOKEN", "ovio-local-worker-token")
    try:
        resp = requests.post(
            f"{worker_url}/execute",
            json={"operation": op, "parameters": params or {}},
            headers={"X-OVIO-Token": worker_token, "Content-Type": "application/json"},
            timeout=2.0,
        )
        if resp.status_code == 200:
            return resp.json()
    except Exception as e:
        return {"success": False, "error": str(e)}
    return {"success": False, "error": "HTTP error"}


def check_points_8_to_13_worker_capabilities(worker_online: bool) -> Dict[int, Dict[str, Any]]:
    if not worker_online:
        na_msg = "Worker offline. Capability requires active worker on port 7799."
        return {
            8: {"point": 8, "name": "Project Manager Access", "accessible": False, "status": "FAIL", "message": na_msg},
            9: {"point": 9, "name": "Active Project Status", "project_open": False, "project_name": None, "status": "FAIL", "message": na_msg},
            10: {"point": 10, "name": "Media Pool Access", "accessible": False, "status": "FAIL", "message": na_msg},
            11: {"point": 11, "name": "Timeline Access & Creation", "accessible": False, "status": "FAIL", "message": na_msg},
            12: {"point": 12, "name": "Audio Subsystem Status", "accessible": False, "status": "FAIL", "message": na_msg},
            13: {"point": 13, "name": "Render Engine Status", "accessible": False, "status": "FAIL", "message": na_msg},
        }

    res = query_worker_op("get_capabilities")
    caps = res.get("result", {}) if res.get("success") else {}

    proj_res = query_worker_op("inspect_project")
    proj_info = proj_res.get("result", {}) if proj_res.get("success") else {}

    return {
        8: {
            "point": 8,
            "name": "Project Manager Access",
            "accessible": caps.get("project_management", False),
            "status": "PASS" if caps.get("project_management") else "FAIL",
        },
        9: {
            "point": 9,
            "name": "Active Project Status",
            "project_open": proj_info.get("name") is not None,
            "project_name": proj_info.get("name"),
            "status": "PASS" if proj_info.get("name") else "WARN",
            "message": f"Active project: '{proj_info.get('name')}'" if proj_info.get("name") else "No active project currently open.",
        },
        10: {
            "point": 10,
            "name": "Media Pool Access",
            "accessible": caps.get("media_import", False),
            "status": "PASS" if caps.get("media_import") else "FAIL",
        },
        11: {
            "point": 11,
            "name": "Timeline Access & Creation",
            "accessible": caps.get("timeline_creation", False),
            "clip_operations": caps.get("clip_operations", False),
            "status": "PASS" if caps.get("timeline_creation") else "FAIL",
        },
        12: {
            "point": 12,
            "name": "Audio Subsystem Status",
            "accessible": caps.get("audio_operations", False),
            "status": "PASS" if caps.get("audio_operations") else "FAIL",
        },
        13: {
            "point": 13,
            "name": "Render Engine Status",
            "accessible": caps.get("render", False),
            "status": "PASS" if caps.get("render") else "FAIL",
        },
    }


def check_point_14_latency_and_verdict(all_points: Dict[int, Dict[str, Any]]) -> Dict[str, Any]:
    worker_p = all_points.get(5, {})
    latency = worker_p.get("latency_ms", None)

    failures = [p["name"] for p in all_points.values() if p.get("status") == "FAIL"]
    warnings = [p["name"] for p in all_points.values() if p.get("status") == "WARN"]

    if not all_points.get(4, {}).get("running"):
        verdict = "RESOLVE_NOT_RUNNING"
        action = "Start DaVinci Resolve on your system."
    elif not all_points.get(5, {}).get("running"):
        verdict = "WORKER_NOT_CONNECTED"
        action = "In DaVinci Resolve, run Workspace > Scripts > Utility > ovio_worker to connect port 7799."
    elif len(failures) == 0:
        verdict = "READY"
        action = "DaVinci Resolve integration is 100% operational."
    else:
        verdict = "BLOCKED_WITH_FAILURES"
        action = f"Resolve failures: {', '.join(failures)}"

    return {
        "point": 14,
        "name": "End-to-End Latency & Verdict",
        "round_trip_ms": latency,
        "verdict": verdict,
        "recommended_action": action,
        "failures_count": len(failures),
        "warnings_count": len(warnings),
        "status": "PASS" if verdict == "READY" else ("WARN" if verdict == "WORKER_NOT_CONNECTED" else "FAIL"),
    }


def run_diagnostics(save_json: bool = True) -> Dict[str, Any]:
    results = {}

    p1 = check_point_1_os_arch()
    results[1] = p1

    p2 = check_point_2_install_path()
    results[2] = p2

    p3 = check_point_3_version_and_edition(p2.get("path"))
    results[3] = p3

    p4 = check_point_4_process_status()
    results[4] = p4

    p5 = check_point_5_worker_status()
    results[5] = p5

    p6 = check_point_6_scripting_api_modules()
    results[6] = p6

    p7 = check_point_7_python_abi_compatibility(p3.get("is_studio", False))
    results[7] = p7

    worker_online = p5.get("running", False)
    caps_results = check_points_8_to_13_worker_capabilities(worker_online)
    results.update(caps_results)

    p14 = check_point_14_latency_and_verdict(results)
    results[14] = p14

    full_report = {
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S UTC", time.gmtime()),
        "summary": {
            "verdict": p14["verdict"],
            "recommended_action": p14["recommended_action"],
            "edition": p3["edition"],
            "resolve_running": p4["running"],
            "worker_online": p5["running"],
        },
        "points": results,
    }

    if save_json:
        report_path = Path.cwd() / "DAVINCI_DIAGNOSTIC.json"
        try:
            with open(report_path, "w", encoding="utf-8") as f:
                json.dump(full_report, f, indent=2)
        except Exception:
            pass

    return full_report


def print_report(report: Dict[str, Any]):
    print("=" * 72)
    print("               OVIO - DAVINCI RESOLVE DIAGNOSTIC SUITE")
    print("=" * 72)
    print(f" Timestamp: {report['timestamp']}")
    print(f" Verdict:   {report['summary']['verdict']}")
    print(f" Action:    {report['summary']['recommended_action']}")
    print("-" * 72)

    for idx in range(1, 15):
        p = report["points"].get(idx, {})
        status = p.get("status", "INFO")
        badge = f"[{status}]"
        print(f" {badge:8s} Point {p.get('point', idx):2d}: {p.get('name', '')}")
        for k, v in p.items():
            if k not in ("point", "name", "status"):
                print(f"            {k}: {v}")

    print("=" * 72)


if __name__ == "__main__":
    rep = run_diagnostics(save_json=True)
    print_report(rep)
    if rep["summary"]["verdict"] in ("READY", "WORKER_NOT_CONNECTED"):
        sys.exit(0)
    sys.exit(1)
