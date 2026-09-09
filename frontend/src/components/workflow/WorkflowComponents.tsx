"use client";

import { WorkflowStage, WorkflowUpdate, EditPlan, ExecutionLogEntry } from "@/lib/types";
import { motion, AnimatePresence } from "motion/react";
import { CheckCircle, XCircle, Loader2, ChevronRight, AlertTriangle } from "lucide-react";
import { useEffect, useRef } from "react";

// ── Stage Progression Display ─────────────────────────────────────────────

const STAGE_ORDER: WorkflowStage[] = [
  "understanding", "analyzing", "planning", "validating_plan",
  "connecting", "executing", "validating_result",
  "diagnosing", "correcting", "retrying",
  "rendering", "complete",
];

const STAGE_LABELS: Partial<Record<WorkflowStage, string>> = {
  understanding: "Understanding",
  analyzing: "Analyzing",
  planning: "Planning",
  validating_plan: "Validating Plan",
  connecting: "Connecting",
  executing: "Executing",
  validating_result: "Validating Result",
  diagnosing: "Diagnosing",
  correcting: "Correcting",
  retrying: "Retrying",
  rendering: "Rendering",
  complete: "Complete",
  failed: "Failed",
};

interface WorkflowProgressProps {
  stage: WorkflowStage;
  message: string;
  progress: number;
  editPlan?: EditPlan;
  correctionCount?: number;
}

function StageIndicator({ stage, currentStage }: { stage: WorkflowStage; currentStage: WorkflowStage }) {
  const currentIdx = STAGE_ORDER.indexOf(currentStage);
  const thisIdx = STAGE_ORDER.indexOf(stage);
  const isDone = thisIdx < currentIdx || currentStage === "complete";
  const isCurrent = thisIdx === currentIdx;
  const isFuture = thisIdx > currentIdx;

  return (
    <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
      <div style={{
        width: 6, height: 6, borderRadius: "50%", flexShrink: 0,
        background: isDone
          ? "var(--color-success)"
          : isCurrent
            ? "var(--color-near-black)"
            : "var(--color-hairline)",
        transition: "background 0.3s ease",
      }} />
      <span style={{
        fontSize: 12,
        fontFamily: "var(--font-mono)",
        letterSpacing: "0.04em",
        textTransform: "uppercase",
        color: isDone
          ? "var(--color-success)"
          : isCurrent
            ? "var(--color-near-black)"
            : "var(--color-muted)",
        fontWeight: isCurrent ? 500 : 400,
        transition: "color 0.3s ease",
      }}>
        {STAGE_LABELS[stage] || stage}
      </span>
      {isCurrent && currentStage !== "complete" && currentStage !== "failed" && (
        <Loader2 size={11} color="var(--color-near-black)" style={{ animation: "spin 1s linear infinite" }} />
      )}
    </div>
  );
}

export function WorkflowProgress({ stage, message, progress, editPlan, correctionCount = 0 }: WorkflowProgressProps) {
  const isFailed = stage === "failed";
  const isComplete = stage === "complete";

  return (
    <motion.div
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.3 }}
    >
      {/* Current stage pill */}
      <div style={{ display: "flex", alignItems: "center", gap: 12, marginBottom: 16 }}>
        <div className={`stage-pill stage-${stage}`}>
          {isFailed && <AlertTriangle size={11} />}
          {isComplete && <CheckCircle size={11} />}
          {STAGE_LABELS[stage] || stage}
        </div>
        {correctionCount > 0 && (
          <span className="chip chip-warning" style={{ fontSize: 10 }}>
            Correction {correctionCount}
          </span>
        )}
      </div>

      {/* Progress bar */}
      <div className="progress-track" style={{ marginBottom: 12 }}>
        <motion.div
          className="progress-fill"
          initial={{ width: 0 }}
          animate={{ width: `${progress}%` }}
          transition={{ duration: 0.4, ease: "easeOut" }}
          style={isComplete ? { background: "var(--color-success)" } :
                 isFailed ? { background: "var(--color-error)" } : {}}
        />
      </div>

      {/* Message */}
      <AnimatePresence mode="wait">
        <motion.p
          key={message}
          initial={{ opacity: 0, y: 4 }}
          animate={{ opacity: 1, y: 0 }}
          exit={{ opacity: 0, y: -4 }}
          transition={{ duration: 0.2 }}
          className="text-body"
          style={{ color: "var(--color-muted)", fontSize: 13 }}
        >
          {message}
        </motion.p>
      </AnimatePresence>

      {/* Stage dots */}
      {stage !== "idle" && (
        <div style={{ display: "flex", flexWrap: "wrap", gap: "8px 20px", marginTop: 16 }}>
          {STAGE_ORDER.slice(0, 8).map((s) => (
            <StageIndicator key={s} stage={s} currentStage={stage} />
          ))}
        </div>
      )}

      <style>{`@keyframes spin { from { transform: rotate(0deg); } to { transform: rotate(360deg); } }`}</style>
    </motion.div>
  );
}

