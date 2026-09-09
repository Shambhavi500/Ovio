// OVIO API client - typed, with WebSocket manager

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000/api";
const WS_BASE = process.env.NEXT_PUBLIC_WS_URL || "ws://127.0.0.1:8000/api";

async function request<T>(
  path: string,
  options: RequestInit = {}
): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: { "Content-Type": "application/json", ...options.headers },
    ...options,
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || `HTTP ${res.status}`);
  }
  return res.json();
}

// ── Projects ─────────────────────────────────────────────────────────────────

export const api = {
  projects: {
    list: () => request<{ projects: import("./types").Project[] }>("/projects"),
    get: (id: string) => request<import("./types").Project>(`/projects/${id}`),
    create: (name: string) =>
      request<{ success: boolean; project: import("./types").Project }>("/projects", {
        method: "POST",
        body: JSON.stringify({ name }),
      }),
    rename: (id: string, name: string) =>
      request<{ success: boolean; project: import("./types").Project }>(`/projects/${id}/rename`, {
        method: "PATCH",
        body: JSON.stringify({ name }),
      }),
    delete: (id: string) =>
      request<{ success: boolean }>(`/projects/${id}`, { method: "DELETE" }),
  },

  media: {
    analyze: (projectId: string, filePaths: string[]) =>
      request<{ success: boolean; media: import("./types").MediaFile[]; count: number }>(
        "/media/analyze",
        { method: "POST", body: JSON.stringify({ project_id: projectId, file_paths: filePaths }) }
      ),
    upload: async (projectId: string, files: File[]) => {
      const formData = new FormData();
      for (const f of files) {
        formData.append("files", f);
      }
      const res = await fetch(`${API_BASE}/projects/${projectId}/media/upload`, {
        method: "POST",
        body: formData,
      });
      if (!res.ok) {
        const err = await res.json().catch(() => ({ detail: res.statusText }));
        throw new Error(err.detail || `HTTP ${res.status}`);
      }
      return res.json() as Promise<{
        success: boolean;
        uploaded_count: number;
        media: import("./types").MediaFile[];
      }>;
    },
  },

  workflow: {
    start: (projectId: string, userRequest: string, mediaFilePaths: string[] = []) =>
      request<{ success: boolean; workflow_id: string; message: string }>("/workflow/start", {
        method: "POST",
        body: JSON.stringify({
          project_id: projectId,
          user_request: userRequest,
          media_file_paths: mediaFilePaths,
        }),
      }),
    status: (id: string) =>
      request<import("./types").WorkflowState>(`/workflow/${id}/status`),
  },

  davinci: {
    capabilities: () =>
      request<import("./types").ResolveCapabilities>("/davinci/capabilities"),
    connect: () =>
      request<{ success: boolean; message: string; capabilities?: import("./types").ResolveCapabilities }>(
        "/davinci/connect",
        { method: "POST" }
      ),
    reset: () => request<{ success: boolean; message: string }>("/davinci/reset", { method: "POST" }),
  },

  health: () => request<{ status: string }>("/health"),
};

// ── WebSocket Workflow Stream ─────────────────────────────────────────────────

export type WSMessage = import("./types").WorkflowUpdate | { type: "final_state"; [k: string]: unknown };

export class WorkflowStream {
  private ws: WebSocket | null = null;

  connect(
    projectId: string,
    userRequest: string,
    mediaFilePaths: string[],
    onMessage: (msg: WSMessage) => void,
    onClose?: () => void,
    onError?: (err: Event) => void
  ) {
    this.ws = new WebSocket(`${WS_BASE}/ws/workflow`);

    this.ws.onopen = () => {
      this.ws?.send(
        JSON.stringify({
          project_id: projectId,
          user_request: userRequest,
          media_file_paths: mediaFilePaths,
        })
      );
    };

    this.ws.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data);
        onMessage(data as WSMessage);
      } catch {
        // ignore parse errors
      }
    };

    this.ws.onclose = () => onClose?.();
    this.ws.onerror = (err) => onError?.(err);
  }

  disconnect() {
    this.ws?.close();
    this.ws = null;
  }
}
