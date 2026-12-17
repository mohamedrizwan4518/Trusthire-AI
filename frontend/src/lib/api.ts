const API_ROOT = (import.meta.env.VITE_API_URL || "").replace(/\/$/, "");
const API_BASE = `${API_ROOT}/api/v1`;

export function getStoredToken(): string | null {
  return localStorage.getItem("trusthire_token");
}

export function setStoredToken(token: string | null): void {
  if (token) {
    localStorage.setItem("trusthire_token", token);
  } else {
    localStorage.removeItem("trusthire_token");
  }
}

async function handleResponse<T>(res: Response): Promise<T> {
  if (!res.ok) {
    let detail = `Request failed (${res.status})`;
    try {
      const body = await res.json();
      if (body?.detail) {
        detail = typeof body.detail === "string" ? body.detail : JSON.stringify(body.detail);
      }
    } catch {
      // ignore non-json error
    }
    throw new Error(detail);
  }
  return res.json() as Promise<T>;
}

export async function apiRequest<T>(path: string, options: RequestInit = {}): Promise<T> {
  const token = getStoredToken();
  const headers: Record<string, string> = {
    ...(options.headers as Record<string, string> | undefined),
  };
  if (!(options.body instanceof FormData) && !headers["Content-Type"]) {
    headers["Content-Type"] = "application/json";
  }
  if (token) {
    headers["Authorization"] = `Bearer ${token}`;
  }

  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  });
  return handleResponse<T>(res);
}

export async function downloadExportFile(
  reportType: string,
  exportFormat: "pdf" | "csv" | "xlsx",
  jobId?: number | null,
  candidateId?: number | null
): Promise<void> {
  const params = new URLSearchParams({
    report_type: reportType,
    export_format: exportFormat,
  });
  if (jobId) params.set("job_id", String(jobId));
  if (candidateId) params.set("candidate_id", String(candidateId));

  const token = getStoredToken();
  const res = await fetch(`${API_BASE}/reports/export?${params.toString()}`, {
    headers: token ? { Authorization: `Bearer ${token}` } : {},
  });
  if (!res.ok) {
    let msg = `Export failed (${res.status})`;
    try {
      const j = await res.json();
      if (j.detail) msg = j.detail;
    } catch {
      // ignore
    }
    throw new Error(msg);
  }
  const blob = await res.blob();
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = `trusthire_${reportType}.${exportFormat}`;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
}
