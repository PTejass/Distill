export class ApiError extends Error {
  status: number;

  constructor(status: number, message: string) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

export interface UserProfile {
  id: string;
  email: string;
  username?: string | null;
  created_at: string;
}

export interface AuthResponse {
  user: UserProfile;
  requires_email_confirmation: boolean;
}

export interface AnalysisOut {
  id: string;
  title?: string | null;
  genre?: string | null;
  analysis_text: string;
  word_count: number;
  model_used: string;
  created_at: string;
}

export interface GenreStatsOut {
  counts: Record<string, number>;
  total: number;
}

export interface SubmissionItemOut {
  position: number;
  content: string;
  word_count: number;
}

export interface SubmissionOut {
  id: string;
  created_at: string;
  analysis: AnalysisOut;
  items: SubmissionItemOut[];
}

export interface SubmissionSummaryOut {
  id: string;
  created_at: string;
  analysis: AnalysisOut;
}

export interface SubmissionListOut {
  items: SubmissionSummaryOut[];
  total: number;
  limit: number;
  offset: number;
}

function extractErrorMessage(body: unknown, fallback: string): string {
  if (body && typeof body === "object" && "detail" in body) {
    const detail = (body as { detail: unknown }).detail;
    if (typeof detail === "string" && detail.trim()) return detail;
    if (Array.isArray(detail) && detail.length > 0) {
      const first = detail[0];
      if (first && typeof first === "object" && "msg" in first) {
        return String((first as { msg: unknown }).msg);
      }
    }
  }
  return fallback;
}

export async function apiFetch<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers);
  if (init.body && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }

  let response: Response;
  try {
    response = await fetch(`/api${path}`, {
      ...init,
      headers,
      credentials: "include",
    });
  } catch {
    throw new ApiError(0, "Network error. Check your connection and try again.");
  }

  if (response.status === 204) {
    return undefined as T;
  }

  let data: unknown = null;
  const contentType = response.headers.get("content-type") || "";
  if (contentType.includes("application/json")) {
    try {
      data = await response.json();
    } catch {
      data = null;
    }
  }

  if (!response.ok) {
    const message = extractErrorMessage(data, `Request failed (${response.status})`);
    throw new ApiError(response.status, message);
  }

  return data as T;
}

export const authApi = {
  signup(email: string, password: string) {
    return apiFetch<AuthResponse>("/auth/signup", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    });
  },
  login(email: string, password: string) {
    return apiFetch<AuthResponse>("/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    });
  },
  logout() {
    return apiFetch<void>("/auth/logout", { method: "POST" });
  },
  me() {
    return apiFetch<UserProfile>("/auth/me");
  },
  updateUsername(username: string) {
    return apiFetch<UserProfile>("/auth/me", {
      method: "PATCH",
      body: JSON.stringify({ username }),
    });
  },
  health() {
    return apiFetch<{ status: string }>("/health");
  },
};

export const submissionsApi = {
  create(texts: string[]) {
    return apiFetch<SubmissionOut>("/submissions", {
      method: "POST",
      body: JSON.stringify({ texts }),
    });
  },
  list(limit = 10, offset = 0) {
    return apiFetch<SubmissionListOut>(`/submissions?limit=${limit}&offset=${offset}`);
  },
  stats() {
    return apiFetch<GenreStatsOut>("/submissions/stats");
  },
  get(id: string) {
    return apiFetch<SubmissionOut>(`/submissions/${id}`);
  },
  rerun(id: string) {
    return apiFetch<SubmissionOut>(`/submissions/${id}/rerun`, {
      method: "POST",
    });
  },
  delete(id: string) {
    return apiFetch<void>(`/submissions/${id}`, {
      method: "DELETE",
    });
  },
};
