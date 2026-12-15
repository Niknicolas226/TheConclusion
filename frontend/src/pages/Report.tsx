import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { createShare, followUp, getDiff, getReport, markdownUrl, revokeShare, sendFeedback } from "../lib/api";
import { saveDebate } from "../lib/store";
import { ReportView } from "../components/ReportView";

function Feedback({ id }: { id: string }) {
  const [sent, setSent] = useState(false);
  const [useful, setUseful] = useState(true);
  const [changed, setChanged] = useState(false);
  const [found, setFound] = useState(false);
  const [comment, setComment] = useState("");
  if (sent) return <p>Thanks, that feedback is how this tool gets better.</p>;
  return (
    <section style={{ borderTop: "1px solid #ddd", marginTop: 24, paddingTop: 12 }}>
      <h3>Was this useful?</h3>
      <label><input type="checkbox" checked={useful} onChange={(e) => setUseful(e.target.checked)} /> Useful</label><br />
      <label><input type="checkbox" checked={found} onChange={(e) => setFound(e.target.checked)} /> It showed me a competitor I had missed</label><br />
      <label><input type="checkbox" checked={changed} onChange={(e) => setChanged(e.target.checked)} /> It changed what I will do</label><br />
      <textarea rows={2} style={{ width: "100%" }} placeholder="Anything wrong or missing?" value={comment} onChange={(e) => setComment(e.target.value)} />
      <button onClick={() => sendFeedback(id, { useful, changed_decision: changed, found_new_competitor: found, comment }).then(() => setSent(true))}>
        Send
      </button>
    </section>
  );
}

function FollowUp({ id, title }: { id: string; title: string }) {
  const nav = useNavigate();
  const [text, setText] = useState("");
  const [outcome, setOutcome] = useState("inconclusive");
  const [error, setError] = useState<string | null>(null);
  async function submit() {
    try {
      const res = await followUp(id, text, outcome);
      saveDebate(res.id, res.access_token, `${title} (follow-up)`);
      nav(`/debate/${res.id}`);
    } catch (e) {
      setError(String(e));
    }
  }
  return (
    <section style={{ borderTop: "1px solid #ddd", marginTop: 24, paddingTop: 12 }}>
      <h3>Ran the test? Report what happened</h3>
      <p><small>You get an updated verdict and a diff against this one. If this debate used your own keys, run the follow-up from the API with your keys again.</small></p>
      <select value={outcome} onChange={(e) => setOutcome(e.target.value)}>
        <option value="pass">It passed</option><option value="fail">It failed</option><option value="inconclusive">Inconclusive</option>
      </select>
      <textarea rows={3} style={{ width: "100%" }} placeholder="What did you do, and what numbers did you see? (10+ characters)" value={text} onChange={(e) => setText(e.target.value)} />
      <button disabled={text.trim().length < 10} onClick={submit}>Get updated verdict</button>
      {error && <pre style={{ color: "crimson", whiteSpace: "pre-wrap" }}>{error}</pre>}
    </section>
  );
}

function Diff({ id }: { id: string }) {
  const [d, setD] = useState<any>(null);
  useEffect(() => { getDiff(id).then(setD).catch(() => setD(null)); }, [id]);
  if (!d) return null;
  return (
    <section style={{ background: "#f6f8fa", padding: 12, borderRadius: 8, margin: "12px 0" }}>
      <h3 style={{ marginTop: 0 }}>Change since the previous debate</h3>
      <p>Verdict: {d.verdict[0]} to {d.verdict[1]} {d.verdict_changed ? "(changed)" : "(unchanged)"}</p>
      {Object.entries<any>(d.bands_changed).map(([k, [a, b]]) => <p key={k}>{k.replace(/_/g, " ")}: {a} to {b}</p>)}
      {d.red_flags_cleared.length > 0 && <p>Red flags cleared: {d.red_flags_cleared.join(", ")}</p>}
      {d.red_flags_added.length > 0 && <p>New red flags: {d.red_flags_added.join(", ")}</p>}
      <p><small>Next test was: {d.next_test_before}. Now: {d.next_test_after}</small></p>
    </section>
  );
}

export default function Report() {
  const { id = "" } = useParams();
  const [r, setR] = useState<any>(null);
  const [error, setError] = useState<string | null>(null);
  const [shareUrl, setShareUrl] = useState<string | null>(null);
  useEffect(() => { getReport(id).then(setR).catch((e) => setError(String(e))); }, [id]);

  if (error) return <pre style={{ color: "crimson" }}>{error}</pre>;
  if (!r) return <p>Loading report...</p>;

  async function share() {
    const res = await createShare(id);
    setShareUrl(`${window.location.origin}${res.path}`);
  }
  async function unshare() {
    await revokeShare(id);
    setShareUrl(null);
  }

  return (
    <div style={{ maxWidth: 900, margin: "2rem auto" }}>
      <p><Link to="/">New idea</Link> | <Link to="/dashboard">Your ideas</Link></p>
      <Diff id={id} />
      <ReportView r={r} />
      <p>
        <a href={markdownUrl(id)}>Download Markdown</a> |{" "}
        <button onClick={() => window.print()}>Print or save as PDF</button> |{" "}
        <button onClick={share}>Create share link</button> <button onClick={unshare}>Revoke links</button>
      </p>
      {shareUrl && <p>Anyone with this link can read the report: <code>{shareUrl}</code></p>}
      <FollowUp id={id} title={r.brief.title} />
      <Feedback id={id} />
    </div>
  );
}
