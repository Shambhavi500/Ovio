"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { motion, AnimatePresence } from "motion/react";
import {
  Plus, FolderOpen, Film, Cpu, ArrowRight,

  Clock, Loader2, AlertCircle, Edit2, Trash2, Check, X
} from "lucide-react";
import { Sidebar } from "@/components/layout/Sidebar";
import { TopBar } from "@/components/layout/TopBar";
import { api } from "@/lib/api";
import type { Project, ResolveCapabilities } from "@/lib/types";
import Image from "next/image";

function formatDate(iso: string): string {
  return new Date(iso).toLocaleDateString("en", {
    month: "short", day: "numeric", year: "numeric"
  });
}

function ProjectCard({
  project,
  onOpen,
  onRename,
  onDelete,
}: {
  project: Project;
  onOpen: () => void;
  onRename: (id: string, newName: string) => void;
  onDelete: (id: string, name: string) => void;
}) {
  const [isEditing, setIsEditing] = useState(false);
  const [editName, setEditName] = useState(project.name);

  const saveRename = (e: React.MouseEvent) => {
    e.stopPropagation();
    if (editName.trim() && editName !== project.name) {
      onRename(project.id, editName.trim());
    }
    setIsEditing(false);
  };

  const firstImage = project.media_files?.find((m) =>
    m.filename.match(/\.(jpg|jpeg|png|webp|bmp|tiff)$/i)
  );

  return (
    <motion.div
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      whileHover={{ y: -2 }}
      transition={{ duration: 0.2 }}
      className="card"
      style={{ cursor: "pointer", transition: "box-shadow 0.2s ease", position: "relative" }}
      onClick={onOpen}
      role="button"
      tabIndex={0}
      onKeyDown={(e) => e.key === "Enter" && onOpen()}
      aria-label={`Open project ${project.name}`}
      id={`project-card-${project.id}`}
    >
      {/* Thumbnail */}
      <div style={{
        height: 120, background: "var(--color-soft-stone)",
        borderRadius: "var(--r-md)", marginBottom: 16,
        display: "flex", alignItems: "center", justifyContent: "center",
        overflow: "hidden", position: "relative",
      }}>
        {firstImage ? (
          <img
            src={`/api/media/file?path=${encodeURIComponent(firstImage.path)}`}
            alt={project.name}
            style={{ width: "100%", height: "100%", objectFit: "cover" }}
          />
        ) : (
          <Film size={32} color="var(--color-muted)" strokeWidth={1} />
        )}
      </div>

      {isEditing ? (
        <div style={{ display: "flex", gap: 6, marginBottom: 8 }} onClick={(e) => e.stopPropagation()}>
          <input
            className="input"
            value={editName}
            onChange={(e) => setEditName(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter") {
                if (editName.trim() && editName !== project.name) {
                  onRename(project.id, editName.trim());
                }
                setIsEditing(false);
              }
              if (e.key === "Escape") setIsEditing(false);
            }}
            autoFocus
            style={{ padding: "4px 8px", fontSize: 13 }}
          />
          <button className="btn btn-primary" onClick={saveRename} style={{ padding: "4px 8px" }}>
            <Check size={13} />
          </button>
          <button className="btn btn-ghost" onClick={(e) => { e.stopPropagation(); setIsEditing(false); }} style={{ padding: "4px 8px" }}>
            <X size={13} />
          </button>
        </div>
      ) : (
        <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: 6 }}>
          <h3 className="text-card-heading truncate" title={project.name}>{project.name}</h3>
          <div style={{ display: "flex", gap: 4 }} onClick={(e) => e.stopPropagation()}>
            <button
              className="btn btn-ghost"
              style={{ padding: 4, height: "auto" }}
              title="Rename project"
              onClick={() => { setEditName(project.name); setIsEditing(true); }}
            >
              <Edit2 size={13} color="var(--color-muted)" />
            </button>
            <button
              className="btn btn-ghost"
              style={{ padding: 4, height: "auto" }}
              title="Delete project"
              onClick={() => onDelete(project.id, project.name)}
            >
              <Trash2 size={13} color="var(--color-muted)" />
            </button>
          </div>
        </div>
      )}

      <div style={{ display: "flex", gap: 12, flexWrap: "wrap" }}>
        <span className="text-caption" style={{ display: "flex", alignItems: "center", gap: 4 }}>
          <Clock size={11} /> {formatDate(project.updated_at)}
        </span>
        <span className="text-caption">
          {project.media_files?.length || 0} clip{(project.media_files?.length || 0) !== 1 ? "s" : ""}
        </span>
        {(project.workflow_history?.length || 0) > 0 && (
          <span className="text-caption">
            {project.workflow_history.length} run{project.workflow_history.length !== 1 ? "s" : ""}
          </span>
        )}
      </div>

      <div style={{ display: "flex", justifyContent: "flex-end", marginTop: 16 }}>
        <button
          className="btn btn-ghost"
          style={{ display: "flex", alignItems: "center", gap: 4, fontSize: 13 }}
        >
          Open <ArrowRight size={13} />
        </button>
      </div>
    </motion.div>
  );
}

