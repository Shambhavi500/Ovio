"use client";

import { ResolveCapabilities } from "@/lib/types";
import { CheckCircle, XCircle, AlertCircle, RefreshCw, Loader2 } from "lucide-react";
import { motion } from "motion/react";
import { useState } from "react";
import { api } from "@/lib/api";

interface ResolveStatusProps {
  capabilities: ResolveCapabilities | null;
  loading?: boolean;
  onRefresh?: (caps: ResolveCapabilities) => void;
}

const CAPABILITY_LABELS: { key: keyof ResolveCapabilities; label: string }[] = [
  { key: "project_management", label: "Project Management" },
  { key: "media_import", label: "Media Import" },
  { key: "timeline_creation", label: "Timeline Creation" },
  { key: "clip_operations", label: "Clip Operations" },
  { key: "subtitle_operations", label: "Subtitle Operations" },
  { key: "audio_operations", label: "Audio Operations" },
  { key: "render", label: "Render Engine" },
];

export function ResolveStatus({ capabilities, loading, onRefresh }: ResolveStatusProps) {
  const [reconnecting, setReconnecting] = useState(false);

  const handleConnect = async () => {
    setReconnecting(true);
    try {
      const result = await api.davinci.connect();
      if (result.capabilities && onRefresh) {
        onRefresh(result.capabilities);
      }
    } catch (e) {
      // Silently handle; UI will show disconnected
    } finally {
      setReconnecting(false);
    }
  };

  if (loading) {
    return (
      <div className="card" style={{ display: "flex", alignItems: "center", gap: 12 }}>
        <Loader2 size={16} color="var(--color-muted)" />
        <span className="text-caption">Detecting DaVinci Resolve...</span>
      </div>
    );
  }

  if (!capabilities) {
    return (
      <div className="card" style={{ display: "flex", alignItems: "center", justifyContent: "space-between" }}>
        <div className="chip chip-neutral">
          <div className="chip-dot" />
          Unknown
        </div>
        <button className="btn btn-secondary" onClick={handleConnect} disabled={reconnecting}>
          {reconnecting ? <Loader2 size={13} /> : <RefreshCw size={13} />}
          Detect
        </button>
      </div>
    );
  }

  return (
    <motion.div
      initial={{ opacity: 0, y: 6 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.25 }}
      className="card"
    >
      {/* Header */}
      <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: 16 }}>
        <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
          {capabilities.connected ? (
            <div className="chip chip-connected">
              <div className="chip-dot" />
              Connected
            </div>
          ) : capabilities.process_running ? (
            <div className="chip chip-warning">
              <div className="chip-dot" />
              Resolve Online (Worker Offline)
            </div>
          ) : (
            <div className="chip chip-disconnected">
              <div className="chip-dot" />
              Resolve Offline
            </div>
          )}
          {capabilities.version && (
            <span className="text-caption">DaVinci Resolve {capabilities.version}</span>
          )}
        </div>
        <button
          className="btn btn-ghost"
          onClick={handleConnect}
          disabled={reconnecting}
          id="btn-resolve-reconnect"
          aria-label="Reconnect to DaVinci Resolve"
          style={{ display: "flex", alignItems: "center", gap: 6 }}
        >
          {reconnecting ? <Loader2 size={13} /> : <RefreshCw size={13} />}
          <span style={{ fontSize: 12 }}>Reconnect</span>
        </button>
      </div>

      {/* Error */}
      {capabilities.error && (
        <div style={{
          background: "#fef2f2", border: "1px solid #fecaca",
          borderRadius: "var(--r-sm)", padding: "10px 14px", marginBottom: 16
        }}>
          <p style={{ fontSize: 13, color: "var(--color-error)" }}>{capabilities.error}</p>
        </div>
      )}

      {/* Capabilities grid */}
      {capabilities.connected && (
        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 8 }}>
          {CAPABILITY_LABELS.map(({ key, label }) => {
            const value = capabilities[key] as boolean;
            return (
              <motion.div
                key={key}
                initial={{ opacity: 0, x: -4 }}
                animate={{ opacity: 1, x: 0 }}
                transition={{ duration: 0.2 }}
                style={{ display: "flex", alignItems: "center", gap: 8 }}
              >
                {value ? (
                  <CheckCircle size={13} color="var(--color-success)" strokeWidth={2} />
                ) : (
                  <XCircle size={13} color="var(--color-muted)" strokeWidth={2} />
                )}
                <span style={{ fontSize: 13, color: value ? "var(--color-ink)" : "var(--color-muted)" }}>
                  {label}
                </span>
              </motion.div>
            );
          })}
        </div>
      )}

      {/* Not connected instructions */}
      {!capabilities.connected && (
        <div style={{ padding: "8px 0" }}>
          <p className="text-body" style={{ color: "var(--color-muted)", fontSize: 13, marginBottom: 12 }}>
            DaVinci Resolve must be running for OVIO to execute editing operations.
          </p>
          <ol style={{ paddingLeft: 18, color: "var(--color-muted)", fontSize: 13, lineHeight: 1.8 }}>
            <li>Open DaVinci Resolve on this computer</li>
            <li>Ensure scripting is enabled (Preferences → System → General)</li>
            <li>Click Reconnect above</li>
          </ol>
        </div>
      )}
    </motion.div>
  );
}
