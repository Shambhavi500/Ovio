"use client";

import { ResolveCapabilities } from "@/lib/types";
import { Circle, AlertCircle, CheckCircle, Loader2 } from "lucide-react";

interface TopBarProps {
  title?: string;
  subtitle?: string;
  resolveCapabilities?: ResolveCapabilities | null;
  resolveLoading?: boolean;
  actions?: React.ReactNode;
}

export function TopBar({ title, subtitle, resolveCapabilities, resolveLoading, actions }: TopBarProps) {
  return (
    <header className="app-topbar">
      {/* Title */}
      <div style={{ flex: 1, minWidth: 0 }}>
        {title && (
          <h1
            style={{
              fontFamily: "var(--font-display)",
              fontSize: 15,
              fontWeight: 600,
              color: "var(--color-near-black)",
              letterSpacing: "-0.2px",
              lineHeight: 1,
            }}
          >
            {title}
          </h1>
        )}
        {subtitle && (
          <p className="text-caption" style={{ marginTop: 2 }}>
            {subtitle}
          </p>
        )}
      </div>

      {/* Actions */}
      {actions && <div style={{ display: "flex", alignItems: "center", gap: 8 }}>{actions}</div>}

      {/* DaVinci Status */}
      <div style={{ display: "flex", alignItems: "center", gap: 8, flexShrink: 0 }}>
        {resolveLoading ? (
          <div style={{ display: "flex", alignItems: "center", gap: 6, color: "var(--color-muted)" }}>
            <Loader2 size={13} className="spin" />
            <span className="text-caption">Checking Resolve...</span>
          </div>
        ) : resolveCapabilities ? (
          resolveCapabilities.connected ? (
            <div className="chip chip-connected">
              <div className="chip-dot" />
              DaVinci {resolveCapabilities.version || "Connected"}
            </div>
          ) : resolveCapabilities.process_running ? (
            <div className="chip chip-warning" title={resolveCapabilities.error || "Resolve running; start worker via Workspace > Scripts > Utility > ovio_worker"}>
              <div className="chip-dot" />
              Resolve Online (Worker Offline)
            </div>
          ) : (
            <div className="chip chip-disconnected" title={resolveCapabilities.error || "Resolve is offline"}>
              <div className="chip-dot" />
              Resolve Offline
            </div>
          )
        ) : (
          <div className="chip chip-neutral">
            <div className="chip-dot" />
            Resolve Unknown
          </div>
        )}
      </div>

      <style jsx>{`
        @keyframes spin { from { transform: rotate(0deg); } to { transform: rotate(360deg); } }
        .spin { animation: spin 1s linear infinite; }
      `}</style>
    </header>
  );
}
