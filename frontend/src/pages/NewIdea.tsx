import { useState, type FormEvent } from "react";
import { Link, useNavigate } from "react-router-dom";
import { answerClarification, createDebate } from "../lib/api";
import { getInvite, saveDebate, setInvite } from "../lib/store";
import { ModelPicker, emptyPicker, toModels } from "../components/ModelPicker";

const TYPES: [string, string][] = [
  ["library", "Library or SDK"], ["cli", "CLI tool"], ["github_app", "GitHub app or bot"],
  ["extension", "Browser or editor extension"], ["dev_saas", "Developer SaaS"], ["ai_agent", "AI agent or LLM tool"],
  ["other_software", "Other software project"],
];

export default function NewIdea() {
  const nav = useNavigate();
  const [form, setForm] = useState({
    title: "", description: "", target_users: "", problem: "", project_type: "library", rounds: 2, clarify: false, pivots: false,
  });
  const [own, setOwn] = useState(false);
  const [picker, setPicker] = useState(emptyPicker());
  const [invite, setInviteState] = useState(getInvite());
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [pending, setPending] = useState<{ id: string; questions: string[] } | null>(null);
  const [answers, setAnswers] = useState<string[]>([]);
  const set = (k: string, v: string | number | boolean) => setForm({ ...form, [k]: v });
  // supporter + opposer per round, entailment per message, neutral, judge, votes, tester, queries, curator, scope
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
    await answerClarification(pending.id, answers);
    nav(`/debate/${pending.id}`);
  }

  if (pending) {
    return (
      <div style={{ maxWidth: 640, margin: "2rem auto" }}>
        <h2>A few quick questions</h2>
        {pending.questions.map((q, i) => (
          <div key={i}>
            <p>{q}</p>
            <textarea rows={2} style={{ width: "100%" }} value={answers[i]}
              onChange={(e) => setAnswers(answers.map((a, j) => (j === i ? e.target.value : a)))} />
          </div>
        ))}
        <button onClick={sendAnswers}>Start the debate</button>
      </div>
    );
  }

  return (
    <form onSubmit={submit} style={{ maxWidth: 640, margin: "2rem auto", display: "grid", gap: 12 }}>
      <h1>TheConclusion</h1>
      <p>
        Before you spend weeks building a developer tool, find out who already built it and what the evidence says,
        with every claim linked to a real source. This is a structured critique, not a prediction.{" "}
        <Link to="/dashboard">Your ideas</Link>
      </p>
      <input placeholder="Idea title" value={form.title} required minLength={3} onChange={(e) => set("title", e.target.value)} />
      <select value={form.project_type} onChange={(e) => set("project_type", e.target.value)}>
        {TYPES.map(([v, l]) => <option key={v} value={v}>{l}</option>)}
      </select>
      <textarea placeholder="Describe the idea (at least 20 characters)" rows={5} value={form.description}
        required minLength={20} onChange={(e) => set("description", e.target.value)} />
      <input placeholder="Target users (optional)" value={form.target_users} onChange={(e) => set("target_users", e.target.value)} />
      <input placeholder="Problem it solves (optional)" value={form.problem} onChange={(e) => set("problem", e.target.value)} />
      <label>
        Rounds:{" "}
        <select value={form.rounds} onChange={(e) => set("rounds", Number(e.target.value))}>
          <option value={1}>1</option><option value={2}>2</option><option value={3}>3</option>
        </select>{" "}
        (about {estimate} model requests)
      </label>
      <label><input type="checkbox" checked={form.clarify} onChange={(e) => set("clarify", e.target.checked)} /> Ask me clarifying questions first</label>
      <label><input type="checkbox" checked={form.pivots} onChange={(e) => set("pivots", e.target.checked)} /> Suggest narrower pivots at the end</label>
      <label><input type="checkbox" checked={own} onChange={(e) => setOwn(e.target.checked)} /> Use my own models and API keys</label>
      {own && <ModelPicker value={picker} onChange={setPicker} />}
      <input placeholder="Invite code (if this server asks for one)" value={invite} onChange={(e) => setInviteState(e.target.value)} />
      <button disabled={busy}>{busy ? "Starting..." : "Run the debate"}</button>
      {error && <pre style={{ color: "crimson", whiteSpace: "pre-wrap" }}>{error}</pre>}
    </form>
  );
}
