import { getInvite, tokenFor } from "./store";

export const BASE: string = import.meta.env.VITE_API_URL ?? "http://localhost:8000";

export type RoleModel = { provider: string; model: string };
export type Models = Partial<Record<"supporter" | "opposer" | "neutral" | "judge" | "tester" | "helper", RoleModel>> & {
  voter?: RoleModel[];
};

export type IdeaInput = {
  title: string;
  description: string;
  target_users?: string;
  problem?: string;
  project_type: string;
  rounds: number;
  clarify: boolean;
  pivots: boolean;
  models?: Models;
  keys?: Record<string, string>;
};

export type DebateStatus = {
  id: string;
  status: string;
  error?: string | null;
  rounds: number;
  step?: { role: string; round: number } | null;
  message_count: number;
  questions?: string[];
  parent_session_id?: string | null;
  assignment?: any;
};

export type Claim = {
  id: string;
  text: string;
  support: "source" | "assumption";
  source_url?: string | null;
  quote?: string | null;
  strength: string;
  verified: boolean;
  downgrade_reason?: string | null;
  entailment?: "yes" | "partial" | "no" | null;
};

export type Message = { id: number; role: string; round: number; provider: string; model: string; content: any };

async function parse<T>(res: Response): Promise<T> {
  if (!res.ok) {
    const text = await res.text();
    throw new Error(`${res.status}: ${text}`);
  }
  return (await res.json()) as T;
}

const authed = (id: string, extra: HeadersInit = {}): HeadersInit => ({ "X-Debate-Token": tokenFor(id), ...extra });
const json = { "Content-Type": "application/json" };

export async function createDebate(idea: IdeaInput) {
  const res = await fetch(`${BASE}/api/v1/debates`, {
    method: "POST",
    headers: { ...json, "X-Invite-Code": getInvite() },
    body: JSON.stringify(idea),
  });
  return parse<{ id: string; status: string; questions?: string[]; access_token?: string; duplicate?: boolean }>(res);
}

export async function answerClarification(id: string, answers: string[]) {
  const res = await fetch(`${BASE}/api/v1/debates/${id}/clarify`, {
    method: "POST", headers: authed(id, json), body: JSON.stringify({ answers }),
  });
  return parse<{ id: string; status: string }>(res);
}

export const getStatus = async (id: string) =>
  parse<DebateStatus>(await fetch(`${BASE}/api/v1/debates/${id}`, { headers: authed(id) }));
export const getMessages = async (id: string) =>
  parse<Message[]>(await fetch(`${BASE}/api/v1/debates/${id}/messages`, { headers: authed(id) }));
export const getReport = async (id: string) =>
  parse<any>(await fetch(`${BASE}/api/v1/debates/${id}/report`, { headers: authed(id) }));
export const cancelDebate = async (id: string) =>
  parse<{ status: string }>(await fetch(`${BASE}/api/v1/debates/${id}/cancel`, { method: "POST", headers: authed(id) }));
export const markdownUrl = (id: string) => `${BASE}/api/v1/debates/${id}/report.md?token=${encodeURIComponent(tokenFor(id))}`;
export const eventsUrl = (id: string) => `${BASE}/api/v1/debates/${id}/events?token=${encodeURIComponent(tokenFor(id))}`;

export async function followUp(id: string, result_text: string, outcome: string, models?: Models, keys?: Record<string, string>) {
  const res = await fetch(`${BASE}/api/v1/debates/${id}/followup`, {
    method: "POST",
    headers: authed(id, { ...json, "X-Invite-Code": getInvite() }),
    body: JSON.stringify({ result_text, outcome, models, keys }),
  });
  return parse<{ id: string; access_token: string; parent: string }>(res);
}
export const getDiff = async (id: string) =>
  parse<any>(await fetch(`${BASE}/api/v1/debates/${id}/diff`, { headers: authed(id) }));

export const createShare = async (id: string) =>
  parse<{ share_token: string; path: string }>(await fetch(`${BASE}/api/v1/debates/${id}/share`, { method: "POST", headers: authed(id) }));
export const revokeShare = async (id: string) =>
  parse<{ revoked: number }>(await fetch(`${BASE}/api/v1/debates/${id}/share`, { method: "DELETE", headers: authed(id) }));
export const getShared = async (token: string) => parse<any>(await fetch(`${BASE}/api/v1/shared/${token}`));

export async function sendFeedback(id: string, body: { useful: boolean; changed_decision?: boolean; found_new_competitor?: boolean; comment?: string }) {
  const res = await fetch(`${BASE}/api/v1/debates/${id}/feedback`, { method: "POST", headers: authed(id, json), body: JSON.stringify(body) });
  return parse<{ ok: boolean }>(res);
}

export async function getDashboard(debates: { id: string; token: string }[]) {
  const res = await fetch(`${BASE}/api/v1/dashboard`, { method: "POST", headers: json, body: JSON.stringify({ debates }) });
  return parse<any>(res);
}
