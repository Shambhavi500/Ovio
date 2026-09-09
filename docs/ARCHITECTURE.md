# OVIO Multi-Agent Architecture and System Specification

## Overview

OVIO (Orchestration of Video Intelligence and Optimization) is an autonomous agentic video editing platform. It translates natural language directorial intent into deterministic, professional editing operations executed directly inside Blackmagic Design DaVinci Resolve.

Built for the **Agentic Cinema Hackathon**, OVIO incorporates:
1. **Google Cloud Agent Platform**: Gemini Enterprise multimodal understanding and reasoning engine.
2. **Parallel Partner Integration**: Parallel Search API and Model Context Protocol (MCP) adapter for grounded platform delivery standards and cinematic pacing conventions.
3. **DaVinci Resolve Native Worker**: In-process HTTP bridge enabling automated timeline operations on both Free and Studio editions.

---

## 1. System Topology

```text
+-----------------------------------------------------------------------------------+
|                                 USER / CLIENT                                      |
|                       (Next.js Web Interface / WebSocket)                         |
+-----------------------------------------+-----------------------------------------+
                                          |
                                          v
+-----------------------------------------------------------------------------------+
|                               FASTAPI ORCHESTRATOR                                |
|                                                                                   |
|                               +-------------------+                               |
|                               | AGENT 1: DIRECTOR |                               |
|                               +---------+---------+                               |
|                                         |                                         |
|                     +-------------------+-------------------+                     |
|                     |                   |                   |                     |
|                     v                   v                   v                     |
|            +-----------------+ +-----------------+ +-----------------+            |
|            |    AGENT 2:     | |    AGENT 4:     | |    AGENT 3:     |            |
|            |  MEDIA ANALYST  | |PARALLEL RESEARCH| |  EDIT PLANNER   |            |
|            | (Gemini Vision) | | (Parallel MCP)  | |(Edit DSL Engine)|            |
|            +--------+--------+ +--------+--------+ +--------+--------+            |
|                     |                   |                   |                     |
|                     +-------------------+-------------------+                     |
|                                         |                                         |
|                                         v                                         |
|                               +-------------------+                               |
|                               |     AGENT 5:      |                               |
|                               |  PLAN VALIDATOR   |                               |
|                               +---------+---------+                               |
|                                         |                                         |
|                                         v                                         |
|                               +-------------------+                               |
|                               |     AGENT 6:      |                               |
|                               | RESOLVE EXECUTOR  |                               |
|                               +---------+---------+                               |
|                                         |                                         |
|                     +-------------------+-------------------+                     |
|                     |                                       |                     |
|                     v                                       v                     |
|            +-----------------+                     +-----------------+            |
|            |  LOCAL WORKER   |                     |    AGENT 7:     |            |
|            | (Port 7799 IPC) |                     |    QA CRITIC    |            |
|            +--------+--------+                     +--------+--------+            |
|                     |                                       |                     |
|                     v (In-Process)                          v                     |
|            +-----------------+                     +-----------------+            |
|            | DAVINCI RESOLVE |                     |    AGENT 8:     |            |
|            | (Studio / Free) |                     |CORRECTION AGENT |            |
|            +-----------------+                     +-----------------+            |
+-----------------------------------------------------------------------------------+
```

---

## 2. Multi-Agent Roster and Responsibilities

### Agent 1: Director (Workflow Orchestrator)
- Receives user creative goals and selects execution pipelines.
- Coordinates data flow across specialized agents.
- Streams live progress and structured execution logs over WebSocket to the frontend.

### Agent 2: Media Analyst
- Inspects uploaded video files and photos.
- Uses Gemini multimodal capabilities to classify scenes, shot types, camera motions, and dialogue markers.
- Produces normalized media metadata catalogs.

### Agent 3: Edit Planner
- Translates creative instructions into the deterministic OVIO Edit DSL.
- Ingests grounded platform specifications from the Parallel Research Agent.
- Emits structured operation sequences (timeline creation, clip placement, trimming, subtitles, transitions, audio normalization, render targets).

