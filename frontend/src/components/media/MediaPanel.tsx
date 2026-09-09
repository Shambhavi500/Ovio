"use client";

import { MediaFile } from "@/lib/types";
import { Film, Image as ImageIcon, Clock, Monitor, Zap, CheckSquare, Square, Upload } from "lucide-react";
import { motion } from "motion/react";
import { useState, useRef } from "react";

interface MediaPanelProps {
  media: MediaFile[];
  selectedPaths: string[];
  onSelectionChange: (paths: string[]) => void;
  onAddFiles?: (files: File[]) => void;
}


function formatDuration(seconds?: number): string {
  if (!seconds) return "--:--";
  const m = Math.floor(seconds / 60);
  const s = Math.floor(seconds % 60);
  return `${m}:${s.toString().padStart(2, "0")}`;
}

function formatSize(bytes?: number): string {
  if (!bytes) return "";
  if (bytes > 1024 * 1024 * 1024) return `${(bytes / (1024 ** 3)).toFixed(1)} GB`;
  if (bytes > 1024 * 1024) return `${(bytes / (1024 ** 2)).toFixed(0)} MB`;
  return `${(bytes / 1024).toFixed(0)} KB`;
}

function MediaCard({
  file,
  selected,
  onToggle,
  index,
}: {
  file: MediaFile;
  selected: boolean;
  onToggle: () => void;
  index: number;
}) {
  const isImage = Boolean(file.filename.match(/\.(jpg|jpeg|png|webp|bmp|tiff)$/i));

  return (
    <motion.div
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay: index * 0.04, duration: 0.2 }}
      className={`media-card ${selected ? "selected" : ""}`}
      onClick={onToggle}
      role="checkbox"
      aria-checked={selected}
      aria-label={`Select ${file.filename}`}
      tabIndex={0}
      onKeyDown={(e) => e.key === "Enter" || e.key === " " ? onToggle() : undefined}
      id={`media-card-${file.id}`}
    >
      {/* Thumbnail */}
      <div className="media-thumbnail" style={{ position: "relative", overflow: "hidden" }}>
        {isImage ? (
          <img
            src={`/api/media/file?path=${encodeURIComponent(file.path)}`}
            alt={file.filename}
            style={{ width: "100%", height: "100%", objectFit: "cover" }}
            onError={(e) => {
              (e.target as HTMLElement).style.display = "none";
            }}
          />
        ) : (
          <Film size={28} color="var(--color-muted)" strokeWidth={1.2} />
        )}
        {/* Selection overlay */}
        <div style={{
          position: "absolute", top: 8, right: 8,
          color: selected ? "var(--color-near-black)" : "var(--color-muted)",
          background: "rgba(255, 255, 255, 0.8)",
          borderRadius: 4,
          padding: 2,
        }}>
          {selected
            ? <CheckSquare size={16} strokeWidth={2} />
            : <Square size={16} strokeWidth={1.5} />
          }
        </div>
        {/* Media type badge */}
        <div style={{
          position: "absolute", bottom: 6, left: 6,
          background: isImage ? "rgba(37, 99, 235, 0.85)" : "rgba(30, 41, 59, 0.85)",
          color: "#fff",
          fontSize: 10,
          fontWeight: 600,
          padding: "2px 6px",
          borderRadius: 4,
          letterSpacing: "0.5px",
        }}>
          {isImage ? "PHOTO" : "VIDEO"}
        </div>
      </div>

      {/* Info */}
      <div className="media-info">
        <p className="text-card-heading truncate" title={file.filename}>
          {file.filename}
        </p>
        <div style={{ display: "flex", gap: 10, marginTop: 6, flexWrap: "wrap" }}>
          {file.duration != null && (
            <span className="text-mono" style={{ display: "flex", alignItems: "center", gap: 3 }}>
              <Clock size={11} /> {formatDuration(file.duration)}
            </span>
          )}
          {file.resolution && (
            <span className="text-mono" style={{ display: "flex", alignItems: "center", gap: 3 }}>
              <Monitor size={11} /> {file.resolution}
            </span>
          )}
          {file.fps && (
            <span className="text-mono" style={{ display: "flex", alignItems: "center", gap: 3 }}>
              <Zap size={11} /> {file.fps}fps
            </span>
          )}
        </div>
        {file.size_bytes && (
          <p className="text-caption" style={{ marginTop: 4 }}>{formatSize(file.size_bytes)}</p>
        )}
        {/* AI analysis notes */}
        {file.analysis && (file.analysis as { scene_type?: string }).scene_type && (
          <div style={{
            marginTop: 8, padding: "4px 8px",
            background: "var(--color-pale-blue)",
            borderRadius: "var(--r-xs)",
          }}>
            <span className="text-mono" style={{ color: "var(--color-action-blue)", fontSize: 10 }}>
              {(file.analysis as { scene_type?: string }).scene_type}
            </span>
          </div>
        )}
      </div>
    </motion.div>
  );
}

