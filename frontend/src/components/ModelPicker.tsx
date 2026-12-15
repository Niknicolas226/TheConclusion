import type { Models } from "../lib/api";

export const PROVIDERS = ["openai", "anthropic", "gemini", "groq", "openrouter", "mistral", "deepseek", "together"];
const ROLES = ["supporter", "opposer", "judge"] as const; // required; neutral, voters, tester default sensibly
const HINT: Record<string, string> = {
  supporter: "argues for the idea", opposer: "argues against it", judge: "scores the criteria - use your strongest model",
};

export type Picker = {
  roles: Record<string, { provider: string; model: string }>;
  voterMode: "judge" | "each"; // "each" = one vote per provider you entered a key for
  keys: Record<string, string>;
};

export const emptyPicker = (): Picker => ({
  roles: { supporter: { provider: "openai", model: "" }, opposer: { provider: "anthropic", model: "" }, judge: { provider: "gemini", model: "" } },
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
    <fieldset style={{ display: "grid", gap: 8 }}>
      <legend>Use my own models (optional)</legend>
      <small>
        Your keys are sent over HTTPS, kept in server memory for this one debate, and never stored or logged.
        Paid models cost real money: a debate is roughly 20 requests. Model ids change often, so type the current one.
      </small>
      {ROLES.map((role) => (
        <div key={role} style={{ display: "flex", gap: 6, flexWrap: "wrap", alignItems: "center" }}>
          <b style={{ width: 90 }}>{role}</b>
          <select value={value.roles[role].provider} onChange={(e) => setRole(role, "provider", e.target.value)}>
            {PROVIDERS.map((p) => <option key={p}>{p}</option>)}
          </select>
          <input placeholder="model id" value={value.roles[role].model} onChange={(e) => setRole(role, "model", e.target.value)} />
          <small>{HINT[role]}</small>
        </div>
      ))}
      {used.map((prov) => (
        <input
          key={prov} type="password" autoComplete="off" placeholder={`${prov} API key`}
          value={value.keys[prov] ?? ""} onChange={(e) => onChange({ ...value, keys: { ...value.keys, [prov]: e.target.value } })}
        />
      ))}
      <label>
        Voters:{" "}
        <select value={value.voterMode} onChange={(e) => onChange({ ...value, voterMode: e.target.value as Picker["voterMode"] })}>
          <option value="each">one vote per provider above (independent)</option>
          <option value="judge">three votes from the judge's model</option>
        </select>
      </label>
      {used.length === 1 && <small style={{ color: "#b54708" }}>All roles use one provider, so agreement is weaker evidence.</small>}
    </fieldset>
  );
}