### Agent 4: Parallel Research Agent (Partner Integration)
- Bridges real-world video delivery specifications into the planning loop.
- Connects to Parallel Search API and MCP tool protocol.
- Retrieves platform constraints:
  - Instagram Reels: 9:16 aspect ratio, 1080x1920, 2.2s pacing, -14 LUFS audio normalization.
  - TikTok: 9:16 aspect ratio, 1.8s pacing, safe margin bounds.
  - YouTube Shorts: 9:16 aspect ratio, mobile typography safe areas.
  - Theatrical Cinema: 2.39:1 DCI Scope, 24.0 fps, -24 LKFS/LUFS wide dynamic range.
- Ensures editing plans strictly comply with current platform delivery rules.

### Agent 5: Plan Validator
- Audits generated Edit Plans against DaVinci Resolve capabilities.
- Checks media file existence, boundary timestamps, transition parameters, and track indexes.
- Rejects invalid plans before execution to prevent timeline corruption.

### Agent 6: Resolve Executor
- Dispatches validated DSL commands to DaVinci Resolve.
- Routes commands via HTTP to the OVIO Worker bridge running inside Resolve.
- Collects millisecond-accurate execution metrics and error states.

### Agent 7: QA Critic
- Evaluates executed operations against the original directorial intent and Parallel platform targets.
- Inspects render output existence and video timeline integrity.
- Computes quality scores (0.0 to 1.0) and generates diagnostic feedback.

### Agent 8: Correction Agent
- Activated when the QA score falls below the passing threshold.
- Analyzes specific failed operations and modifies the DSL sequence.
- Reruns the validation-execution loop with a maximum retry ceiling.

---

## 3. Deterministic Edit DSL Specification

OVIO uses a strict JSON schema for all video edits, eliminating ambiguous LLM hallucination:

```json
{
  "goal": "Create a high-energy 9:16 vertical montage",
  "target_duration": 15.0,
  "aspect_ratio": "9:16",
  "platform": "instagram_reel",
  "operations": [
    {
      "operation": "import_media",
      "parameters": {
        "file_paths": ["C:\\Projects\\Ovio\\media\\clip1.mp4", "C:\\Projects\\Ovio\\media\\clip2.mp4"]
      }
    },
    {
      "operation": "create_timeline",
      "parameters": {
        "timeline_name": "OVIO_Reel_01",
        "aspect_ratio": "9:16",
        "width": 1080,
        "height": 1920
      }
    },
    {
      "operation": "add_clip_to_timeline",
      "parameters": {
        "clip_name": "clip1.mp4",
        "start_time": 0,
        "end_time": 72
      }
    },
    {
      "operation": "add_transition",
      "parameters": {
        "clip_name": "clip1.mp4",
        "transition_type": "cross_dissolve",
        "duration_frames": 12
      }
    },
    {
      "operation": "add_subtitle",
      "parameters": {
        "text": "SUMMER BLOCKBUSTER",
        "start_time": 0,
        "duration": 48
      }
    },
    {
      "operation": "adjust_audio",
      "parameters": {
        "track_index": 1,
        "volume_db": -14.0
      }
    },
    {
      "operation": "render_video",
      "parameters": {
        "output_path": "C:\\Projects\\Ovio\\projects\\proj_1\\renders\\output.mp4",
        "format": "mp4",
        "codec": "H264"
      }
    }
  ],
  "validation_requirements": [
    "Resolution must equal 1080x1920",
    "Audio loudness normalized to -14 LUFS",
    "Pacing within 2.5s per cut"
  ]
}
```

---

## 4. Google Cloud Platform and Cloud Storage Integration

OVIO uses Google Cloud services across the application lifecycle:
- **Gemini Enterprise Models**: Multimodal video and frame understanding via `google-genai` and `gemini-2.5-flash`.
- **Google Cloud Agent Builder**: Grounding search connectors and reasoning engines.
- **Google Cloud Storage (GCS)**: Archiving completed video renders and timeline state to cloud buckets (`gs://ovio-cinema-renders/renders/`).
- **Cloud Run Deployment Target**: Containerized backend and frontend services with zero infrastructure overhead.

---

## 5. Resilience and Graceful Fallback Guarantee

OVIO guarantees zero crashes:
- If DaVinci Resolve is not running or external IPC is restricted, the multi-agent planning, validation, QA, and correction loops still execute fully and report clear operational instructions.
- If the Parallel API key is not supplied or network connectivity is interrupted, the Parallel Research Agent automatically uses verified deterministic standards without blocking the user.
- If Google Cloud Storage credentials are not supplied, the Cloud Agent Builder logs an archival manifest locally without crashing.
