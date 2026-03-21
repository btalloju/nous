const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

function getToken(): string | null {
  if (typeof window === "undefined") return null;
  return localStorage.getItem("nous_token");
}

async function apiFetch<T>(path: string, options: RequestInit = {}): Promise<T> {
  const token = getToken();
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    ...(options.headers as Record<string, string>),
  };
  if (token) {
    headers["Authorization"] = `Bearer ${token}`;
  }

  const res = await fetch(`${API_BASE}${path}`, { ...options, headers });
  if (!res.ok) {
    const error = await res.text();
    throw new Error(error || `HTTP ${res.status}`);
  }
  if (res.status === 204) return null as T;
  return res.json();
}

export const api = {
  login: (password: string) =>
    apiFetch<{ access_token: string }>("/api/auth/login", {
      method: "POST",
      body: JSON.stringify({ password }),
    }),

  getSettings: () => apiFetch<any>("/api/settings"),
  updateSettings: (data: any) =>
    apiFetch<any>("/api/settings", { method: "PUT", body: JSON.stringify(data) }),

  listConversations: () => apiFetch<any[]>("/api/conversations"),
  createConversation: (title?: string) =>
    apiFetch<any>("/api/conversations", {
      method: "POST",
      body: JSON.stringify({ title }),
    }),
  getConversationMessages: (id: string) =>
    apiFetch<any[]>(`/api/conversations/${id}`),

  listKnowledge: () => apiFetch<any[]>("/api/knowledge"),
  deleteKnowledge: (id: string) =>
    apiFetch<null>(`/api/knowledge/${id}`, { method: "DELETE" }),

  listMemories: () => apiFetch<any[]>("/api/memory"),
  deleteMemory: (id: string) =>
    apiFetch<null>(`/api/memory/${id}`, { method: "DELETE" }),

  listLogs: (logType?: string) =>
    apiFetch<any[]>(`/api/logs${logType ? `?log_type=${logType}` : ""}`),

  uploadKnowledge: async (formData: FormData) => {
    const token = getToken();
    const res = await fetch(`${API_BASE}/api/knowledge`, {
      method: "POST",
      headers: token ? { Authorization: `Bearer ${token}` } : {},
      body: formData,
    });
    if (!res.ok) throw new Error(await res.text());
    return res.json();
  },
};