// ── Edit Plan View ────────────────────────────────────────────────────────

interface EditPlanViewProps {
  plan: EditPlan;
}

export function EditPlanView({ plan }: EditPlanViewProps) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.3 }}
    >
      {/* Goal */}
      <div style={{ marginBottom: 16 }}>
        <p className="text-label" style={{ marginBottom: 6 }}>Goal</p>
        <p className="text-body">{plan.goal}</p>
      </div>

      {/* Metadata */}
      <div style={{ display: "flex", gap: 16, marginBottom: 16, flexWrap: "wrap" }}>
        {plan.target_duration && (
          <div>
            <p className="text-label">Duration</p>
            <p className="text-caption" style={{ marginTop: 2, color: "var(--color-ink)" }}>
              {plan.target_duration}s
            </p>
          </div>
        )}
        {plan.aspect_ratio && (
          <div>
            <p className="text-label">Aspect Ratio</p>
            <p className="text-caption" style={{ marginTop: 2, color: "var(--color-ink)" }}>
              {plan.aspect_ratio}
            </p>
          </div>
        )}
        {plan.platform && (
          <div>
            <p className="text-label">Platform</p>
            <p className="text-caption" style={{ marginTop: 2, color: "var(--color-ink)" }}>
              {plan.platform}
            </p>
          </div>
        )}
      </div>

      {/* Operations */}
      <div>
        <p className="text-label" style={{ marginBottom: 10 }}>
          {plan.operations.length} Operations
        </p>
        <div style={{ border: "1px solid var(--color-hairline)", borderRadius: "var(--r-md)", overflow: "hidden" }}>
          {plan.operations.map((op, i) => (
            <motion.div
              key={i}
              initial={{ opacity: 0, x: -4 }}
              animate={{ opacity: 1, x: 0 }}
              transition={{ delay: i * 0.03, duration: 0.2 }}
              className="plan-operation"
            >
              <span className="plan-op-number">{String(i + 1).padStart(2, "0")}</span>
              <div style={{ flex: 1, minWidth: 0 }}>
                <p className="plan-op-name">{op.operation}</p>
                {Object.keys(op.parameters).length > 0 && (
                  <p className="plan-op-params truncate" title={JSON.stringify(op.parameters)}>
                    {Object.entries(op.parameters)
                      .map(([k, v]) => `${k}: ${JSON.stringify(v)}`)
                      .join(" · ")}
                  </p>
                )}
              </div>
            </motion.div>
          ))}
        </div>
      </div>

      {/* Validation requirements */}
      {plan.validation_requirements.length > 0 && (
        <div style={{ marginTop: 16 }}>
          <p className="text-label" style={{ marginBottom: 6 }}>Requirements</p>
          <ul style={{ paddingLeft: 16, color: "var(--color-muted)", fontSize: 13, lineHeight: 1.8 }}>
            {plan.validation_requirements.map((req, i) => (
              <li key={i}>{req}</li>
            ))}
          </ul>
        </div>
      )}
    </motion.div>
  );
}

