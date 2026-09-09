# DaVinci Resolve Capabilities & Architecture Guide

## Executive Overview
OVIO (Orchestration of Video Intelligence & Optimization) bridges multimodal AI agents with Blackmagic Design's DaVinci Resolve.

This document describes the integration architecture, differences between DaVinci Resolve Free and Studio editions, the OVIO Worker design, and supported timeline operations.

---

## 1. DaVinci Resolve Architecture: Studio vs. Free Edition

### The External Scripting Limitation
Blackmagic Design provides a Python scripting API (`fusionscript.dll` / `fusionscript.so`) allowing automated control over projects, media pools, timelines, and rendering.

- **DaVinci Resolve Studio (Commercial Edition)**:
  - Supports full bidirectional external IPC via `bmd.scriptapp("Resolve")`.
  - External applications (like the OVIO FastAPI backend) can directly instantiate the `Resolve` object from outside the application process.

- **DaVinci Resolve Free Edition**:
  - Restricts external IPC calls (`bmd.scriptapp("Resolve")` returns `None` after a 5-7 second timeout).
  - **Internal Scripting is fully supported**: Scripts executed *from within* DaVinci Resolve (via `Workspace > Scripts > Utility`) run in the local Resolve process and have 100% unrestricted access to the `Resolve` object and all API methods.

---

## 2. The OVIO Worker Bridge (`worker/ovio_worker.py`)

To deliver full DaVinci Resolve automation on **both Free and Studio editions**, OVIO features a decoupled local worker bridge:

```
┌─────────────────────────────────┐           ┌─────────────────────────────────┐
│     OVIO FastAPI Backend        │           │    DaVinci Resolve (Free/Studio)│
│  (http://127.0.0.1:8000)        │           │                                 │
│                                 │   HTTP    │   ┌──────────────────────────┐  │
│  ┌───────────────────────────┐  │  Port     │   │   OVIO Worker            │  │
│  │   resolve_adapter.py      │──┼── 7799 ───┼──>│   (ovio_worker.py)       │  │
│  │   (HTTP + IPC Client)     │  │  POST     │   │   Running inside Resolve │  │
│  └───────────────────────────┘  │           │   └─────────────┬────────────┘  │
│                                 │           │                 │ in-process    │
│  ┌───────────────────────────┐  │           │                 ▼               │
│  │   connection.py           │  │           │   ┌──────────────────────────┐  │
│  │   - 20s Cooldown          │  │           │   │   DaVinci Resolve API    │  │
│  │   - Tasklist Process Check│  │           │   │   (bmd.scriptapp)        │  │
│  └───────────────────────────┘  │           │   └──────────────────────────┘  │
└─────────────────────────────────┘           └─────────────────────────────────┘
```

### Worker Activation Instructions
1. Open DaVinci Resolve.
2. In the top navigation bar, click:
   `Workspace` → `Scripts` → `Utility` → `ovio_worker`.
3. The OVIO Worker starts a lightweight HTTP server on `http://127.0.0.1:7799`.
4. The OVIO backend detects the worker within 20 milliseconds, and the UI status turns green (`Connected`).

---

## 3. High-Performance Non-Blocking Connection Design

### The Problem
Calling `bmd.scriptapp("Resolve")` when Resolve is running on the Free edition blocks the calling thread for ~5 to 7 seconds before returning `None`. If called on every poll or UI refresh, the entire application freezes.

### The Solution Implemented in `backend/app/integrations/davinci/`
1. **Local Worker First**: Checks `http://127.0.0.1:7799/execute` with a 0.5-second timeout.
2. **20-Second Cooldown on External Probes**: Prevents repetitive 5-second blocking calls.
3. **Process Detection via `tasklist`**:
   - Checks if `Resolve.exe` is running.
   - If running but IPC returns `None`, accurately identifies the Free edition constraint and outputs actionable guidance.
4. **Sub-millisecond Warm Cache**:
   - Caches capability probes for 15 seconds.
   - Returns instantaneous responses (<0.01ms) on warm reads, keeping the UI dashboard completely fluid.

---

## 4. Current Machine Status

Raw probe from `DAVINCI_CAPABILITIES.json`:

```json
{
  "connected": false,
  "version": null,
  "project_management": false,
  "media_import": false,
  "timeline_creation": false,
  "clip_operations": false,
  "subtitle_operations": false,
  "audio_operations": false,
  "render": false,
  "error": "DaVinci Resolve is running, but external scripting IPC is restricted (Free edition). In DaVinci Resolve, run 'Workspace > Scripts > Utility > ovio_worker' to connect via OVIO Worker."
}
```

---

## 5. Supported Operations Matrix

When connected (via Worker or Studio external IPC), OVIO executes the following timeline operations:

| Operation | Parameters | Description |
| :--- | :--- | :--- |
| `import_media` | `file_paths: list[str]` | Imports video and photo files into the Media Pool root folder. |
| `create_timeline` | `timeline_name: str` | Creates a new timeline inside the active project. |
| `add_clip_to_timeline` | `clip_name: str, start_time: int, end_time: int` | Appends media clips to specified video/audio tracks. |
| `add_subtitle` | `text: str, start_time: int, duration: int` | Creates stylized text/subtitles on the subtitle track. |
| `add_transition` | `clip_name: str, transition_type: str` | Inserts cross dissolves and cut transitions. |
| `adjust_audio` | `track_index: int, volume_db: float` | Normalizes audio levels across tracks. |
| `render_timeline` | `output_path: str, format: str` | Exports and renders the final timeline to disk. |

When disconnected, the backend reports `RESOLVE_NOT_CONNECTED` gracefully, and the complete multi-agent workflow (analysis, edit plan synthesis, plan validation, QA critique, and correction replanning) executes without crashing or hanging.
