import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { createShare, followUp, getDiff, getReport, markdownUrl, revokeShare, sendFeedback } from "../lib/api";
import { getSavedIds, saveDebate, toggleSaved } from "../lib/store";
import { ReportView } from "../components/ReportView";
import { AppShell } from "../components/AppShell";
import { ConfidenceRing } from "../components/ConfidenceRing";
import { BookmarkIcon, CheckIcon, DownloadIcon } from "../components/Icons";

type DetailTab = "overview" | "transcript" | "evidence" | "summary";

function Feedback({ id }: { id: string }) {
  const [sent, setSent] = useState(false);
  const [useful, setUseful] = useState(true);
  const [changed, setChanged] = useState(false);
  const [found, setFound] = useState(false);
  const [comment, setComment] = useState("");
  if (sent) {
    return (
      <div className="card-green" style={{ marginTop: 18 }}>
        Thanks — your feedback helps improve TheConclusion.
      </div>
    );
  }
  return (
    <section className="card no-print" style={{ marginTop: 18, display: "grid", gap: 12 }}>
      <h3 style={{ margin: 0, fontSize: 16 }}>Was this debate useful?</h3>
      <div style={{ display: "flex", gap: 18, flexWrap: "wrap" }}>
        <label className="checkbox-row">
          <input type="checkbox" checked={useful} onChange={(e) => setUseful(e.target.checked)} />
          <span>Useful</span>
        </label>
        <label className="checkbox-row">
          <input type="checkbox" checked={found} onChange={(e) => setFound(e.target.checked)} />
          <span>Found a missed competitor</span>
        </label>
        <label className="checkbox-row">
          <input type="checkbox" checked={changed} onChange={(e) => setChanged(e.target.checked)} />
          <span>Changed what I will do</span>
        </label>
      </div>
      <textarea
        className="textarea"
        rows={2}
        placeholder="Anything wrong or missing?"
        value={comment}
        onChange={(e) => setComment(e.target.value)}
      />
      <button
        className="btn btn-secondary btn-sm"
        style={{ justifySelf: "start" }}
        onClick={() => sendFeedback(id, { useful, changed_decision: changed, found_new_competitor: found, comment }).then(() => setSent(true))}
      >
        Send Feedback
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
    <section className="card no-print" style={{ marginTop: 18, display: "grid", gap: 12 }}>
      <div>
        <h3 style={{ margin: "0 0 4px", fontSize: 16 }}>Ran the test? Report what happened</h3>
        <p style={{ margin: 0, fontSize: 12, color: "var(--text-muted)" }}>
          Get an updated verdict and diff against this report.
        </p>
      </div>
      <select className="select" style={{ maxWidth: 220 }} value={outcome} onChange={(e) => setOutcome(e.target.value)}>
        <option value="pass">It passed</option>
        <option value="fail">It failed</option>
        <option value="inconclusive">Inconclusive</option>
      </select>
      <textarea
        className="textarea"
        rows={3}
        placeholder="What did you test and what numbers did you see? (10+ characters)"
        value={text}
        onChange={(e) => setText(e.target.value)}
      />
      <button className="btn btn-primary btn-sm" style={{ justifySelf: "start" }} disabled={text.trim().length < 10} onClick={submit}>
        Get Updated Verdict →
      </button>
      {error && <div className="error-box">{error}</div>}
    </section>
  );
}

function Diff({ id }: { id: string }) {
  const [d, setD] = useState<any>(null);
  useEffect(() => {
    getDiff(id).then(setD).catch(() => setD(null));
  }, [id]);
  if (!d) return null;
  return (
    <section className="card-purple" style={{ marginBottom: 16 }}>
      <h3 style={{ margin: "0 0 8px", fontSize: 15 }}>Change since previous debate</h3>
      <p style={{ margin: "0 0 6px", fontSize: 13 }}>
        Verdict: <strong>{d.verdict[0]}</strong> → <strong>{d.verdict[1]}</strong> {d.verdict_changed ? "(changed)" : "(unchanged)"}
      </p>
      {Object.entries<any>(d.bands_changed).map(([k, [a, b]]) => (
        <p key={k} style={{ margin: "2px 0", fontSize: 13, color: "var(--text-secondary)" }}>
          {k.replace(/_/g, " ")}: {a} → {b}
        </p>
      ))}
      {d.red_flags_cleared.length > 0 && <p style={{ margin: "4px 0", fontSize: 13, color: "#86efac" }}>Red flags cleared: {d.red_flags_cleared.join(", ")}</p>}
      {d.red_flags_added.length > 0 && <p style={{ margin: "4px 0", fontSize: 13, color: "#fca5a5" }}>New red flags: {d.red_flags_added.join(", ")}</p>}
    </section>
  );
}