// ── Execution Log ─────────────────────────────────────────────────────────

interface ExecutionLogProps {
  entries: ExecutionLogEntry[];
}

function formatTime(iso: string): string {
  const d = new Date(iso);
  return d.toLocaleTimeString("en", { hour12: false, hour: "2-digit", minute: "2-digit", second: "2-digit" });
}

const STATUS_ICONS = {
  success: <CheckCircle size={13} color="#16a34a" strokeWidth={2} />,
  failure: <XCircle size={13} color="var(--color-error)" strokeWidth={2} />,
  started: <Loader2 size={13} color="var(--color-muted)" style={{ animation: "spin 1s linear infinite" }} />,
  skipped: <ChevronRight size={13} color="var(--color-muted)" strokeWidth={2} />,
};

export function ExecutionLog({ entries }: ExecutionLogProps) {
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [entries.length]);

  return (
    <div className="exec-log">
      <div className="exec-log-header">
        <span className="text-label" style={{ color: "rgba(255,255,255,0.5)" }}>
          Execution Log
        </span>
        <span className="text-mono" style={{ color: "rgba(255,255,255,0.3)" }}>
          {entries.length} entries
        </span>
      </div>

      <div className="exec-log-body" id="exec-log-body">
        {entries.length === 0 ? (
          <div style={{ padding: "24px", textAlign: "center" }}>
            <p className="text-mono" style={{ color: "rgba(255,255,255,0.2)" }}>
              Waiting for execution...
            </p>
          </div>
        ) : (
          <AnimatePresence initial={false}>
            {entries.map((entry) => (
              <motion.div
                key={entry.id}
                initial={{ opacity: 0, y: 6 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.2 }}
                className="exec-log-entry"
              >
                <span className="exec-log-time">{formatTime(entry.timestamp)}</span>
                <div className="exec-log-status-icon">
                  {STATUS_ICONS[entry.status as keyof typeof STATUS_ICONS] || STATUS_ICONS.skipped}
                </div>
                <div style={{ flex: 1, minWidth: 0 }}>
                  <p className="exec-log-op">{entry.operation}</p>
                  <p className="exec-log-agent">
                    {entry.agent}
                    {entry.error_code && ` · ${entry.error_code}`}
                  </p>
                </div>
              </motion.div>
            ))}
          </AnimatePresence>
        )}
        <div ref={bottomRef} />
      </div>

      <style>{`@keyframes spin { from { transform: rotate(0deg); } to { transform: rotate(360deg); } }`}</style>
    </div>
  );
}

// ── Command Input ─────────────────────────────────────────────────────────

interface CommandInputProps {
  value: string;
  onChange: (val: string) => void;
  onSubmit: () => void;
  disabled?: boolean;
  selectedMediaCount?: number;
}

export function CommandInput({ value, onChange, onSubmit, disabled, selectedMediaCount }: CommandInputProps) {
  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === "Enter" && (e.metaKey || e.ctrlKey)) {
      onSubmit();
    }
  };

  return (
    <div>
      <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: 12 }}>
        <h2 className="text-section">AI Command</h2>
        {selectedMediaCount != null && selectedMediaCount > 0 && (
          <span className="chip chip-info">
            {selectedMediaCount} clip{selectedMediaCount !== 1 ? "s" : ""} selected
          </span>
        )}
      </div>

      <textarea
        id="command-input"
        className="textarea command-input"
        placeholder={`Describe what you want to create...

Example: "Create a 30-second cinematic 9:16 reel. Keep the strongest moments. Add subtitles. Normalize dialogue audio. Use appropriate transitions. Render the final video."`}
        value={value}
        onChange={(e) => onChange(e.target.value)}
        onKeyDown={handleKeyDown}
        disabled={disabled}
        aria-label="AI editing instruction"
        rows={6}
      />

      <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginTop: 12 }}>
        <p className="text-caption">
          {value.length > 0 ? `${value.length} characters · ` : ""}
          Press Ctrl+Enter to run
        </p>
        <button
          className="btn btn-primary-lg"
          onClick={onSubmit}
          disabled={disabled || !value.trim()}
          id="btn-create-edit"
          aria-label="Create edit with OVIO"
        >
          {disabled ? (
            <>
              <Loader2 size={15} style={{ animation: "spin 1s linear infinite" }} />
              Processing...
            </>
          ) : (
            "Create Edit"
          )}
        </button>
      </div>

      <style>{`@keyframes spin { from { transform: rotate(0deg); } to { transform: rotate(360deg); } }`}</style>
    </div>
  );
}

