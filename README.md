<p align="center">
  <img src="logo/logo.png" alt="OVIO Logo" width="420" />
</p>

<p align="center">
  <strong>Autonomous Cinema-Grade Video Production Platform</strong><br>
  Built with Gemini Multimodal AI, Google Cloud Agent Builder, and Parallel Search MCP<br>
  Submitted to <em>Agentic Cinema: The Blockbuster Hackathon</em>
</p>

<p align="center">
  <a href="#quick-start">Quick Start</a> |
  <a href="https://youtu.be/B8040l4kvBw"><strong>YouTube Demo</strong></a> |
  <a href="#video-demonstration">Demo Walkthrough</a> |
  <a href="#autonomous-multi-agent-topology">Multi-Agent Architecture</a> |
  <a href="#google-cloud-integration">Google Cloud</a> |
  <a href="#partner-integration-parallel">Parallel Partner</a> |
  <a href="#automated-testing-and-verification">Validation Matrix</a>
</p>

---

## Executive Summary

OVIO is an autonomous multi-agent video orchestration system designed to transform unorganized raw footage into cinema-grade DaVinci Resolve productions. Powered by Google Gemini 2.5 multimodal models and Google Cloud Agent Platform, OVIO integrates **Parallel** as its ecosystem partner to inject real-world media delivery standards, aspect ratio rules, and broadcast loudness benchmarks into every edit decision.

Instead of tedious manual slicing, track alignment, and color-matching, editors simply submit natural language directives like:

> *"Cut a high-tempo 9:16 Instagram Reel from this footage with bold subtitles, cross-dissolve transitions, and audio normalized to -14 LUFS."*

OVIO ingests the assets, analyzes keyframes multimodally, retrieves live platform specs via Parallel, constructs an edit plan, validates timecodes, dispatches operations to DaVinci Resolve through an in-process worker, evaluates render output quality, and self-heals any discrepancies through an automated correction loop.

---

## Submission Details