export default function Report() {
  const { id = "" } = useParams();
  const [r, setR] = useState<any>(null);
  const [error, setError] = useState<string | null>(null);
  const [tab, setTab] = useState<DetailTab>("overview");
  const [shareUrl, setShareUrl] = useState<string | null>(null);
  const [saved, setSaved] = useState<boolean>(() => getSavedIds().includes(id));

  useEffect(() => {
    getReport(id).then(setR).catch((e) => setError(String(e)));
  }, [id]);

  if (error) {
    return (
      <AppShell>
        <div className="error-box">{error}</div>
      </AppShell>
    );
  }
  if (!r) {
    return (
      <AppShell>
        <div className="card" style={{ textAlign: "center", padding: 48 }}>
          <div className="spinner" style={{ margin: "0 auto 12px" }} />
          <p style={{ margin: 0, color: "var(--text-secondary)" }}>Loading conclusion report...</p>
        </div>
      </AppShell>
    );
  }

  async function share() {
    const res = await createShare(id);
    setShareUrl(`${window.location.origin}${res.path}`);
  }
  async function unshare() {
    await revokeShare(id);
    setShareUrl(null);
  }

  const score = typeof r.rough_score === "number" ? r.rough_score : 70;
  const roundsCount = new Set((r.transcript ?? []).map((t: any) => t.round)).size || 2;

  return (
    <AppShell wide>
      {/* Header */}
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", gap: 14, flexWrap: "wrap", marginBottom: 16 }}>
        <div>
          <Link to="/dashboard" className="no-print" style={{ fontSize: 13, color: "var(--text-muted)", display: "inline-block", marginBottom: 6 }}>
            ← Back to History
          </Link>
          <h1 className="page-title">
            <span style={{ color: "#a855f7", display: "inline-flex" }}><CheckIcon width={24} height={24} /></span>
            <span>The Conclusion</span>
          </h1>
          <p className="page-subtitle">A balanced analysis based on the debate, evidence, and key arguments.</p>
        </div>

        <button
          className={`btn btn-sm no-print ${saved ? "btn-primary" : "btn-secondary"}`}
          onClick={() => setSaved(toggleSaved(id))}
        >
          <BookmarkIcon width={15} height={15} />
          <span>{saved ? "Saved" : "Save"}</span>
        </button>
      </div>

      {/* Tabs (Screen 7 — Debate Detail) */}
      <div className="tabs no-print">
        {(
          [
            ["overview", "Overview"],
            ["transcript", "Full Transcript"],
            ["evidence", "Evidence"],
            ["summary", "Summary"],
          ] as [DetailTab, string][]
        ).map(([key, label]) => (
          <button key={key} className={`tab-btn ${tab === key ? "active" : ""}`} onClick={() => setTab(key)}>
            {label}
          </button>
        ))}
      </div>

      <Diff id={id} />

      <div className="detail-grid">
        <div style={{ minWidth: 0 }}>
          <ReportView r={r} tab={tab} />

          {/* Bottom Action Bar (Screen 5) */}
          <div className="no-print" style={{ display: "flex", gap: 10, flexWrap: "wrap", marginTop: 22 }}>
            <button
              className="btn btn-secondary"
              onClick={() => setTab(tab === "transcript" ? "overview" : "transcript")}
            >
              {tab === "transcript" ? "View Overview" : "View Full Debate"}
            </button>
            <a className="btn btn-secondary" href={markdownUrl(id)}>
              <DownloadIcon width={15} height={15} />
              Download Report
            </a>
            <button className="btn btn-secondary" onClick={() => window.print()}>
              Print / PDF
            </button>
            <button className="btn btn-secondary" onClick={share}>
              Share Link
            </button>
            {shareUrl && (
              <button className="btn btn-danger btn-sm" onClick={unshare}>
                Revoke
              </button>
            )}
            <Link to="/new" className="btn btn-primary" style={{ marginLeft: "auto" }}>
              New Debate →
            </Link>
          </div>

          {shareUrl && (
            <div className="card-subtle no-print" style={{ marginTop: 12, fontSize: 13 }}>
              Read-only share link: <code style={{ color: "#c4b5fd" }}>{shareUrl}</code>
            </div>
          )}

          <FollowUp id={id} title={r.brief.title} />
          <Feedback id={id} />
        </div>

        {/* Right Debate Info Sidebar (Screen 7) */}
        <aside className="card no-print" style={{ display: "grid", gap: 14, position: "sticky", top: 24 }}>
          <h3 style={{ margin: 0, fontSize: 15 }}>Debate Info</h3>
          <div style={{ display: "grid", gap: 10, fontSize: 13 }}>
            <div style={{ display: "flex", justifyContent: "space-between" }}>
              <span style={{ color: "var(--text-muted)" }}>Rounds</span>
              <strong>{roundsCount}</strong>
            </div>
            <div style={{ display: "flex", justifyContent: "space-between" }}>
              <span style={{ color: "var(--text-muted)" }}>Verified Claims</span>
              <strong>{r.verification?.verified}/{r.verification?.total}</strong>
            </div>
            <div style={{ display: "flex", justifyContent: "space-between" }}>
              <span style={{ color: "var(--text-muted)" }}>Competitors</span>
              <strong>{r.competitors?.length ?? 0}</strong>
            </div>
          </div>

          <div className="card-subtle" style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 10 }}>
            <div>
              <div style={{ fontSize: 12, color: "var(--green)", fontWeight: 700, marginBottom: 2 }}>Final Verdict</div>
              <div style={{ fontSize: 13, fontWeight: 600, textTransform: "capitalize" }}>
                {(r.verdict?.final ?? "").replace(/_/g, " ")}
              </div>
            </div>
            <ConfidenceRing value={score} size={58} stroke={5} label="" />
          </div>

          <a className="btn btn-secondary btn-block btn-sm" href={markdownUrl(id)}>
            <DownloadIcon width={14} height={14} /> Download Markdown
          </a>
        </aside>
      </div>
    </AppShell>
  );
}