export function MediaPanel({ media, selectedPaths, onSelectionChange, onAddFiles }: MediaPanelProps) {
  const inputRef = useRef<HTMLInputElement>(null);

  const toggleFile = (path: string) => {
    if (selectedPaths.includes(path)) {
      onSelectionChange(selectedPaths.filter((p) => p !== path));
    } else {
      onSelectionChange([...selectedPaths, path]);
    }
  };

  const handleFileInput = (e: React.ChangeEvent<HTMLInputElement>) => {
    const files = Array.from(e.target.files || []);
    if (files.length > 0 && onAddFiles) {
      onAddFiles(files);
    }
    if (e.target) e.target.value = "";
  };

  const selectAll = () => {
    if (selectedPaths.length === media.length) {
      onSelectionChange([]);
    } else {
      onSelectionChange(media.map((m) => m.path));
    }
  };

  return (
    <div>
      {/* Header */}
      <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: 16 }}>
        <div>
          <h2 className="text-section">Media</h2>
          <p className="text-caption" style={{ marginTop: 2 }}>
            {media.length} file{media.length !== 1 ? "s" : ""}
            {selectedPaths.length > 0 && ` · ${selectedPaths.length} selected`}
          </p>
        </div>
        <div style={{ display: "flex", gap: 8 }}>
          {media.length > 0 && (
            <button className="btn btn-ghost" onClick={selectAll} style={{ fontSize: 13 }}>
              {selectedPaths.length === media.length ? "Deselect all" : "Select all"}
            </button>
          )}
          <button
            className="btn btn-secondary"
            onClick={() => inputRef.current?.click()}
            id="btn-add-media"
            style={{ display: "flex", alignItems: "center", gap: 6 }}
          >
            <Upload size={14} /> Add Media
          </button>
          <input
            ref={inputRef}
            type="file"
            multiple
            accept="image/*,video/*,.jpg,.jpeg,.png,.webp,.bmp,.tiff,.mp4,.mov,.avi,.mkv,.mxf"
            style={{ display: "none" }}
            onChange={handleFileInput}
            aria-hidden="true"
          />
        </div>
      </div>

      {/* Grid */}
      {media.length === 0 ? (
        <div className="empty-state">
          <div className="empty-state-icon"><Film size={40} strokeWidth={1} /></div>
          <p className="text-card-heading">No media files</p>
          <p className="text-caption">Add photos or video clips to analyze and edit with OVIO</p>
          <button className="btn btn-outline" onClick={() => inputRef.current?.click()} style={{ display: "flex", alignItems: "center", gap: 6 }}>
            <Upload size={14} /> Add Media Files
          </button>
        </div>
      ) : (
        <div style={{
          display: "grid",
          gridTemplateColumns: "repeat(auto-fill, minmax(180px, 1fr))",
          gap: 16,
        }}>
          {media.map((file, i) => (
            <MediaCard
              key={file.id}
              file={file}
              selected={selectedPaths.includes(file.path)}
              onToggle={() => toggleFile(file.path)}
              index={i}
            />
          ))}
        </div>
      )}
    </div>
  );
}