// ── Result Panel ──────────────────────────────────────────────────────────

interface ResultPanelProps {
  renderPath?: string;
  qaResult?: { passed: boolean; quality_score: number; failures: string[]; recommendations: string[] };
  onRunAgain?: () => void;
}

export function ResultPanel({ renderPath, qaResult, onRunAgain }: ResultPanelProps) {
  if (!qaResult && !renderPath) return null;

  return (
    <motion.div
      initial={{ opacity: 0, scale: 0.98 }}
      animate={{ opacity: 1, scale: 1 }}
      transition={{ duration: 0.35 }}
    >
      {/* Score */}
      {qaResult && (
        <div style={{ display: "flex", alignItems: "center", gap: 16, marginBottom: 16 }}>
          <div style={{
            width: 64, height: 64, borderRadius: "50%",
            background: qaResult.passed ? "#f0fdf4" : "#fef2f2",
            display: "flex", alignItems: "center", justifyContent: "center",
            flexShrink: 0,
          }}>
            <span style={{
              fontFamily: "var(--font-display)",
              fontSize: 20, fontWeight: 600,
              color: qaResult.passed ? "var(--color-success)" : "var(--color-error)",
            }}>
              {Math.round(qaResult.quality_score * 100)}
            </span>
          </div>
          <div>
            <p className="text-card-heading">
              {qaResult.passed ? "Edit Complete" : "Completed with Limitations"}
            </p>
            <p className="text-caption" style={{ marginTop: 2 }}>
              Quality score: {Math.round(qaResult.quality_score * 100)}%
            </p>
          </div>
        </div>
      )}

      {/* Render path */}
      {renderPath && (
        <div style={{
          background: "var(--color-soft-stone)",
          borderRadius: "var(--r-sm)",
          padding: "10px 14px",
          marginBottom: 12,
        }}>
          <p className="text-label" style={{ marginBottom: 4 }}>Output File</p>
          <p className="text-mono" style={{ wordBreak: "break-all" }}>{renderPath}</p>
        </div>
      )}

      {/* Failures */}
      {qaResult && qaResult.failures.length > 0 && (
        <div style={{ marginBottom: 12 }}>
          <p className="text-label" style={{ marginBottom: 6, color: "var(--color-error)" }}>Issues</p>
          <ul style={{ paddingLeft: 16, fontSize: 13, color: "var(--color-muted)", lineHeight: 1.8 }}>
            {qaResult.failures.map((f, i) => <li key={i}>{f}</li>)}
          </ul>
        </div>
      )}

      {/* Recommendations */}
      {qaResult && qaResult.recommendations.length > 0 && (
        <div style={{ marginBottom: 16 }}>
          <p className="text-label" style={{ marginBottom: 6 }}>Recommendations</p>
          <ul style={{ paddingLeft: 16, fontSize: 13, color: "var(--color-muted)", lineHeight: 1.8 }}>
            {qaResult.recommendations.map((r, i) => <li key={i}>{r}</li>)}
          </ul>
        </div>
      )}

      {onRunAgain && (
        <button className="btn btn-outline" onClick={onRunAgain} id="btn-run-again">
          Run Again
        </button>
      )}
    </motion.div>
  );
}
