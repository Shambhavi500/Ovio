"use client";

import { useEffect, useState, useCallback, useRef } from "react";
import { useParams, useRouter } from "next/navigation";
import { motion, AnimatePresence } from "motion/react";
import { ArrowLeft, Monitor, Loader2 } from "lucide-react";
import { Sidebar } from "@/components/layout/Sidebar";
import { TopBar } from "@/components/layout/TopBar";
import { MediaPanel } from "@/components/media/MediaPanel";
import { ResolveStatus } from "@/components/davinci/ResolveStatus";
import {
  WorkflowProgress, EditPlanView, ExecutionLog,
  CommandInput, ResultPanel
} from "@/components/workflow/WorkflowComponents";
import { api, WorkflowStream, WSMessage } from "@/lib/api";
import type {
  Project, ResolveCapabilities, WorkflowStage,
  EditPlan, ExecutionLogEntry, QAResult
} from "@/lib/types";

type Section = "media" | "command" | "plan" | "execution" | "resolve";

interface WorkflowUIState {
  running: boolean;
  stage: WorkflowStage;
  message: string;
  progress: number;
  editPlan?: EditPlan;
  log: ExecutionLogEntry[];
  qaResult?: QAResult;
  renderPath?: string;
  correctionCount: number;
  error?: string;
}

