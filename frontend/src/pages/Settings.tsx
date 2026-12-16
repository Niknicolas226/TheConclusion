import { useState } from "react";
import { AppShell } from "../components/AppShell";
import { BotIcon, CheckIcon, SettingsIcon, UserIcon } from "../components/Icons";
import { getDefaults, getInvite, getProfile, setDefaults, setInvite, setProfile } from "../lib/store";

type Tab = "account" | "models" | "defaults" | "appearance";

export default function Settings() {
  const [tab, setTab] = useState<Tab>("account");
  const [profile, setProf] = useState(getProfile());
  const [defaults, setDef] = useState(getDefaults());
  const [invite, setInv] = useState(getInvite());
  const [savedMsg, setSavedMsg] = useState<string | null>(null);

  const flash = (msg: string) => {
    setSavedMsg(msg);
    window.setTimeout(() => setSavedMsg(null), 2500);
  };

  const initial = (profile.name || "N").trim().charAt(0).toUpperCase();

  const MENU: { id: Tab; label: string; icon: any }[] = [
    { id: "account", label: "Account", icon: UserIcon },
    { id: "models", label: "AI & Models", icon: BotIcon },
    { id: "defaults", label: "Debate Defaults", icon: SettingsIcon },
    { id: "appearance", label: "Appearance", icon: CheckIcon },
  ];

  return (
    <AppShell>
      <div className="page-header">
        <h1 className="page-title">Settings</h1>
        <p className="page-subtitle">Manage your profile, model preferences, and debate defaults.</p>
      </div>

      <div className="settings-grid">
        <nav className="settings-menu">
          {MENU.map((m) => {
            const Icon = m.icon;
            return (
              <button
                key={m.id}
                onClick={() => setTab(m.id)}
                className={`nav-item ${tab === m.id ? "active" : ""}`}
                style={{ width: "100%", textAlign: "left", background: tab === m.id ? undefined : "transparent", border: tab === m.id ? undefined : "1px solid transparent" }}
              >
                <Icon width={16} height={16} />
                <span>{m.label}</span>
              </button>
            );
          })}
        </nav>

        <div className="card" style={{ padding: 24 }}>
          {savedMsg && (
            <div className="pill pill-green" style={{ marginBottom: 16 }}>
              <CheckIcon width={14} height={14} /> {savedMsg}
            </div>
          )}

          {tab === "account" && (
            <div style={{ display: "grid", gap: 18 }}>
              <div>
                <h2 style={{ margin: "0 0 4px", fontSize: 18 }}>Account</h2>
                <p style={{ margin: 0, color: "var(--text-secondary)", fontSize: 13 }}>
                  Your local workspace profile (stored only in this browser).
                </p>
              </div>
              <div className="card-subtle" style={{ display: "flex", alignItems: "center", gap: 14 }}>
                <span className="avatar" style={{ width: 46, height: 46, fontSize: 18 }}>{initial}</span>
                <div>
                  <div style={{ fontWeight: 700, fontSize: 15 }}>{profile.name}</div>
                  <div style={{ fontSize: 13, color: "var(--text-muted)" }}>{profile.email}</div>
                </div>
              </div>
              <div className="field">
                <label className="field-label">Display Name</label>
                <input
                  className="input"
                  value={profile.name}
                  onChange={(e) => setProf({ ...profile, name: e.target.value })}
                />
              </div>
              <div className="field">
                <label className="field-label">Email</label>
                <input
                  className="input"
                  type="email"
                  value={profile.email}
                  onChange={(e) => setProf({ ...profile, email: e.target.value })}
                />
              </div>
              <button
                className="btn btn-primary"
                style={{ justifySelf: "start" }}
                onClick={() => {
                  setProfile(profile);
                  flash("Profile saved");
                }}
              >
                Save Changes
              </button>
            </div>
          )}

          {tab === "models" && (
            <div style={{ display: "grid", gap: 16 }}>
              <div>
                <h2 style={{ margin: "0 0 4px", fontSize: 18 }}>AI & Models</h2>
                <p style={{ margin: 0, color: "var(--text-secondary)", fontSize: 13 }}>
                  BYOK API keys are entered per-debate on the Create Debate form so they are never persisted to disk.
                </p>
              </div>
              <div className="field">
                <label className="field-label">Server Invite Code (Optional)</label>
                <input
                  className="input"
                  placeholder="Enter invite code if required"
                  value={invite}
                  onChange={(e) => setInv(e.target.value)}
                />
              </div>
              <button
                className="btn btn-primary"
                style={{ justifySelf: "start" }}
                onClick={() => {
                  setInvite(invite);
                  flash("Invite code updated");
                }}
              >
                Save Changes
              </button>
            </div>
          )}

          {tab === "defaults" && (
            <div style={{ display: "grid", gap: 16 }}>
              <div>
                <h2 style={{ margin: "0 0 4px", fontSize: 18 }}>Debate Defaults</h2>
                <p style={{ margin: 0, color: "var(--text-secondary)", fontSize: 13 }}>
                  Pre-filled options when you start a new debate.
                </p>
              </div>
              <div className="grid-2">
                <div className="field">
                  <label className="field-label">Default Rounds</label>
                  <select
                    className="select"
                    value={defaults.rounds}
                    onChange={(e) => setDef({ ...defaults, rounds: Number(e.target.value) })}
                  >
                    <option value={1}>1 Round</option>
                    <option value={2}>2 Rounds</option>
                    <option value={3}>3 Rounds</option>
                  </select>
                </div>
                <div className="field">
                  <label className="field-label">Default Tool Type</label>
                  <select
                    className="select"
                    value={defaults.projectType}
                    onChange={(e) => setDef({ ...defaults, projectType: e.target.value })}
                  >
                    <option value="library">Library or SDK</option>
                    <option value="cli">CLI tool</option>
                    <option value="github_app">GitHub app or bot</option>
                    <option value="extension">Browser or editor extension</option>
                    <option value="dev_saas">Developer SaaS</option>
                    <option value="ai_agent">AI agent or LLM tool</option>
                    <option value="other_software">Other software project</option>
                  </select>
                </div>
              </div>
              <label className="checkbox-row">
                <input
                  type="checkbox"
                  checked={defaults.clarify}
                  onChange={(e) => setDef({ ...defaults, clarify: e.target.checked })}
                />
                <span>Ask clarifying questions by default</span>
              </label>
              <label className="checkbox-row">
                <input
                  type="checkbox"
                  checked={defaults.pivots}
                  onChange={(e) => setDef({ ...defaults, pivots: e.target.checked })}
                />
                <span>Suggest narrower pivots by default</span>
              </label>
              <button
                className="btn btn-primary"
                style={{ justifySelf: "start" }}
                onClick={() => {
                  setDefaults(defaults);
                  flash("Debate defaults saved");
                }}
              >
                Save Changes
              </button>
            </div>
          )}

          {tab === "appearance" && (
            <div style={{ display: "grid", gap: 14 }}>
              <h2 style={{ margin: 0, fontSize: 18 }}>Appearance</h2>
              <div className="card-purple" style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                <div>
                  <div style={{ fontWeight: 700 }}>Obsidian Violet (Dark)</div>
                  <div style={{ fontSize: 12, color: "var(--text-secondary)" }}>Active workspace theme</div>
                </div>
                <span className="pill pill-purple">Active</span>
              </div>
            </div>
          )}
        </div>
      </div>
    </AppShell>
  );
}

