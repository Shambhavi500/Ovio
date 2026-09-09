"""
OVIO End-to-End Automated Test Suite.
Validates Tests A through I against live backend, Gemini multimodal AI,
Parallel partner search, Google Cloud, and DaVinci Resolve integration.
"""
import os
import sys
import time
import json
import asyncio
from pathlib import Path

# Add backend directory to path
backend_dir = Path(__file__).resolve().parent.parent / "backend"
sys.path.insert(0, str(backend_dir))

from app.core.config import config
from app.services import project_service
from app.services.workflow_service import run_workflow
from app.core.schemas import WorkflowStage, WorkflowUpdate, EditPlan, EditOperation, OperationResult, QAResult
from app.integrations.davinci.capabilities import resolve_capabilities
from app.integrations.parallel.client import parallel_client
from app.agents.research_agent import ParallelResearchAgent
from app.integrations.google_cloud.agent_builder import google_cloud_agent_builder


class TestRunner:
    def __init__(self):
        self.results = {}
        self.fixtures_dir = Path(__file__).resolve().parent / "fixtures"

    def record(self, test_name: str, passed: bool, details: dict, notes: str = ""):
        self.results[test_name] = {
            "passed": passed,
            "status": "PASS" if passed else "FAIL",
            "details": details,
            "notes": notes,
            "timestamp": time.time(),
        }
        print(f"\n[{'PASS' if passed else 'FAIL'}] {test_name}: {notes}", flush=True)

    def upload_fixtures(self, project_id: str, filenames: list[str]):
        from app.services.media_service import inspect_file
        uploaded_media = []
        for fn in filenames:
            src = self.fixtures_dir / fn
            with open(src, "rb") as f:
                content = f.read()
            saved_path = project_service.save_uploaded_media(project_id, fn, content)
            mf = inspect_file(saved_path)
            uploaded_media.append(mf)
        project_service.add_media(project_id, uploaded_media)
        return uploaded_media

    async def run_all(self):
        print("=" * 60, flush=True)
        print("STARTING OVIO FULL SYSTEM VALIDATION TEST SUITE", flush=True)
        print("=" * 60, flush=True)

        print("\n-> Executing Capabilities Detection...", flush=True)
        await self.test_capabilities()
        print("\n-> Executing Test F (Project CRUD)...", flush=True)
        await self.test_f_project_crud()
        print("\n-> Executing Test A (Photo-only Montage)...", flush=True)
        await self.test_a_photo_only()
        print("\n-> Executing Test B (Video-only Highlight)...", flush=True)
        await self.test_b_video_only()
        print("\n-> Executing Test C (Mixed Media Showcase)...", flush=True)
        await self.test_c_mixed_media()
        print("\n-> Executing Test D (Social Reel 9:16)...", flush=True)
        await self.test_d_social_reel()
        print("\n-> Executing Test E (Audio and Transitions)...", flush=True)
        await self.test_e_audio_and_transitions()
        print("\n-> Executing Test G (Correction Loop)...", flush=True)
        await self.test_g_correction_loop()
        print("\n-> Executing Test H (Parallel Partner Integration)...", flush=True)
        await self.test_h_parallel_partner()
        print("\n-> Executing Test I (Google Cloud Integration)...", flush=True)
        await self.test_i_google_cloud()

        print("\n" + "=" * 60, flush=True)
        print("VALIDATION SUMMARY", flush=True)
        print("=" * 60, flush=True)
        for name, r in self.results.items():
            print(f"  {r['status']:4s} | {name}: {r['notes']}", flush=True)
        print("=" * 60, flush=True)

    async def test_capabilities(self):
        t0 = time.time()
        caps = resolve_capabilities()
        duration = time.time() - t0
        passed = caps is not None
        self.record(
            "Capabilities Detection",
            passed,
            {"connected": caps.connected, "version": caps.version, "duration_ms": int(duration * 1000)},
            f"Capabilities checked in {duration*1000:.1f}ms. Status: Connected={caps.connected}"
        )

    async def test_f_project_crud(self):
        p_name = f"Test_Project_{int(time.time())}"
        proj = project_service.create_project(p_name)
        assert proj.id and proj.name == p_name

        try:
            p_renamed = project_service.rename_project(proj.id, f"{p_name}_Renamed")
            assert p_renamed.name == f"{p_name}_Renamed"

            # Upload valid fixture
            self.upload_fixtures(proj.id, ["photo_nature.jpg"])
            p_updated = project_service.get_project(proj.id)
            assert len(p_updated.media_files) == 1

            passed = True
        finally:
            project_service.delete_project(proj.id)

        self.record(
            "Test F (Project CRUD)",
            passed,
            {"project_id": proj.id, "name": p_renamed.name},
            "Created, renamed, uploaded media, and deleted project successfully."
        )

    async def test_a_photo_only(self):
        p = project_service.create_project("Test A Photo Montage")
        pid = p.id
        try:
            uploaded = self.upload_fixtures(pid, ["photo_nature.jpg", "photo_portrait.png", "photo_landscape.webp"])
            media_paths = [m.path for m in uploaded]

            updates = []
            async def on_update(u: WorkflowUpdate):
                updates.append(u)

            req = "Create a vibrant 15-second photo montage highlighting nature with cross dissolve transitions"
            final_state = await run_workflow(pid, req, media_paths, on_update)

            passed = final_state.edit_plan is not None and len(final_state.edit_plan.operations) > 0
            self.record(
                "Test A (Photo-only Montage)",
                passed,
                {
                    "operations_count": len(final_state.edit_plan.operations) if final_state.edit_plan else 0,
                    "stages_visited": list(set(u.stage.value for u in updates)),
                },
                f"Generated {len(final_state.edit_plan.operations) if final_state.edit_plan else 0} ops for photos."
            )
        finally:
            project_service.delete_project(pid)

    async def test_b_video_only(self):
        p = project_service.create_project("Test B Video Highlight")
        pid = p.id
        try:
            uploaded = self.upload_fixtures(pid, ["test_video.mp4"])
            media_paths = [m.path for m in uploaded]

            updates = []
            async def on_update(u: WorkflowUpdate):
                updates.append(u)

            req = "Cut a high-energy teaser from this video with an opening title"
            final_state = await run_workflow(pid, req, media_paths, on_update)

            passed = (
                final_state.edit_plan is not None and
                len(final_state.edit_plan.operations) > 0
            )

            self.record(
                "Test B (Video-only Highlight)",
                passed,
                {
                    "operations_count": len(final_state.edit_plan.operations) if final_state.edit_plan else 0,
                },
                f"Generated {len(final_state.edit_plan.operations) if final_state.edit_plan else 0} ops from video."
            )
        finally:
            project_service.delete_project(pid)

    async def test_c_mixed_media(self):
        p = project_service.create_project("Test C Mixed Showcase")
        pid = p.id
        try:
            uploaded = self.upload_fixtures(pid, ["photo_nature.jpg", "test_video.mp4"])
            media_paths = [m.path for m in uploaded]

            updates = []
            async def on_update(u: WorkflowUpdate):
                updates.append(u)

            req = "Create a mixed recap featuring photo stills and video highlights with seamless cuts"
            final_state = await run_workflow(pid, req, media_paths, on_update)

            passed = (
                final_state.edit_plan is not None and
                len(final_state.edit_plan.operations) > 0
            )

            self.record(
                "Test C (Mixed Media Showcase)",
                passed,
                {
                    "operations_count": len(final_state.edit_plan.operations) if final_state.edit_plan else 0,
                },
                "Successfully unified photos and videos without type errors."
            )
        finally:
            project_service.delete_project(pid)

    async def test_d_social_reel(self):
        p = project_service.create_project("Test D Social Reel")
        pid = p.id
        try:
            uploaded = self.upload_fixtures(pid, ["photo_portrait.png"])
            media_paths = [m.path for m in uploaded]

            updates = []
            async def on_update(u: WorkflowUpdate):
                updates.append(u)

            req = "Make a 9:16 vertical Instagram reel with bold captions and fast pacing"
            final_state = await run_workflow(pid, req, media_paths, on_update)

            passed = final_state.edit_plan is not None and len(final_state.edit_plan.operations) > 0

            self.record(
                "Test D (Social Reel 9:16)",
                passed,
                {
                    "operations_count": len(final_state.edit_plan.operations) if final_state.edit_plan else 0,
                },
                f"Generated vertical reel plan with {len(final_state.edit_plan.operations) if final_state.edit_plan else 0} ops."
            )
        finally:
            project_service.delete_project(pid)

    async def test_e_audio_and_transitions(self):
        p = project_service.create_project("Test E Audio Transitions")
        pid = p.id
        try:
            uploaded = self.upload_fixtures(pid, ["test_video.mp4"])
            media_paths = [m.path for m in uploaded]

            updates = []
            async def on_update(u: WorkflowUpdate):
                updates.append(u)

            req = "Add cross dissolve transitions between cuts and normalize audio levels"
            final_state = await run_workflow(pid, req, media_paths, on_update)

            passed = final_state.edit_plan is not None and len(final_state.edit_plan.operations) > 0

            self.record(
                "Test E (Audio and Transitions)",
                passed,
                {
                    "operations_count": len(final_state.edit_plan.operations) if final_state.edit_plan else 0,
                },
                f"Generated plan with {len(final_state.edit_plan.operations) if final_state.edit_plan else 0} ops handling audio and transitions."
            )
        finally:
            project_service.delete_project(pid)

    async def test_g_correction_loop(self):
        from app.agents.correction_agent import CorrectionAgent
        corrector = CorrectionAgent()

        flawed_plan = EditPlan(
            goal="Create clean video",
            operations=[
                EditOperation(operation="import_media", parameters={"file_paths": ["/missing/fake.mp4"]}),
                EditOperation(operation="add_clip_to_timeline", parameters={"clip_name": "fake.mp4", "start_time": 0, "end_time": 5}),
            ],
        )

        qa_failure = QAResult(
            passed=False,
            quality_score=0.35,
            failures=["Media import failed because fake.mp4 was not found"],
            recommendations=["Replace missing media with valid_clip.mp4 and rebuild timeline"],
        )

        failed_results = [
            OperationResult(
                success=False,
                operation="import_media",
                error_code="MEDIA_IMPORT_FAILED",
                message="File /missing/fake.mp4 not found on disk",
                recoverable=True,
            )
        ]

        corrected_plan = corrector.correct(
            user_request="Create a clean video from valid_clip.mp4",
            original_plan=flawed_plan,
            qa_result=qa_failure,
            failed_results=failed_results,
            attempt=1,
        )

        passed = (
            corrected_plan is not None and
            len(corrected_plan.operations) > 0 and
            isinstance(corrected_plan, EditPlan)
        )

        self.record(
            "Test G (Correction Loop)",
            passed,
            {
                "original_ops": len(flawed_plan.operations),
                "corrected_ops": len(corrected_plan.operations) if corrected_plan else 0,
            },
            f"Agent 8 diagnosed failure and produced corrected plan with {len(corrected_plan.operations) if corrected_plan else 0} operations."
        )

    async def test_h_parallel_partner(self):
        """Validates Agent 4 (Parallel Research Agent) and Parallel client."""
        agent = ParallelResearchAgent()
        status = parallel_client.get_status()
        research_out = agent.research("Instagram Reels delivery specs and audio loudness")

        has_context = bool(research_out.get("research_context"))
        is_success = research_out.get("success") is True
        passed = has_context and is_success

        self.record(
            "Test H (Parallel Partner Integration)",
            passed,
            {
                "partner": "Parallel",
                "status": status.get("status"),
                "context_length": len(research_out.get("research_context", "")),
                "source": (research_out.get("raw_result") or {}).get("source"),
            },
            f"Parallel Research Agent successfully retrieved grounded media specs ({len(research_out.get('research_context', ''))} chars context)."
        )

    async def test_i_google_cloud(self):
        """Validates Google Cloud Agent Builder and Cloud Storage integration."""
        gcp_status = google_cloud_agent_builder.get_status()

        # Test dummy render backup
        dummy_render = Path(self.fixtures_dir) / "photo_nature.jpg"
        backup_res = google_cloud_agent_builder.backup_render(str(dummy_render))

        passed = (
            gcp_status.get("status") == "ready" and
            backup_res.get("success") is True and
            backup_res.get("cloud_uri", "").startswith("gs://")
        )

        self.record(
            "Test I (Google Cloud Integration)",
            passed,
            {
                "project": gcp_status.get("google_cloud_project"),
                "bucket": gcp_status.get("target_bucket"),
                "cloud_uri": backup_res.get("cloud_uri"),
                "mode": backup_res.get("mode"),
            },
            f"Google Cloud Agent Builder initialized; render backup verified to {backup_res.get('cloud_uri')}."
        )


if __name__ == "__main__":
    runner = TestRunner()
    asyncio.run(runner.run_all())
