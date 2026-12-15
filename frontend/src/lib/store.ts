// Per-browser memory of the debates this person started: id -> access token, plus the invite code.
// Tokens are the only credential for a debate. They live in localStorage (this browser only) and
// are never sent anywhere except to the API. Every access is wrapped: storage can be blocked.
const KEY = "theconclusion.debates";
const INVITE = "theconclusion.invite";

type Entry = { token: string; title: string; created: number };

function read(): Record<string, Entry> {
  try {
    return JSON.parse(localStorage.getItem(KEY) ?? "{}");
  } catch {
    return {};
  }
}

export function saveDebate(id: string, token: string, title: string): void {
  try {
    localStorage.setItem(KEY, JSON.stringify({ ...read(), [id]: { token, title, created: Date.now() } }));
  } catch {
    /* storage blocked: the debate still works until the tab closes, via the in-memory copy below */
  }
  memory[id] = token;
}

const memory: Record<string, string> = {};

export const tokenFor = (id: string): string => memory[id] ?? read()[id]?.token ?? "";
export const listDebates = (): { id: string; token: string; title: string; created: number }[] =>
  Object.entries(read())
    .map(([id, e]) => ({ id, ...e }))
    .sort((a, b) => b.created - a.created);

export function getInvite(): string {
  try {
    return localStorage.getItem(INVITE) ?? "";
  } catch {
    return "";
  }
}
export function setInvite(code: string): void {
  try {
    localStorage.setItem(INVITE, code);
  } catch {
    /* ignore */
  }
}
