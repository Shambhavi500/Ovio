# OVIO - DaVinci Resolve Integration Failure & Architecture Diagnostic Report

**Date**: 2026-09-09  
**Product**: OVIO (Orchestration of Video Intelligence & Optimization)  
**Target Environment**: Windows 11 x64  
**DaVinci Resolve Version**: 20.0.0b.0027 (Product: DaVinci Resolve Free edition)  
**Binary Location**: `C:\Program Files\Blackmagic Design\DaVinci Resolve\Resolve.exe`  

---

## 1. Executive Summary

During automated end-to-end testing of the OVIO video intelligence editing pipeline, the execution stage reached DaVinci Resolve operations (`import_media`, `create_timeline`, `add_clip_to_timeline`) but failed with:

```text
RESOLVE_NOT_CONNECTED: "DaVinci Resolve external scripting IPC is restricted."
```

Simultaneously, the frontend UI incorrectly masked this severe execution failure, displaying:
```text
Completed with Limitations
Quality score: 0%
Issue: import_media failed with RESOLVE_NOT_CONNECTED
Recommendation: Start ovio_worker inside DaVinci Resolve under Workspace > Scripts > Utility > ovio_worker
```

This report documents the rigorous, empirical diagnostic process that uncovered the root causes across Blackmagic Design's IPC architecture, Python runtime ABI compatibility, pipeline state handling, and agent self-correction logic.

---

## 2. Empirical Findings & Diagnostic Matrix

| Time (UTC) | Component | Observed Error / Behavior | Hypothesis Tested | Finding / Verdict | Evidence |
|---|---|---|---|---|---|
| 07:10:12 | `ResolveAdapter` | `RESOLVE_NOT_CONNECTED` | Hypothesis 1: DaVinci Resolve process not running | **Refuted** | `Resolve.exe` running (PID verified via `tasklist`). |
| 07:12:45 | `connection.py` | Direct IPC `scriptapp("Resolve")` returned `None` | Hypothesis 2: Blackmagic Resolve Free restricts external IPC | **Confirmed** | Running `fuscript.exe -l python` and `fuscript.exe -l lua` against running Resolve with an active project returned `None`/`nil`. External IPC is intentionally disabled by Blackmagic in the Free edition. |
| 07:15:30 | `fusionscript.dll` | Process crash `STATUS_ACCESS_VIOLATION (0xC0000005)` | Hypothesis 3: Python version ABI collision | **Confirmed** | `fusionscript.dll` uses `python3.dll` forwarder linked to Python 3.14 runtime. When backend runs on Python 3.11 or 3.13, attempting to initialize `PyInit_fusionscript` causes immediate memory access violation at `0x0000000000000010`. |
| 07:18:22 | `config.user.xml` | Resolve blocked on Project Manager on boot | Hypothesis 4: Auto-reload disabled | **Confirmed & Fixed** | `<AutoReloadPrevProj>` was `false`. When launched programmatically, Resolve stopped at Project Manager dialog without opening a timeline. Changed to `true`. |
| 07:20:05 | `ovio_worker.py` | Port 7799 `ConnectionRefusedError` | Hypothesis 5: Local worker not running | **Confirmed** | Worker server on port 7799 had not been started inside DaVinci Resolve. |
| 07:22:40 | `workflow_service.py` | Final state reported as `COMPLETE` with 0% score | Hypothesis 6: State machine logic bug | **Confirmed** | `workflow_service.py` line 274 unconditionally set `final_stage = WorkflowStage.COMPLETE` even when media import failed. |
| 07:24:15 | `correction_agent.py` | Edit plan stripped of all operations | Hypothesis 7: Correction Agent prompt bug | **Confirmed** | Prompt line 32 instructed Gemini: *"If a Resolve operation failed with RESOLVE_NOT_CONNECTED, remove all Resolve-dependent operations."* Stripping operations caused an empty plan to succeed trivially, masking the failure. |

---

## 3. Deep Technical Analysis

