import { useState, type FormEvent } from "react";
import { useNavigate } from "react-router-dom";
import { answerClarification, createDebate } from "../lib/api";
import { getDefaults, getInvite, saveDebate, setInvite } from "../lib/store";
import { ModelPicker, emptyPicker, toModels } from "../components/ModelPicker";
import { AppShell } from "../components/AppShell";

const TYPES: [string, string][] = [
  ["library", "Library or SDK"],
  ["cli", "CLI tool"],
  ["github_app", "GitHub app or bot"],
  ["extension", "Browser or editor extension"],
  ["dev_saas", "Developer SaaS"],
  ["ai_agent", "AI agent or LLM tool"],
  ["other_software", "Other software project"],
];

export default function NewIdea() {
  const nav = useNavigate();
  const defaults = getDefaults();
  const [form, setForm] = useState({
    title: "",
    description: "",
    target_users: "",
    problem: "",
    project_type: defaults.projectType,
    rounds: defaults.rounds,
    clarify: defaults.clarify,
    pivots: defaults.pivots,
  });
  const [own, setOwn] = useState(false);
  const [picker, setPicker] = useState(emptyPicker());
  const [invite, setInviteState] = useState(getInvite());
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [pending, setPending] = useState<{ id: string; questions: string[] } | null>(null);
  const [answers, setAnswers] = useState<string[]>([]);
  const set = (k: string, v: string | number | boolean) => setForm({ ...form, [k]: v });

  const estimate = 3 * form.rounds * 2 + 3 + 3 + 3 + (form.pivots ? 1 : 0) + 3;

  async function submit(e: FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      setInvite(invite);
      const extra = own ? toModels(picker) : {};
      const res = await createDebate({ ...form, ...extra });
      if (res.access_token) saveDebate(res.id, res.access_token, form.title);
      if (res.status === "needs_clarification" && res.questions) {
        setPending({ id: res.id, questions: res.questions });
        setAnswers(res.questions.map(() => ""));
      } else {
        nav(`/debate/${res.id}`);
      }
    } catch (err) {
      setError(String(err));
    } finally {
      setBusy(false);
    }
  }

  async function sendAnswers() {
    if (!pending) return;
    setBusy(true);
    try {
      await answerClarification(pending.id, answers);
      nav(`/debate/${pending.id}`);
    } catch (err) {
      setError(String(err));
      setBusy(false);
    }
  }

  if (pending) {
    return (
      <AppShell>
        <div style={{ maxWidth: 680 }}>
          <div className="page-header">
            <h1 className="page-title">A few quick questions</h1>
            <p className="page-subtitle">Answer these so the agents can ground the debate in your exact scope.</p>
          </div>
          <div className="card" style={{ display: "grid", gap: 18 }}>
            {pending.questions.map((q, i) => (
              <div key={i} className="field">
                <label className="field-label">{q}</label>
                <textarea
                  className="textarea"
                  rows={2}
                  value={answers[i]}
                  onChange={(e) => setAnswers(answers.map((a, j) => (j === i ? e.target.value : a)))}
                />
              </div>
            ))}
            {error && <div className="error-box">{error}</div>}
            <button className="btn btn-primary btn-block" disabled={busy} onClick={sendAnswers}>
              {busy ? "Starting debate..." : "Start the Debate →"}
            </button>
          </div>
        </div>
      </AppShell>
    );
  }

  return (
    <AppShell>
      <div style={{ maxWidth: 740 }}>
        <div className="page-header">
          <h1 className="page-title">Start a New Debate</h1>
          <p className="page-subtitle">
            Set up your topic and let AI agents debate from multiple perspectives with verified web evidence.
          </p>
        </div>

        <form onSubmit={submit} className="card" style={{ display: "grid", gap: 16, padding: 24 }}>
          <div className="field">
            <label className="field-label">Topic *</label>
            <input
              className="input"
              placeholder="e.g. Release checklist bot"
              value={form.title}
              required
              minLength={3}
              onChange={(e) => set("title", e.target.value)}
            />
          </div>

          <div className="field">
            <label className="field-label">Tool Type</label>
            <select
              className="select"
              value={form.project_type}
              onChange={(e) => set("project_type", e.target.value)}
            >
              {TYPES.map(([v, l]) => (
                <option key={v} value={v}>{l}</option>
              ))}
            </select>
          </div>

          <div className="field">
            <label className="field-label">
              <span>Your Idea / Claim *</span>
              <span className="field-hint">{form.description.length}/1000</span>
            </label>
            <textarea
              className="textarea"
              placeholder="Describe the idea clearly (at least 20 characters)..."
              rows={4}
              maxLength={1000}
              value={form.description}
              required
              minLength={20}
              onChange={(e) => set("description", e.target.value)}
            />
          </div>

          <div className="grid-2">
            <div className="field">
              <label className="field-label">Target Audience (Optional)</label>
              <input
                className="input"
                placeholder="e.g. Solo developers, CS students"
                value={form.target_users}
                onChange={(e) => set("target_users", e.target.value)}
              />
            </div>

            <div className="field">
              <label className="field-label">Problem It Solves (Optional)</label>
              <input
                className="input"
                placeholder="e.g. Prevents missed release steps"
                value={form.problem}
                onChange={(e) => set("problem", e.target.value)}
              />
            </div>
          </div>

          <div className="grid-2">
            <div className="field">
              <label className="field-label">Rounds</label>
              <select
                className="select"
                value={form.rounds}
                onChange={(e) => set("rounds", Number(e.target.value))}
              >
                <option value={1}>1 Round (~{3 * 1 * 2 + 12} requests)</option>
                <option value={2}>2 Rounds (~{estimate} requests)</option>
                <option value={3}>3 Rounds (~{3 * 3 * 2 + 12} requests)</option>
              </select>
            </div>

            <div className="field">
              <label className="field-label">Invite Code (Optional)</label>
              <input
                className="input"
                placeholder="If required by server"
                value={invite}
                onChange={(e) => setInviteState(e.target.value)}
              />
            </div>
          </div>

          <div style={{ display: "grid", gap: 10, paddingTop: 4 }}>
            <label className="checkbox-row">
              <input type="checkbox" checked={form.clarify} onChange={(e) => set("clarify", e.target.checked)} />
              <span>Ask me clarifying questions first</span>
            </label>
            <label className="checkbox-row">
              <input type="checkbox" checked={form.pivots} onChange={(e) => set("pivots", e.target.checked)} />
              <span>Suggest narrower pivots at the end</span>
            </label>
            <label className="checkbox-row">
              <input type="checkbox" checked={own} onChange={(e) => setOwn(e.target.checked)} />
              <span>Use my own models and API keys (BYOK)</span>
            </label>
          </div>

          {own && <ModelPicker value={picker} onChange={setPicker} />}

          {error && <div className="error-box">{error}</div>}

          <button type="submit" className="btn btn-primary btn-block" disabled={busy}>
            {busy ? "Starting Debate..." : "Start Debate →"}
          </button>
        </form>
      </div>
    </AppShell>
  );
}