export default function WorkspacePage() {
  const params = useParams();
  const router = useRouter();
  const projectId = params.id as string;

  const [project, setProject] = useState<Project | null>(null);
  const [loading, setLoading] = useState(true);
  const [notFound, setNotFound] = useState(false);
  const [activeSection, setActiveSection] = useState<Section>("command");
  const [resolveCapabilities, setResolveCapabilities] = useState<ResolveCapabilities | null>(null);
  const [resolveLoading, setResolveLoading] = useState(true);
  const [selectedPaths, setSelectedPaths] = useState<string[]>([]);
  const [command, setCommand] = useState("");

  const [workflow, setWorkflow] = useState<WorkflowUIState>({
    running: false,
    stage: "idle",
    message: "",
    progress: 0,
    log: [],
    correctionCount: 0,
  });

  const streamRef = useRef<WorkflowStream | null>(null);

  // Load project
  useEffect(() => {
    setLoading(true);
    api.projects.get(projectId)
      .then((p) => {
        setProject(p);
        // Pre-select all media paths
        if (p.media_files.length > 0) {
          setSelectedPaths(p.media_files.map((m) => m.path));
        }
      })
      .catch(() => setNotFound(true))
      .finally(() => setLoading(false));

    // Check Resolve
    api.davinci.capabilities()
      .then(setResolveCapabilities)
      .catch(() => {})
      .finally(() => setResolveLoading(false));
  }, [projectId]);

  // Handle media file upload
  const handleAddFiles = useCallback(async (files: File[]) => {
    if (!project) return;
    try {
      const res = await api.media.upload(projectId, files);
      setProject((prev) => prev ? { ...prev, media_files: res.media } : prev);
      setSelectedPaths(res.media.map((m) => m.path));
    } catch (e: unknown) {
      console.error("Failed to upload media:", e);
    }
  }, [projectId, project]);


  // Run workflow via WebSocket
  const runWorkflow = useCallback(async () => {
    if (!command.trim() || workflow.running) return;

    setWorkflow({
      running: true,
      stage: "understanding",
      message: "Starting workflow...",
      progress: 5,
      log: [],
      correctionCount: 0,
    });
    setActiveSection("execution");

    // Disconnect any existing stream
    streamRef.current?.disconnect();
    streamRef.current = new WorkflowStream();

    streamRef.current.connect(
      projectId,
      command.trim(),
      selectedPaths,
      (msg: WSMessage) => {
        if ("progress_pct" in msg) {
          const update = msg as import("@/lib/types").WorkflowUpdate;
          setWorkflow((prev) => ({
            ...prev,
            stage: update.stage as WorkflowStage,
            message: update.message,
            progress: update.progress_pct,
            editPlan: update.edit_plan || prev.editPlan,
            qaResult: update.qa_result || prev.qaResult,
            renderPath: update.render_output_path || prev.renderPath,
            correctionCount: 0,
            log: update.log_entry
              ? [...prev.log, update.log_entry as ExecutionLogEntry]
              : prev.log,
          }));
        }
        if ("type" in msg && msg.type === "final_state") {
          setWorkflow((prev) => ({
            ...prev,
            running: false,
            stage: (msg.stage as WorkflowStage) || prev.stage,
            error: msg.error as string | undefined,
          }));
        }
      },
      () => {
        // WebSocket closed
        setWorkflow((prev) => ({ ...prev, running: false }));
      },
      () => {
        // WebSocket error — fall back to REST
        setWorkflow((prev) => ({
          ...prev,
          running: false,
          stage: "failed",
          message: "Connection to backend lost. Ensure backend is running on port 8000.",
        }));
      }
    );
  }, [command, workflow.running, projectId, selectedPaths]);

  const resetWorkflow = () => {
    streamRef.current?.disconnect();
    setWorkflow({
      running: false,
      stage: "idle",
      message: "",
      progress: 0,
      log: [],
      correctionCount: 0,
    });
    setActiveSection("command");
  };

  if (loading) {
    return (
      <div className="app-shell">
        <Sidebar />
        <div className="app-main" style={{ display: "flex", alignItems: "center", justifyContent: "center" }}>
          <Loader2 size={20} color="var(--color-muted)" style={{ animation: "spin 1s linear infinite" }} />
          <style>{`@keyframes spin { from { transform: rotate(0deg); } to { transform: rotate(360deg); } }`}</style>
        </div>
      </div>
    );
  }

  if (notFound || !project) {
    return (
      <div className="app-shell">
        <Sidebar />
        <div className="app-main">
          <div className="app-content" style={{ display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", gap: 16 }}>
            <p className="text-heading">Project not found</p>
            <button className="btn btn-outline" onClick={() => router.push("/")}>
              <ArrowLeft size={14} /> Back to Dashboard
            </button>
          </div>
        </div>
      </div>
    );
  }

  const SECTION_LABELS: Record<Section, string> = {
    media: "Media",
    command: "AI Command",
    plan: "Edit Plan",
    execution: "Execution",
    resolve: "DaVinci Resolve",
  };

  return (
    <div className="app-shell">
      <Sidebar
        activeProjectId={projectId}
        activeSection={activeSection}
        onSectionChange={(s) => setActiveSection(s as Section)}
      />

      <div className="app-main">
        <TopBar
          title={project.name}
          subtitle={`${project.media_files.length} clips · ${project.workflow_history.length} runs`}
          resolveCapabilities={resolveCapabilities}
          resolveLoading={resolveLoading}
          actions={
            <button
              className="btn btn-ghost"
              onClick={() => router.push("/")}
              style={{ display: "flex", alignItems: "center", gap: 6, fontSize: 13 }}
            >
              <ArrowLeft size={13} />
              Dashboard
            </button>
          }
        />

        <div className="app-content">
          <div style={{ display: "grid", gridTemplateColumns: "1fr 380px", gap: 28, maxWidth: 1400 }}>
            {/* Main column */}
            <div style={{ minWidth: 0 }}>
              <AnimatePresence mode="wait">
                {/* Media */}
                {activeSection === "media" && (
                  <motion.div
                    key="media"
                    initial={{ opacity: 0, x: -8 }}
                    animate={{ opacity: 1, x: 0 }}
                    exit={{ opacity: 0, x: 8 }}
                    transition={{ duration: 0.2 }}
                  >
                    <MediaPanel
                      media={project.media_files}
                      selectedPaths={selectedPaths}
                      onSelectionChange={setSelectedPaths}
                      onAddFiles={handleAddFiles}
                    />
                  </motion.div>
                )}

                {/* Command */}
                {activeSection === "command" && (
                  <motion.div
                    key="command"
                    initial={{ opacity: 0, x: -8 }}
                    animate={{ opacity: 1, x: 0 }}
                    exit={{ opacity: 0, x: 8 }}
                    transition={{ duration: 0.2 }}
                    style={{ display: "flex", flexDirection: "column", gap: 28 }}
                  >
                    <CommandInput
                      value={command}
                      onChange={setCommand}
                      onSubmit={runWorkflow}
                      disabled={workflow.running}
                      selectedMediaCount={selectedPaths.length}
                    />

                    {/* Workflow progress (shown here when running from command view) */}
                    {workflow.stage !== "idle" && (
                      <motion.div
                        initial={{ opacity: 0, y: 8 }}
                        animate={{ opacity: 1, y: 0 }}
                        className="card"
                      >
                        <p className="text-label" style={{ marginBottom: 12 }}>Workflow Progress</p>
                        <WorkflowProgress
                          stage={workflow.stage}
                          message={workflow.message}
                          progress={workflow.progress}
                          editPlan={workflow.editPlan}
                          correctionCount={workflow.correctionCount}
                        />
                      </motion.div>
                    )}
                  </motion.div>
                )}

                {/* Edit Plan */}
                {activeSection === "plan" && (
                  <motion.div
                    key="plan"
                    initial={{ opacity: 0, x: -8 }}
                    animate={{ opacity: 1, x: 0 }}
                    exit={{ opacity: 0, x: 8 }}
                    transition={{ duration: 0.2 }}
                  >
                    <h2 className="text-section" style={{ marginBottom: 20 }}>Edit Plan</h2>
                    {workflow.editPlan ? (
                      <div className="card">
                        <EditPlanView plan={workflow.editPlan} />
                      </div>
                    ) : (
                      <div className="empty-state" style={{ border: "1px dashed var(--color-hairline)", borderRadius: "var(--r-lg)" }}>
                        <p className="text-card-heading">No edit plan yet</p>
                        <p className="text-caption">Run a workflow to generate an edit plan</p>
                      </div>
                    )}
                  </motion.div>
                )}

                {/* Execution */}
                {activeSection === "execution" && (
                  <motion.div
                    key="execution"
                    initial={{ opacity: 0, x: -8 }}
                    animate={{ opacity: 1, x: 0 }}
                    exit={{ opacity: 0, x: 8 }}
                    transition={{ duration: 0.2 }}
                    style={{ display: "flex", flexDirection: "column", gap: 20 }}
                  >
                    {/* Progress */}
                    {workflow.stage !== "idle" && (
                      <div className="card">
                        <p className="text-label" style={{ marginBottom: 12 }}>Status</p>
                        <WorkflowProgress
                          stage={workflow.stage}
                          message={workflow.message}
                          progress={workflow.progress}
                          correctionCount={workflow.correctionCount}
                        />
                        {(workflow.stage === "complete" || workflow.stage === "failed") && (
                          <div style={{ marginTop: 16 }}>
                            <button className="btn btn-outline" onClick={resetWorkflow}>
                              New Edit
                            </button>
                          </div>
                        )}
                      </div>
                    )}

                    {/* Result */}
                    {(workflow.qaResult || workflow.renderPath) && (
                      <div className="card">
                        <p className="text-label" style={{ marginBottom: 12 }}>Result</p>
                        <ResultPanel
                          renderPath={workflow.renderPath}
                          qaResult={workflow.qaResult}
                          onRunAgain={resetWorkflow}
                        />
                      </div>
                    )}

                    {/* Log */}
                    <ExecutionLog entries={workflow.log} />
                  </motion.div>
                )}

                {/* Resolve */}
                {activeSection === "resolve" && (
                  <motion.div
                    key="resolve"
                    initial={{ opacity: 0, x: -8 }}
                    animate={{ opacity: 1, x: 0 }}
                    exit={{ opacity: 0, x: 8 }}
                    transition={{ duration: 0.2 }}
                  >
                    <h2 className="text-section" style={{ marginBottom: 20 }}>
                      <Monitor size={22} strokeWidth={1.5} style={{ verticalAlign: "middle", marginRight: 8 }} />
                      DaVinci Resolve
                    </h2>
                    <ResolveStatus
                      capabilities={resolveCapabilities}
                      loading={resolveLoading}
                      onRefresh={setResolveCapabilities}
                    />
                  </motion.div>
                )}
              </AnimatePresence>
            </div>

            {/* Right sidebar */}
            <div style={{ display: "flex", flexDirection: "column", gap: 20 }}>
              {/* Section tabs */}
              <div style={{ display: "flex", flexDirection: "column", gap: 2 }}>
                <p className="text-label" style={{ marginBottom: 8 }}>Sections</p>
                {(["command", "media", "plan", "execution", "resolve"] as Section[]).map((s) => (
                  <button
                    key={s}
                    className={`sidebar-link ${activeSection === s ? "active" : ""}`}
                    onClick={() => setActiveSection(s)}
                    style={{
                      background: activeSection === s ? "var(--color-soft-stone)" : "transparent",
                      color: activeSection === s ? "var(--color-near-black)" : "var(--color-muted)",
                      borderRadius: "var(--r-sm)",
                      fontSize: 13,
                      padding: "8px 12px",
                    }}
                  >
                    {SECTION_LABELS[s]}
                    {s === "execution" && workflow.running && (
                      <Loader2 size={11} style={{ marginLeft: "auto", animation: "spin 1s linear infinite" }} />
                    )}
                  </button>
                ))}
              </div>

              {/* Quick media selection */}
              {project.media_files.length > 0 && (
                <div className="card-stone">
                  <p className="text-label" style={{ marginBottom: 10 }}>
                    Media · {selectedPaths.length}/{project.media_files.length} selected
                  </p>
                  {project.media_files.slice(0, 6).map((f) => (
                    <div
                      key={f.id}
                      style={{
                        display: "flex", alignItems: "center", gap: 8,
                        padding: "5px 0", cursor: "pointer",
                      }}
                      onClick={() => {
                        if (selectedPaths.includes(f.path)) {
                          setSelectedPaths(selectedPaths.filter((p) => p !== f.path));
                        } else {
                          setSelectedPaths([...selectedPaths, f.path]);
                        }
                      }}
                    >
                      <div style={{
                        width: 14, height: 14, borderRadius: 3, flexShrink: 0,
                        border: "1.5px solid",
                        borderColor: selectedPaths.includes(f.path) ? "var(--color-near-black)" : "var(--color-muted)",
                        background: selectedPaths.includes(f.path) ? "var(--color-near-black)" : "transparent",
                      }} />
                      <span className="text-caption truncate" title={f.filename} style={{ color: "var(--color-ink)" }}>
                        {f.filename}
                      </span>
                    </div>
                  ))}
                  {project.media_files.length > 6 && (
                    <p className="text-caption" style={{ marginTop: 6 }}>
                      +{project.media_files.length - 6} more in Media tab
                    </p>
                  )}
                </div>
              )}

              {/* Resolve quick status */}
              <div className="card-stone">
                <p className="text-label" style={{ marginBottom: 10 }}>DaVinci Resolve</p>
                {resolveCapabilities?.connected ? (
                  <div className="chip chip-connected">
                    <div className="chip-dot" />
                    {resolveCapabilities.version || "Connected"}
                  </div>
                ) : resolveCapabilities?.process_running ? (
                  <div>
                    <div className="chip chip-warning">
                      <div className="chip-dot" />
                      Worker Offline
                    </div>
                    <p className="text-caption" style={{ marginTop: 8, fontSize: 11, color: "var(--color-muted)", lineHeight: 1.4 }}>
                      Resolve is running. In Resolve, run: <br />
                      <code style={{ fontSize: 10, background: "rgba(0,0,0,0.05)", padding: "1px 4px", borderRadius: 3 }}>Workspace &gt; Scripts &gt; Utility &gt; ovio_worker</code>
                    </p>
                  </div>
                ) : (
                  <div className="chip chip-disconnected">
                    <div className="chip-dot" />
                    Resolve Offline
                  </div>
                )}
              </div>
            </div>
          </div>
        </div>
      </div>

      <style>{`@keyframes spin { from { transform: rotate(0deg); } to { transform: rotate(360deg); } }`}</style>
    </div>
  );
}