- **Hackathon**: Agentic Cinema: The Blockbuster Hackathon (Devpost)
- **Primary Platform**: Google Cloud (Gemini 2.5 Flash / Pro, Google Cloud Agent Builder, Cloud Storage)
- **Selected Partner**: **Parallel** (Parallel Search API and Model Context Protocol Adapter)
- **Open Source License**: Apache License 2.0 (see [LICENSE](LICENSE))
- **Primary Host Engine**: DaVinci Resolve Studio / Free on Windows 11
- **YouTube Video**: [https://youtu.be/B8040l4kvBw](https://youtu.be/B8040l4kvBw)

---

## Video Demonstration

A full 3-minute video walkthrough of OVIO demonstrating multi-agent planning, Parallel media research, and DaVinci Resolve execution is available on YouTube and included directly in the repository:

- **YouTube Video Demonstration**: [https://youtu.be/B8040l4kvBw](https://youtu.be/B8040l4kvBw)
- **Master Video File**: [`demo_video/ovio_demo_video_with_subs.mp4`](demo_video/ovio_demo_video_with_subs.mp4)
- **Embedded Subtitles**: [`demo_video/ovio_demo_subtitles.srt`](demo_video/ovio_demo_subtitles.srt)
- **Autonomous Generator**: [`demo_video/generate_demo_video.py`](demo_video/generate_demo_video.py)

### Demo Video Chapters
1. **0:00 - 0:25**: Introduction and The Post-Production Problem
2. **0:25 - 0:55**: Architecture Overview: 8 Autonomous Agents
3. **0:55 - 1:30**: Gemini Multimodal Ingestion and Vision Analysis
4. **1:30 - 2:00**: Partner Deep Dive: Parallel Search API and Media Specs
5. **2:00 - 2:30**: DaVinci Resolve Native Worker and Timeline Execution
6. **2:30 - 3:00**: QA Critic, Self-Healing Correction Loop, and Cloud Backup

---

## Autonomous Multi-Agent Topology

OVIO employs an 8-agent orchestration pipeline where every agent has a single, verifiable responsibility:

```text
[ User Natural Language Command ]
                 │
                 ▼
     [ Agent 1: Director Agent ] ──> Clarifies intent, pacing, target format
                 │
                 ▼
[ Agent 2: Multimodal Ingestion ] ──> Video sampling, Gemini 2.5 vision analysis
                 │
                 ▼
[ Agent 4: Parallel Researcher ] ──> Queries Parallel Search API / MCP for delivery specs
                 │
                 ▼
   [ Agent 3: Edit Planner ] ────> Generates declarative Edit DSL operations
                 │
                 ▼
  [ Agent 5: Plan Validator ] ───> Checks timecodes, collisions, and schema safety
                 │
                 ▼
 [ Agent 6: Resolve Executor ] ──> Sends JSON payload to DaVinci worker (port 7799)
                 │
                 ▼
    [ Agent 7: QA Critic ] ──────> Evaluates duration, loudness, and cut coherence
                 │
         ┌───────┴───────┐
      Passed          Failed
         │               │
         ▼               ▼
[ Google Cloud ]   [ Agent 8: Correction Agent ]
   Storage Backup        │ (Diagnoses root cause, patches plan)
   gs://...              └───────> Loops back to Agent 5 / 6
```

### Agent Roles and Responsibilities

| Agent | Name | Implementation File | Responsibility |
| :--- | :--- | :--- | :--- |
| **Agent 1** | Director | [`backend/app/agents/director.py`](backend/app/agents/director.py) | Interprets natural language prompt into high-level cinematic directives and narrative goals. |
| **Agent 2** | Multimodal Analyst | [`backend/app/agents/media_analyst.py`](backend/app/agents/media_analyst.py) | Samples video frames, inspects metadata, and evaluates shot composition using Gemini vision. |
| **Agent 4** | Parallel Researcher | [`backend/app/agents/research_agent.py`](backend/app/agents/research_agent.py) | Queries Parallel Search API / MCP for platform-accurate delivery specs, resolutions, and loudness. |
| **Agent 3** | Edit Planner | [`backend/app/agents/planner.py`](backend/app/agents/planner.py) | Assembles raw media segments into an optimized, chronological Edit DSL plan. |
| **Agent 5** | Plan Validator | [`backend/app/agents/validator.py`](backend/app/agents/validator.py) | Enforces non-overlapping timecodes, track boundaries, and valid export presets. |
| **Agent 6** | Resolve Executor | [`backend/app/agents/executor.py`](backend/app/agents/executor.py) | Translates DSL operations into DaVinci Resolve scripting calls via the local worker bridge. |
| **Agent 7** | QA Critic | [`backend/app/agents/qa_critic.py`](backend/app/agents/qa_critic.py) | Inspects render artifacts to ensure compliance with duration, aspect ratio, and quality. |
| **Agent 8** | Correction Agent | [`backend/app/agents/correction_agent.py`](backend/app/agents/correction_agent.py) | Autonomous self-healing: isolates failed operations and synthesizes corrective edit plans. |

---

## Google Cloud Integration

OVIO uses Google Cloud services across its entire lifecycle:

1. **Gemini 2.5 Flash and Pro (`google-genai` SDK)**:
   - Primary reasoning and multimodal vision engine.
   - Keyframe analysis, scene classification, transcript-free dialogue pacing, and cinematic style suggestions.
   - Code location: [`backend/app/core/ai.py`](backend/app/core/ai.py).

2. **Google Cloud Agent Platform / Agent Builder**:
   - Orchestrates multi-step agent transitions with state persistence.
   - Code location: [`backend/app/integrations/google_cloud/agent_builder.py`](backend/app/integrations/google_cloud/agent_builder.py).

3. **Google Cloud Storage (GCS) Cloud Archiving**:
   - Automatically uploads finalized timeline renders and QA validation certificates to cloud storage (`gs://ovio-cinema-renders/renders/`).
   - REST endpoints: `GET /api/gcp/status` and `POST /api/gcp/backup`.

### Runtime GCP Verification
Run the cloud diagnostic to verify Google Cloud readiness:
```bash
python scripts/diagnostics/check_partner_and_gcp.py
```

---

## Partner Integration: Parallel

**Partner Selected**: [Parallel](https://parallel.ai/) (Search API and Model Context Protocol Adapter)

### Why Parallel?
Post-production pipelines fail in the real world when delivery specifications are outdated or guessed. Social platforms change maximum bitrates, safe zones, and aspect ratio tolerances frequently. Parallel provides real-time web grounding and domain search so OVIO agents never hallucinate video constraints.

### How Parallel is Integrated in Code
1. **Parallel Client and MCP Adapter**:
   - Location: [`backend/app/integrations/parallel/client.py`](backend/app/integrations/parallel/client.py).
   - Direct HTTP client interfacing with Parallel AI Search API (`https://api.parallel.ai/v1`).
   - MCP protocol tools: `search_media_specs`, `get_platform_delivery_standards`, and `lookup_audio_loudness`.
   - Built-in verified deterministic fallback guaranteeing uninterrupted operation in offline or air-gapped environments.

2. **Agent 4: Parallel Research Agent**:
   - Location: [`backend/app/agents/research_agent.py`](backend/app/agents/research_agent.py).
   - Ingests the director query and queries Parallel for aspect ratio, target resolution, frame rate, audio loudness (LUFS), and safe title margins.
   - Feeds extracted specifications directly into Agent 3 (Edit Planner).

3. **REST Endpoints**:
   - `GET /api/parallel/status`: Returns client connectivity and configuration state.
   - `POST /api/parallel/research`: Accepts a prompt and returns grounded video constraints.

---

## DaVinci Resolve Native Worker and Edit DSL

### Non-Blocking Architecture
On Windows, DaVinci Resolve Free edition blocks external socket IPC (`bmd.scriptapp('Resolve')` returns `None`). To overcome this without requiring the paid Studio dongle, OVIO provides an in-process worker bridge:

1. [`worker/ovio_worker.py`](worker/ovio_worker.py) runs *inside* DaVinci Resolve via the native menu: `Workspace > Scripts > Utility > ovio_worker`.
2. The worker hosts a lightweight HTTP server on port 7799 with direct access to the global `resolve` and `fusion` objects.
3. The backend [`backend/app/integrations/davinci/adapter.py`](backend/app/integrations/davinci/adapter.py) dispatches declarative operations asynchronously without UI freezes.

### Declarative Edit DSL Operations
- `create_project`: Initializes a clean Resolve project with target frame rate.
- `create_timeline`: Creates timeline with specified resolution and aspect ratio (e.g. 1080x1920 for 9:16).
- `import_media`: Adds video, audio, and photo assets to the media pool.
- `add_clip_to_timeline`: Places clips on designated video/audio tracks with in/out points.
- `add_transition`: Applies transitions (Cross Dissolve, Dip to Color, Edge Wipe).
- `normalize_audio`: Sets target loudness levels (e.g. -14 LUFS for streaming).
- `render_video`: Configures render presets and triggers delivery rendering.

---

## Repository Structure

The repository is organized into distinct, clean layers:

```text
Ovio/
├── LICENSE                        # Official Apache License 2.0
├── README.md                      # Blockbuster hackathon documentation
├── .env.example                   # Environment configuration template
├── .gitignore                     # Git ignore rules for node, python, cache
│
├── backend/                       # FastAPI Backend Engine
│   ├── requirements.txt           # Pinned production dependency manifest
│   └── app/
│       ├── agents/                # 8 Autonomous AI Agents
│       │   ├── director.py        # Agent 1: Director
│       │   ├── media_analyst.py   # Agent 2: Multimodal Ingestion
│       │   ├── planner.py         # Agent 3: Edit Planner
│       │   ├── research_agent.py  # Agent 4: Parallel Research Agent
│       │   ├── validator.py       # Agent 5: Plan Validator
│       │   ├── executor.py        # Agent 6: Execution Engine
│       │   ├── qa_critic.py       # Agent 7: QA Critic
│       │   └── correction_agent.py# Agent 8: Correction Agent
│       ├── integrations/
│       │   ├── parallel/          # Parallel Search API & MCP Client
│       │   ├── google_cloud/      # Google Cloud Agent Platform & GCS
│       │   └── davinci/           # DaVinci Resolve worker & IPC adapter
│       ├── core/                  # Gemini client, config, logger, schemas
│       └── services/              # Workflow orchestration and project storage
│
├── frontend/                      # Next.js 16 App Router UI
│   ├── src/app/                   # Dashboard and workspace views
│   ├── src/components/            # AI command prompt, media cards, timeline view
│   └── src/lib/                   # API client and WebSocket handlers
│
├── worker/                        # DaVinci Resolve Native Worker Bridge
│   ├── ovio_worker.py             # In-process script executed in Resolve
│   ├── resolve_worker.py          # Standalone background daemon
│   └── install_worker_script.py   # Auto-installer to Resolve Utility folders
│
├── demo_video/                    # Hackathon 3-Minute Demo Video
│   ├── README.md                  # Trailer overview and re-render guide
│   ├── ovio_demo_video_with_subs.mp4 # Subtitled blockbuster demo trailer
│   ├── ovio_demo_subtitles.srt    # Spoken narration subtitle file
│   └── generate_demo_video.py     # Autonomous rendering pipeline script
│
├── docs/                          # Architecture Specifications and Audits
│   ├── ARCHITECTURE.md            # Multi-agent architecture and Edit DSL
│   ├── DAVINCI_INTEGRATION.md     # DaVinci worker IPC bridge specification
│   ├── design.md                  # Design system and typography rules
│   ├── masterplan.md              # Technical master plan
│   └── audits/                    # Test matrices and diagnostic reports
│
├── scripts/                       # Operational and Diagnostic Utilities
│   ├── run_backend.py             # Backend server launcher
│   ├── run_diagnostics.py         # Unified diagnostic runner
│   └── diagnostics/               # Diagnostic CLI scripts
│       ├── check_partner_and_gcp.py # Parallel and Google Cloud tester
│       └── check_resolve_ipc.py   # DaVinci IPC probe
│
├── tests/                         # Automated Validation Test Suite
│   ├── fixtures/                  # Audio, photo, and video test media
│   ├── test_e2e_all.py            # Comprehensive E2E suite (Tests A-I)
│   └── test_browser_e2e.py        # Headless Chrome DevTools Protocol suite
│
├── logo/                          # Brand Identity Assets
│   └── logo.png                   # Official OVIO brandmark
│
├── media/                         # Local media storage directory
└── projects/                      # Local project database directory
```

---

## Automated Testing and Verification

OVIO includes a comprehensive automated test suite verifying every component from capabilities detection through partner search and cloud archiving.

Run the test suite with:
```bash
python tests/test_e2e_all.py
```

### Full System Test Matrix (10/10 Tests Passed)

| Test ID | Test Name | Focus Area | Status | Result Summary |
| :--- | :--- | :--- | :--- | :--- |
| **Caps** | Capabilities Detection | DaVinci Resolve IPC | **PASS** | Non-blocking probe completed in 1.1s. |
| **Test F** | Project CRUD Lifecycle | Storage and API | **PASS** | Created, renamed, uploaded media, and deleted cleanly. |
| **Test A** | Photo-only Montage | Vision and Pacing | **PASS** | Generated 7 ops from multi-image analysis. |
| **Test B** | Video-only Highlight | Video Analysis | **PASS** | Frame sampling and high-tempo teaser construction. |
| **Test C** | Mixed Media Showcase | Multimodal Ingestion | **PASS** | Unified photos and videos without schema errors. |
| **Test D** | Social Reel (9:16) | Aspect Ratio Rules | **PASS** | Formatted vertical 1080x1920 reel with captions. |
| **Test E** | Audio and Transitions | Sound and FX | **PASS** | Normalized audio to -14 LUFS with cross dissolves. |
| **Test G** | Correction Loop | Self-Healing Repair | **PASS** | Agent 8 diagnosed error and generated replacement plan. |
| **Test H** | Parallel Partner | Web Grounding | **PASS** | Retrieved grounded media specs via Parallel Search. |
| **Test I** | Google Cloud Platform | Storage and Builder | **PASS** | Render backup verified to `gs://ovio-cinema-renders/`. |

---

## Judging Criteria Alignment

| Criteria | Weight | How OVIO Delivers |
| :--- | :--- | :--- |
| **Technical Execution and Functionality** | 40% | Full end-to-end pipeline operating against DaVinci Resolve via non-blocking worker IPC. Zero UI freezes, real-time WebSocket progress, 10/10 automated tests passing. |
| **Google Cloud and Partner Integration** | 30% | Deep integration of Gemini 2.5 multimodal models via `google-genai` SDK, Google Cloud Agent Platform, Cloud Storage render backup, and **Parallel** Search API and MCP tools. |
| **Innovation and Creativity** | 20% | Declarative Edit DSL, autonomous self-healing correction loop that fixes failed edits without human intervention, and cross-modal timeline orchestration. |
| **Presentation and Documentation** | 10% | Clean, restructured repository with Apache 2.0 license, full 3-minute video demonstration, detailed architecture documentation, and zero-clutter root. |

---

## Quick Start

### 1. Prerequisites
- Python 3.10+ (tested on Python 3.13)
- Node.js 18+ and npm
- DaVinci Resolve 19 or 20 (Free or Studio)
- Windows 10/11 or macOS

### 2. Environment Setup
Clone the repository and configure your environment:
```bash
git clone https://github.com/Shambhavi500/Ovio.git
cd Ovio
cp .env.example .env
```

Edit `.env` with your API keys:
```env
GEMINI_PRIMARY_API_KEY=your_gemini_api_key_here
PARALLEL_API_KEY=your_parallel_api_key_here
GOOGLE_CLOUD_PROJECT=your_gcp_project_id
```

### 3. Backend Setup
```bash
pip install -r backend/requirements.txt
python scripts/run_backend.py
```
Backend API will be accessible at `http://127.0.0.1:8000` (Swagger docs at `/docs`).

### 4. Frontend Setup
In a separate terminal:
```bash
cd frontend
npm install
npm run dev
```
Open `http://localhost:3000` to access the OVIO studio workspace.

### 5. DaVinci Resolve Worker Setup
1. Launch DaVinci Resolve.
2. Ensure `worker/ovio_worker.py` is present in your Resolve utility scripts folder:
   - Windows: `%APPDATA%\Blackmagic Design\DaVinci Resolve\Support\Fusion\Scripts\Utility\`
3. In DaVinci Resolve, click `Workspace > Scripts > Utility > ovio_worker`.
4. The worker will listen on port 7799 and connect instantly to the backend.

### 6. Run System Diagnostics
Verify that all components are connected and operational:
```bash
python scripts/run_diagnostics.py
```

---

## License

This project is licensed under the Apache License 2.0. See the [LICENSE](LICENSE) file for details.