export default function Dashboard() {
  const router = useRouter();
  const [projects, setProjects] = useState<Project[]>([]);
  const [resolveCapabilities, setResolveCapabilities] = useState<ResolveCapabilities | null>(null);
  const [resolveLoading, setResolveLoading] = useState(true);
  const [loadingProjects, setLoadingProjects] = useState(true);
  const [creating, setCreating] = useState(false);
  const [newProjectName, setNewProjectName] = useState("");
  const [showCreateForm, setShowCreateForm] = useState(false);
  const [backendOnline, setBackendOnline] = useState<boolean | null>(null);
  const [error, setError] = useState<string | null>(null);

  const fetchProjects = () => {
    api.projects.list()
      .then((res) => setProjects(res.projects))
      .catch(() => {})
      .finally(() => setLoadingProjects(false));
  };

  useEffect(() => {
    // Check backend health
    api.health()
      .then(() => setBackendOnline(true))
      .catch(() => setBackendOnline(false));

    // Load projects
    fetchProjects();

    // Check Resolve
    api.davinci.capabilities()
      .then((caps) => setResolveCapabilities(caps))
      .catch(() => {})
      .finally(() => setResolveLoading(false));
  }, []);

  const handleCreateProject = async () => {
    if (!newProjectName.trim()) return;
    setCreating(true);
    setError(null);
    try {
      const res = await api.projects.create(newProjectName.trim());
      setProjects((prev) => [res.project, ...prev]);
      setNewProjectName("");
      setShowCreateForm(false);
      router.push(`/workspace/${res.project.id}`);
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : "Failed to create project.");
    } finally {
      setCreating(false);
    }
  };

  const handleRenameProject = async (id: string, newName: string) => {
    try {
      const res = await api.projects.rename(id, newName);
      setProjects((prev) => prev.map((p) => (p.id === id ? res.project : p)));
    } catch (e: unknown) {
      alert(e instanceof Error ? e.message : "Failed to rename project.");
    }
  };

  const handleDeleteProject = async (id: string, name: string) => {
    if (!confirm(`Delete project "${name}"? This cannot be undone.`)) return;
    try {
      await api.projects.delete(id);
      setProjects((prev) => prev.filter((p) => p.id !== id));
    } catch (e: unknown) {
      alert(e instanceof Error ? e.message : "Failed to delete project.");
    }
  };


  return (
    <div className="app-shell">
      <Sidebar />

      <div className="app-main">
        <TopBar
          resolveCapabilities={resolveCapabilities}
          resolveLoading={resolveLoading}
        />

        <div className="app-content">
          {/* Backend offline warning */}
          {backendOnline === false && (
            <motion.div
              initial={{ opacity: 0, y: -8 }}
              animate={{ opacity: 1, y: 0 }}
              style={{
                display: "flex", alignItems: "center", gap: 10,
                background: "#fef2f2", border: "1px solid #fecaca",
                borderRadius: "var(--r-sm)", padding: "12px 16px",
                marginBottom: 24,
              }}
            >
              <AlertCircle size={16} color="var(--color-error)" />
              <p style={{ fontSize: 14, color: "var(--color-error)" }}>
                Backend not reachable. Start the OVIO backend on port 8000.
              </p>
            </motion.div>
          )}

          {/* Hero */}
          <motion.div
            initial={{ opacity: 0, y: 16 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.4 }}
            style={{ marginBottom: 48 }}
          >
            <div style={{ display: "flex", alignItems: "flex-start", gap: 20, marginBottom: 20 }}>
              <div style={{ width: 48, height: 48, position: "relative", flexShrink: 0 }}>
                <Image src="/logo.png" alt="OVIO" fill sizes="48px" style={{ objectFit: "contain" }} />
              </div>
              <div>
                <h1 className="text-display">OVIO</h1>
                <p className="text-body" style={{ color: "var(--color-muted)", marginTop: 6, maxWidth: 480 }}>
                  Describe what you want to create. OVIO understands your intent, analyzes your footage,
                  and orchestrates DaVinci Resolve to produce the result.
                </p>
              </div>
            </div>

            {/* Stats row */}
            <div style={{ display: "flex", gap: 24, marginTop: 24 }}>
              {[

                { label: "Projects", value: projects.length, icon: FolderOpen },
                {
                  label: "Total Runs",
                  value: projects.reduce((a, p) => a + (p.workflow_history?.length || 0), 0),
                  icon: Cpu,
                },
                {
                  label: "Resolve",
                  value: resolveLoading
                    ? "Checking..."
                    : resolveCapabilities?.connected
                    ? resolveCapabilities.version
                      ? `v${resolveCapabilities.version}`
                      : "Connected"
                    : resolveCapabilities?.process_running
                    ? "Online (Worker Off)"
                    : "Offline",
                  icon: Film,
                },
              ].map(({ label, value, icon: Icon }) => (

                <div key={label} style={{
                  display: "flex", alignItems: "center", gap: 12,
                  padding: "14px 20px", background: "var(--color-soft-stone)",
                  borderRadius: "var(--r-md)", minWidth: 140,
                }}>
                  <Icon size={18} color="var(--color-muted)" strokeWidth={1.5} />
                  <div>
                    <p className="text-label">{label}</p>
                    <p style={{ fontSize: 18, fontWeight: 600, color: "var(--color-near-black)", fontFamily: "var(--font-display)" }}>
                      {value}
                    </p>
                  </div>
                </div>
              ))}
            </div>
          </motion.div>

          {/* Projects section */}
          <div>
            <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: 20 }}>
              <h2 className="text-heading">Projects</h2>
              <button
                className="btn btn-primary"
                onClick={() => setShowCreateForm(true)}
                id="btn-new-project"
                style={{ display: "flex", alignItems: "center", gap: 8 }}
              >
                <Plus size={15} />
                New Project
              </button>
            </div>

            {/* Create form */}
            <AnimatePresence>
              {showCreateForm && (
                <motion.div
                  initial={{ opacity: 0, height: 0, marginBottom: 0 }}
                  animate={{ opacity: 1, height: "auto", marginBottom: 20 }}
                  exit={{ opacity: 0, height: 0, marginBottom: 0 }}
                  transition={{ duration: 0.25 }}
                  style={{ overflow: "hidden" }}
                >
                  <div className="card" style={{ display: "flex", gap: 12, alignItems: "flex-start" }}>
                    <div style={{ flex: 1 }}>
                      <input
                        className="input"
                        type="text"
                        placeholder="Project name"
                        value={newProjectName}
                        onChange={(e) => setNewProjectName(e.target.value)}
                        onKeyDown={(e) => e.key === "Enter" && handleCreateProject()}
                        autoFocus
                        id="input-project-name"
                        aria-label="New project name"
                      />
                      {error && (
                        <p style={{ fontSize: 13, color: "var(--color-error)", marginTop: 6 }}>{error}</p>
                      )}
                    </div>
                    <button
                      className="btn btn-primary"
                      onClick={handleCreateProject}
                      disabled={creating || !newProjectName.trim()}
                      id="btn-create-project"
                    >
                      {creating ? <Loader2 size={14} /> : "Create"}
                    </button>
                    <button
                      className="btn btn-ghost"
                      onClick={() => { setShowCreateForm(false); setError(null); }}
                    >
                      Cancel
                    </button>
                  </div>
                </motion.div>
              )}
            </AnimatePresence>

            {/* Project grid */}
            {loadingProjects ? (
              <div style={{ display: "flex", alignItems: "center", gap: 10, color: "var(--color-muted)", padding: "24px 0" }}>
                <Loader2 size={16} />
                <span className="text-body">Loading projects...</span>
              </div>
            ) : projects.length === 0 ? (
              <motion.div
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                className="empty-state"
                style={{ border: "1px dashed var(--color-hairline)", borderRadius: "var(--r-lg)" }}
              >
                <div className="empty-state-icon"><FolderOpen size={40} strokeWidth={1} /></div>
                <p className="text-card-heading">No projects yet</p>
                <p className="text-caption">Create your first project to get started</p>
                <button className="btn btn-primary" onClick={() => setShowCreateForm(true)}>
                  <Plus size={14} /> New Project
                </button>
              </motion.div>
            ) : (
              <div style={{
                display: "grid",
                gridTemplateColumns: "repeat(auto-fill, minmax(260px, 1fr))",
                gap: 16,
              }}>
                {projects.map((project) => (
                  <ProjectCard
                    key={project.id}
                    project={project}
                    onOpen={() => router.push(`/workspace/${project.id}`)}
                    onRename={handleRenameProject}
                    onDelete={handleDeleteProject}
                  />
                ))}
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
