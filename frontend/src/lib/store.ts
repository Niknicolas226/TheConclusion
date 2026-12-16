// Per-browser memory of the debates this person started: id -> access token, plus the invite code,
// saved bookmarks, and local UI preferences for Settings.
const KEY = "theconclusion.debates";
const INVITE = "theconclusion.invite";
const SAVED = "theconclusion.saved";
const PROFILE = "theconclusion.profile";
const DEFAULTS = "theconclusion.defaults";

type Entry = { token: string; title: string; created: number };
export type Profile = { name: string; email: string };
export type DebateDefaults = { rounds: number; clarify: boolean; pivots: boolean; projectType: string };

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

export function getSavedIds(): string[] {
  try {
    return JSON.parse(localStorage.getItem(SAVED) ?? "[]");
  } catch {
    return [];
  }
}

export function toggleSaved(id: string): boolean {
  const set = new Set(getSavedIds());
  let saved = false;
  if (set.has(id)) {
    set.delete(id);
  } else {
    set.add(id);
    saved = true;
  }
  try {
    localStorage.setItem(SAVED, JSON.stringify([...set]));
  } catch {
    /* ignore */
  }
  return saved;
}

export function getProfile(): Profile {
  try {
    const raw = JSON.parse(localStorage.getItem(PROFILE) ?? "null");
    if (raw && typeof raw.name === "string") return raw;
  } catch {
    /* ignore */
  }
  return { name: "Nik", email: "nik@theconclusion.dev" };
}

export function setProfile(p: Profile): void {
  try {
    localStorage.setItem(PROFILE, JSON.stringify(p));
  } catch {
    /* ignore */
  }
}

export function getDefaults(): DebateDefaults {
  try {
    const raw = JSON.parse(localStorage.getItem(DEFAULTS) ?? "null");
    if (raw && typeof raw.rounds === "number") return raw;
  } catch {
    /* ignore */
  }
  return { rounds: 2, clarify: false, pivots: true, projectType: "library" };
}

export function setDefaults(d: DebateDefaults): void {
  try {
    localStorage.setItem(DEFAULTS, JSON.stringify(d));
  } catch {
    /* ignore */
  }
}
