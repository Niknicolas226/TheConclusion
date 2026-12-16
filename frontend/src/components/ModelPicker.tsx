import type { Models } from "../lib/api";

export const PROVIDERS = ["openai", "anthropic", "gemini", "groq", "openrouter", "mistral", "deepseek", "together"];
const ROLES = ["supporter", "opposer", "judge"] as const;
const HINT: Record<string, string> = {
  supporter: "argues for the idea",
  opposer: "argues against it",
  judge: "scores criteria (use strongest model)",
};

export type Picker = {
  roles: Record<string, { provider: string; model: string }>;
  voterMode: "judge" | "each";
  keys: Record<string, string>;
};

export const emptyPicker = (): Picker => ({
  roles: {
    supporter: { provider: "openai", model: "" },
    opposer: { provider: "anthropic", model: "" },
    judge: { provider: "gemini", model: "" },
  },
  voterMode: "each",
  keys: {},
});

export function toModels(p: Picker): { models: Models; keys: Record<string, string> } {
  const models: Models = { supporter: p.roles.supporter, opposer: p.roles.opposer, judge: p.roles.judge };
  const used = [...new Set(ROLES.map((r) => p.roles[r].provider))];
  if (p.voterMode === "each") {
    const model = (prov: string) => ROLES.map((r) => p.roles[r]).find((m) => m.provider === prov)!.model;
    models.voter = used.map((provider) => ({ provider, model: model(provider) }));
  }
  const keys: Record<string, string> = {};
  used.forEach((prov) => (keys[prov] = p.keys[prov] ?? ""));
  return { models, keys };
}

export function ModelPicker({ value, onChange }: { value: Picker; onChange: (p: Picker) => void }) {
  const used = [...new Set(ROLES.map((r) => value.roles[r].provider))];
  const setRole = (role: string, field: "provider" | "model", v: string) =>
    onChange({ ...value, roles: { ...value.roles, [role]: { ...value.roles[role], [field]: v } } });

  return (
    <div className="card-subtle" style={{ display: "grid", gap: 12 }}>
      <div>
        <div style={{ fontWeight: 600, fontSize: 13 }}>Custom Models & BYOK Keys</div>
        <small style={{ color: "var(--text-muted)", fontSize: 12 }}>
          Keys stay in server memory for this single debate (never persisted or logged).
        </small>
      </div>
      {ROLES.map((role) => (
        <div key={role} style={{ display: "grid", gridTemplateColumns: "92px 130px 1fr", gap: 8, alignItems: "center" }}>
          <span style={{ fontSize: 13, fontWeight: 600, textTransform: "capitalize", color: "#ddd6fe" }}>{role}</span>
          <select
            className="select"
            value={value.roles[role].provider}
            onChange={(e) => setRole(role, "provider", e.target.value)}
          >
            {PROVIDERS.map((p) => (
              <option key={p} value={p}>{p}</option>
            ))}
          </select>
          <input
            className="input"
            placeholder={`model id (${HINT[role]})`}
            value={value.roles[role].model}
            onChange={(e) => setRole(role, "model", e.target.value)}
          />
        </div>
      ))}
      <div className="grid-2">
        {used.map((prov) => (
          <input
            key={prov}
            className="input"
            type="password"
            autoComplete="off"
            placeholder={`${prov} API key`}
            value={value.keys[prov] ?? ""}
            onChange={(e) => onChange({ ...value, keys: { ...value.keys, [prov]: e.target.value } })}
          />
        ))}
      </div>
      <div className="field">
        <label className="field-label">Voter mode</label>
        <select
          className="select"
          value={value.voterMode}
          onChange={(e) => onChange({ ...value, voterMode: e.target.value as Picker["voterMode"] })}
        >
          <option value="each">One vote per provider above (independent)</option>
          <option value="judge">Three votes from the judge's model</option>
        </select>
      </div>
      {used.length === 1 && (
        <small style={{ color: "var(--amber)" }}>All roles use one provider, so agreement is weaker evidence.</small>
      )}
    </div>
  );
}
