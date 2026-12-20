export type User = { id: string; display_name: string; skill_level: string };
export type Project = { id: string; name: string };
export type Review = {
  id: string;
  project_id: string | null;
  created_at: string;
  status: string;
  overall_score: number | null;
  scores: Record<string, number> | null;
  findings_count: number;
  specialist_status?: Record<string, string>;
};
export type Finding = {
  id: string;
  title: string;
  file: string;
  line_start: number;
  line_end: number;
  category: string;
  severity: string;
  description: string;
  recommendation: string;
  evidence: string;
  verification_status: string;
};
export type Hint = { hint: string; references: { title: string; url: string }[] };

export function isFinished(status: string) {
  return ["COMPLETED", "PARTIAL", "FAILED"].includes(status);
}

export async function api<T>(path: string, token?: string, options: RequestInit = {}): Promise<T> {
  const headers = new Headers(options.headers);
  if (token) headers.set("Authorization", `Bearer ${token}`);
  if (options.body && !(options.body instanceof FormData)) {
    headers.set("Content-Type", "application/json");
  }
  const response = await fetch(`/api/v1${path}`, { ...options, headers, cache: "no-store" });
  if (!response.ok) {
    const data = await response.json().catch(() => null);
    throw new Error(data?.error?.message ?? `Request failed (${response.status}).`);
  }
  return response.json();
}
