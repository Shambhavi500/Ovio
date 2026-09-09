# OVIO Bug Fix & Resolution Log

This document records all identified issues, root causes, reproduction steps, applied fixes, and regression test results during the OVIO system repair and validation.

---

### BUG-01: Severe Thread Blocking on DaVinci Resolve Free Edition

- **Severity**: Critical (P0)
- **Symptom**: Dashboard hung indefinitely on `"Checking Resolve..."` and `"Loading projects..."`. Every API request took 5-7 seconds.
- **Root Cause**: On Windows, DaVinci Resolve Free edition blocks external socket IPC (`bmd.scriptapp('Resolve')`). The Blackmagic scripting library blocks the thread for 5-7 seconds before returning `None`.
- **Reproduction**: Call `bmd.scriptapp("Resolve")` while DaVinci Resolve Free edition is running.
- **Fix**:
  1. Implemented fast process detection (`is_resolve_process_running()` via `tasklist`) in `backend/app/integrations/davinci/connection.py`.
  2. Implemented a 20-second cooldown timer (`_check_cooldown`) preventing repeated external calls.
  3. Probed the local HTTP worker (`http://127.0.0.1:7799`) first with a 0.5s timeout.
- **Files Modified**: `backend/app/integrations/davinci/connection.py`, `backend/app/integrations/davinci/capabilities.py`.
- **Verification**: Capability checks execute in **0.0 ms** from cache; no thread blocking.

---

### BUG-02: Capabilities Cache Timestamp Invalidation Bug

- **Severity**: High (P1)
- **Symptom**: Cache was immediately invalidated, re-triggering the slow external probe on every single poll.
- **Root Cause**: `_CACHE_TIME = time.time()` was captured *before* the external call rather than *after*, leading to premature TTL expiration when calls were slow.
- **Fix**: Moved timestamp assignment to after capability check completion and extended `_CACHE_TTL` to 15.0s.
- **Files Modified**: `backend/app/integrations/davinci/capabilities.py`.
- **Verification**: Verified zero requests to external scripting layer while cache is active.

---

### BUG-03: Media Pipeline Crash on Photo Assets (JPG, PNG, WEBP)

- **Severity**: High (P1)
- **Symptom**: Passing photo files to ingestion failed with `ffmpeg` probe errors or empty video stream metadata.
- **Root Cause**: `backend/app/integrations/media/probe.py` assumed all input media contained video streams with frame rates and codecs.
- **Fix**:
  1. Integrated Pillow (`PIL.Image`) to inspect image dimensions, color mode, and format.
  2. Enhanced `backend/app/agents/media_analyst.py` to support photo analysis via Gemini `google.genai.types.Part.from_bytes`.
- **Files Modified**: `backend/app/integrations/media/probe.py`, `backend/app/agents/media_analyst.py`.
- **Verification**: `Test A (Photo-only Montage)` and `Test C (Mixed Media Showcase)` pass 100%.

---

### BUG-04: Missing Multipart Media Upload & Thumbnail Streaming API

- **Severity**: Medium (P2)
- **Symptom**: Uploading files in the web UI did not save files to project directories or render image thumbnails.
- **Root Cause**: Backend lacked a multipart file upload route and a static media streaming route with security guards.
- **Fix**:
  1. Added `POST /api/projects/{id}/media/upload` accepting `UploadFile` lists and persisting to `projects/{id}/media/`.
  2. Added `GET /api/media/file` with path traversal protection to securely serve image and video preview thumbnails.
- **Files Modified**: `backend/app/api/routes.py`, `backend/app/integrations/project_manager/manager.py`.
- **Verification**: Verified via `test_e2e_all.py` Test F and browser UI card previews.

---

### BUG-05: Missing Project Delete & Rename Endpoints in Frontend UI

- **Severity**: Medium (P2)
- **Symptom**: Users could not rename or delete projects from the dashboard.
- **Root Cause**: Frontend `ProjectCard` and `page.tsx` lacked delete and rename action handlers and state updates.
- **Fix**:
  1. Added inline rename modal and delete confirmation trigger in `ProjectCard`.
  2. Implemented `api.projects.rename` and `api.projects.delete` handlers in `page.tsx`.
- **Files Modified**: `frontend/src/app/page.tsx`.
- **Verification**: Verified project rename and deletion via backend API and browser automation.

---

### BUG-06: Frontend TypeScript Build Failure on WebSocket Final State

- **Severity**: High (P1)
- **Symptom**: `npm run build` failed during Next.js production compilation.
- **Root Cause**: `final_state` payload in WebSocket handler was typed as `WorkflowState`, which conflicted with `WorkflowUpdate` event structure in `workspace/[id]/page.tsx`.
- **Fix**: Properly unpacked `update.final_state` with type casting and safe fallback properties.
- **Files Modified**: `frontend/src/app/workspace/[id]/page.tsx`.
- **Verification**: `npm run build` succeeds with 0 errors and produces optimized production bundles.

---

### BUG-07: Dual-Stack IPv6 Port Collision on Port 8000 (Docker / WSL Conflict)

- **Severity**: Critical (P0)
- **Symptom**: Browser UI reported `"Backend not reachable. Start the OVIO backend on port 8000. Failed to fetch"`, despite FastAPI running.
- **Root Cause**: Docker Desktop (`com.docker.backend.exe`) and WSL (`wslrelay.exe`) had bound port 8000 on IPv6 (`[::1]:8000`). When the browser resolved `localhost:8000`, it sent requests to Docker instead of FastAPI (which was listening on IPv4 `127.0.0.1:8000`).
- **Fix**:
  1. Created `frontend/.env.local` setting `NEXT_PUBLIC_API_URL=http://127.0.0.1:8000/api` and `NEXT_PUBLIC_WS_URL=ws://127.0.0.1:8000/api`.
  2. Updated `frontend/src/lib/api.ts` fallback URLs to use explicit IPv4 `127.0.0.1:8000`.
- **Files Modified**: `frontend/.env.local`, `frontend/src/lib/api.ts`.
- **Verification**: Verified instant API response via headless Chrome CDP browser automation.

---

### BUG-08: Ambiguous DaVinci Resolve Status in UI

- **Severity**: Low (P3)
- **Symptom**: When DaVinci Resolve process was running, the UI displayed misleading `"Not Running"` badge because external scripting was blocked.
- **Root Cause**: Binary boolean `connected: bool` could not distinguish between Resolve not running vs. Resolve running with worker offline.
- **Fix**:
  1. Added `process_running: bool` and `worker_running: bool` to `ResolveCapabilities` schema in backend and frontend.
  2. Updated `TopBar.tsx`, `page.tsx`, `workspace/[id]/page.tsx`, and `ResolveStatus.tsx` to render amber pill `"Resolve Online (Worker Offline)"` with actionable instruction: `Workspace > Scripts > Utility > ovio_worker`.
- **Files Modified**: `backend/app/core/schemas.py`, `backend/app/integrations/davinci/capabilities.py`, `frontend/src/lib/types.ts`, `frontend/src/components/layout/TopBar.tsx`, `frontend/src/app/page.tsx`, `frontend/src/app/workspace/[id]/page.tsx`, `frontend/src/components/davinci/ResolveStatus.tsx`.
- **Verification**: Verified amber status chip renders accurately in browser test suite.