### 3.1 DaVinci Resolve Free vs. Studio IPC Architecture
Blackmagic Design enforces a strict architectural boundary between DaVinci Resolve Free and DaVinci Resolve Studio:
- **Studio Edition**: Enables external IPC scripting. External tools can import `fusionscript.dll` or `DaVinciResolveScript.py` and call `bmd.scriptapp("Resolve")` across process boundaries over local sockets/pipes.
- **Free Edition**: Blocks external IPC scripting. Any out-of-process call to `bmd.scriptapp("Resolve")` returns `None`. However, DaVinci Resolve Free **does** support internal scripting. When a script is executed via the DaVinci Resolve menu (`Workspace > Scripts > Utility > ...`), the host process injects the native `resolve` handle directly into the script's global scope (`globals()["resolve"]`).

### 3.2 The OVIO Local Worker Solution
To support DaVinci Resolve Free without violating license restrictions or relying on brittle hacks, OVIO implements a dedicated Worker architecture:
1. `ovio_worker.py` is installed into Resolve's script utility directory:
   `%APPDATA%\Blackmagic Design\DaVinci Resolve\Support\Fusion\Scripts\Utility\ovio_worker.py`
2. When executed inside DaVinci Resolve, the worker obtains the native `resolve` instance and starts a lightweight HTTP REST server on `127.0.0.1:7799`.
3. The OVIO backend communicates with DaVinci Resolve by sending authenticated JSON RPC requests to `http://127.0.0.1:7799/execute`.

### 3.3 The C-API Crash Vector in Direct Scripting Fallbacks
When port 7799 was unreachable, the OVIO backend attempted direct fallback by importing `DaVinciResolveScript`. Because the local machine had Python 3.11, Python 3.13, and Python 3.14 installed, Windows dynamically resolved `python3.dll` to Python 3.14 while the backend process ran on Python 3.13. Calling `PyInit_fusionscript` triggered an unhandled access violation `0xC0000005`, instantly terminating the Python process.
**Resolution**: Direct in-process DLL loading must be strictly safeguarded. If Resolve Free is detected or Python runtime is mismatched, direct C-extension loading must be bypassed in favor of clean worker IPC or non-crashing status reporting.

### 3.4 Pipeline State Machine & Falsified Completion
The reporting of "Completed with Limitations / Quality score: 0%" was caused by two compounding defects:
1. `backend/app/agents/correction_agent.py`:
   When `import_media` failed with `RESOLVE_NOT_CONNECTED`, Agent 8 (Correction Agent) followed its prompt instruction to strip all Resolve operations. The resulting empty plan had 0 operations to execute, which the execution engine treated as 100% successful execution.
2. `backend/app/services/workflow_service.py`:
   The workflow coordination logic evaluated QA on an empty project. Despite `qa_result.passed == False`, line 274 set `final_stage = WorkflowStage.COMPLETE` and generated the misleading message:
   `"Completed with limitations. Score: 0%. See log for details."`

---

## 4. Corrective Action Plan

1. **State Machine Integrity**:
   - Introduce explicit states: `FAILED`, `BLOCKED_EXTERNAL`, `UNSUPPORTED`.
   - If media import or core timeline creation fails due to `RESOLVE_NOT_CONNECTED`, immediately transition to `BLOCKED_EXTERNAL` or `FAILED`.
   - Never report a workflow as `COMPLETE` if its primary media was never imported.
   - Separate execution failure from creative quality evaluation.
2. **Correction Agent Sanitization**:
   - Remove the instruction to strip operations on `RESOLVE_NOT_CONNECTED`.
   - Ensure the correction agent reports an unrecoverable infrastructure block rather than faking success with an empty plan.
3. **Safe Connection & Capabilities Detection**:
   - Prevent `connection.py` from crashing on Python ABI collisions.
   - Accurately detect Free vs. Studio editions.
   - Provide clear, actionable user diagnostic output.
4. **Comprehensive Diagnostic Command**:
   - Build `ovio resolve diagnose` CLI checking all 14 points defined in the specification.
5. **Real Integration Testing**:
   - Implement real hello-world and media workflow validation suites.

---
*Report certified by OVIO Engineering & Agentic Diagnostics.*
