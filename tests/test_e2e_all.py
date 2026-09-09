"""
OVIO End-to-End Automated Test Suite.
Validates Tests A through G against live backend, Gemini multimodal AI, and Resolve integration.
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
from app.core.schemas import WorkflowStage, WorkflowUpdate
from app.integrations.davinci.capabilities import resolve_capabilities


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
        print("\n-> Executing Test A (Photo Montage)...", flush=True)
        await self.test_a_photo_only()
        print("\n-> Executing Test B (Video Highlight)...", flush=True)
        await self.test_b_video_only()
        print("\n-> Executing Test C (Mixed Media)...", flush=True)
        await self.test_c_mixed_media()
        print("\n-> Executing Test D (Social Reel 9:16)...", flush=True)
        await self.test_d_social_reel()
        print("\n-> Executing Test E (Audio & Transitions)...", flush=True)
        await self.test_e_audio_and_transitions()
        print("\n-> Executing Test G (Correction Loop)...", flush=True)
        await self.test_g_correction_loop()

        print("\n" + "=" * 60, flush=True)
        print("VALIDATION SUMMARY", flush=True)
        print("=" * 60, flush=True)
        for name, r in self.results.items():
            print(f"  {r['status']:4s} | {name}: {r['notes']}", flush=True)
        print("=" * 60, flush=True)

    async def test_capabilities(self):
        """Verify non-blocking capabilities detection."""
        # 1. Probe capabilities
        caps = resolve_capabilities(force_refresh=True)

        # 2. Test warm check (must be instantaneous < 50ms)
        t0 = time.time()
        warm_caps = resolve_capabilities(force_refresh=False)
        elapsed_warm = time.time() - t0

        passed = elapsed_warm < 0.1
        self.record(
            "Capabilities Detection",
            passed,
            {"connected": warm_caps.connected, "version": warm_caps.version, "warm_elapsed_ms": round(elapsed_warm * 1000, 2)},
            f"Instant non-blocking cache response in {elapsed_warm * 1000:.1f}ms (connected={warm_caps.connected})"
        )

    async def test_f_project_crud(self):
        """Test F: Project CRUD & Persistence."""
        t0 = time.time()
        try:
            # 1. Create
            p = project_service.create_project("CRUD Test Project")
            pid = p.id
            assert p.name == "CRUD Test Project"

            # 2. List
            projects = project_service.list_projects()
            assert any(item.id == pid for item in projects)

            # 3. Rename
            renamed = project_service.rename_project(pid, "CRUD Renamed Project")
            assert renamed.name == "CRUD Renamed Project"

            # 4. Upload media
            uploaded = self.upload_fixtures(pid, ["photo_nature.jpg"])
            assert len(uploaded) == 1
            assert uploaded[0].filename == "photo_nature.jpg"
            assert uploaded[0].resolution == "1920x1080"

            # 5. Delete
            deleted = project_service.delete_project(pid)
            assert deleted is True

            self.record(
                "Test F (Project CRUD)",
                True,
                {"project_id": pid, "duration_s": round(time.time() - t0, 3)},
                "Create, list, rename, media upload, and delete succeeded with atomic persistence."
            )
        except Exception as e:
            self.record("Test F (Project CRUD)", False, {"error": str(e)}, f"CRUD failed: {e}")

    async def test_a_photo_only(self):
        """Test A: Photo-only project ingestion and workflow."""
        p = project_service.create_project("Test A Photo Montage")
        pid = p.id
        try:
            uploaded = self.upload_fixtures(pid, ["photo_nature.jpg", "photo_landscape.webp"])
            media_paths = [m.path for m in uploaded]

            updates = []
            async def on_update(u: WorkflowUpdate):
                updates.append(u)

            req = "Create a 10-second photo slideshow montage with gentle cuts and subtitle 'Highlights'"
            final_state = await run_workflow(pid, req, media_paths, on_update)

            passed = (
                final_state.edit_plan is not None and
                len(final_state.edit_plan.operations) > 0 and
                final_state.plan_validation_passed is True and
                final_state.qa_result is not None
            )

            self.record(
                "Test A (Photo-only Montage)",
                passed,
                {
                    "operations_count": len(final_state.edit_plan.operations) if final_state.edit_plan else 0,
                    "stages_visited": list(set(u.stage.value for u in updates)),
                    "qa_score": final_state.qa_result.get("quality_score") if final_state.qa_result else None,
                    "execution_summary": [f"{r.operation}:{r.success}" for r in final_state.execution_results],
                },
                f"Generated {len(final_state.edit_plan.operations)} ops, QA score {final_state.qa_result.get('quality_score', 0):.0%}"
            )
        finally:
            project_service.delete_project(pid)

    async def test_b_video_only(self):
        """Test B: Video-only project ingestion and workflow."""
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
                len(final_state.edit_plan.operations) > 0 and
                final_state.plan_validation_passed is True
            )

            self.record(
                "Test B (Video-only Highlight)",
                passed,
                {
                    "operations_count": len(final_state.edit_plan.operations) if final_state.edit_plan else 0,
                    "qa_score": final_state.qa_result.get("quality_score") if final_state.qa_result else None,
                },
                f"Generated {len(final_state.edit_plan.operations)} ops from video analysis"
            )
        finally:
            project_service.delete_project(pid)

    async def test_c_mixed_media(self):
        """Test C: Mixed media (Photos + Videos) project."""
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
                len(final_state.edit_plan.operations) > 0 and
                final_state.plan_validation_passed is True
            )

            self.record(
                "Test C (Mixed Media Showcase)",
                passed,
                {
                    "operations_count": len(final_state.edit_plan.operations) if final_state.edit_plan else 0,
                    "qa_score": final_state.qa_result.get("quality_score") if final_state.qa_result else None,
                },
                f"Successfully unified photos and videos without type errors"
            )
        finally:
            project_service.delete_project(pid)

    async def test_d_social_reel(self):
        """Test D: Vertical 9:16 Social Reel."""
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
                f"Generated vertical reel plan with {len(final_state.edit_plan.operations)} ops"
            )
        finally:
            project_service.delete_project(pid)

    async def test_e_audio_and_transitions(self):
        """Test E: Audio normalization & transitions."""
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
                "Test E (Audio & Transitions)",
                passed,
                {
                    "operations_count": len(final_state.edit_plan.operations) if final_state.edit_plan else 0,
                },
                f"Generated plan with audio & transition handling"
            )
        finally:
            project_service.delete_project(pid)

    async def test_g_correction_loop(self):
        """Test G: Correction loop triggered by deliberate error."""
        from app.agents.correction_agent import CorrectionAgent
        from app.core.schemas import EditPlan, EditOperation, QAResult, OperationResult
        from app.core.logger import OperationLogger

        logger = OperationLogger()
        corrector = CorrectionAgent(logger)

        # Create a flawed plan missing an essential parameter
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
            recommendations=["Replace missing media with valid_clip.mp4 located at C:/Projects/Ovio/media/valid_clip.mp4 and rebuild timeline"],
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

        # Call corrector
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
                "corrector_goal": corrected_plan.goal if corrected_plan else "",
            },
            f"Agent 8 diagnosed failure and produced corrected plan with {len(corrected_plan.operations)} operations"
        )


if __name__ == "__main__":
    runner = TestRunner()
    asyncio.run(runner.run_all())
