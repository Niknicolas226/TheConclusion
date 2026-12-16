import { useState } from "react";
import { ClaimChip } from "./ClaimChip";
import { Scoreboard } from "./Scoreboard";
import { ConfidenceRing } from "./ConfidenceRing";
import { BotIcon, CheckIcon, TrophyIcon, WarnIcon } from "./Icons";

const LABEL: Record<string, string> = {
  proceed: "Proceed",
  validate_first: "Validate First",
  dont_proceed: "Don't Proceed",
};

const BAND_CLS: Record<string, string> = {
  low: "pill pill-red",
  medium: "pill pill-amber",
  high: "pill pill-green",
};

function verdictRingColor(v: string) {
  if (v === "proceed") return "#22c55e";
  if (v === "dont_proceed") return "#ef4444";
  return "#a855f7";
}

function confidenceScore(r: any): number {
  if (typeof r.rough_score === "number") return r.rough_score;
  const lbl = r.verdict?.confidence_label;
  if (lbl === "high") return 82;
  if (lbl === "medium") return 64;
  return 45;
}

// Pure display of a report object. Used by both Report (with tabs/sidebar) and Shared.
export function ReportView({ r, tab = "overview" }: { r: any; tab?: "overview" | "transcript" | "evidence" | "summary" }) {
  const v = r.verdict;
  const s = r.verification;
  const score = confidenceScore(r);
  const [openRounds, setOpenRounds] = useState<Record<number, boolean>>({ 1: true, 2: true });

  const toggleRound = (n: number) => setOpenRounds((prev) => ({ ...prev, [n]: !prev[n] }));

  // Group transcript by round
  const roundsMap = new Map<number, any[]>();
  (r.transcript ?? []).forEach((t: any) => {
    const key = t.round ?? 1;
    roundsMap.set(key, [...(roundsMap.get(key) ?? []), t]);
  });
  const roundEntries = [...roundsMap.entries()].sort((a, b) => a[0] - b[0]);

  if (tab === "transcript") {
    return (
      <div style={{ display: "grid", gap: 14 }}>
        {roundEntries.map(([roundNum, items]) => {
          const isOpen = openRounds[roundNum] ?? true;
          return (
            <div key={roundNum} className="card" style={{ padding: 0, overflow: "hidden" }}>
              <button
                onClick={() => toggleRound(roundNum)}
                style={{
                  width: "100%",
                  display: "flex",
                  justifyContent: "space-between",
                  alignItems: "center",
                  padding: "14px 18px",
                  background: "rgba(255,255,255,0.02)",
                  border: "none",
                  borderBottom: isOpen ? "1px solid rgba(255,255,255,0.07)" : "none",
                  color: "var(--text)",
                  fontWeight: 700,
                }}
              >
                <span>Round {roundNum}: {roundNum === 1 ? "Opening Arguments" : `Rebuttal ${roundNum - 1}`}</span>
                <span style={{ color: "var(--text-muted)", fontSize: 12 }}>{isOpen ? "Hide" : "Show"}</span>
              </button>
              {isOpen && (
                <div style={{ padding: 16, display: "grid", gap: 14 }}>
                  {items.map((t: any, idx: number) => {
                    const isSupport = t.role === "supporter";
                    return (
                      <div key={idx} className={isSupport ? "card-green" : "card-purple"} style={{ padding: 16 }}>
                        <div className="agent-header">
                          <span className={`agent-avatar ${isSupport ? "support" : "oppose"}`}>
                            <BotIcon width={16} height={16} />
                          </span>
                          <div>
                            <div style={{ fontWeight: 700, fontSize: 14 }}>
                              {isSupport ? "Agent A – Support" : t.role === "opposer" ? "Agent B – Oppose" : t.role.toUpperCase()}
                            </div>
                            <div style={{ fontSize: 12, color: "var(--text-muted)" }}>
                              {t.claims?.length ?? 0} claims cited
                            </div>
                          </div>
                        </div>
                        <ul style={{ listStyle: "none", padding: 0, margin: 0 }}>
                          {(t.claims ?? []).map((c: any) => (
                            <ClaimChip key={c.id} claim={c} />
                          ))}
                        </ul>
                      </div>
                    );
                  })}
                </div>
              )}
            </div>
          );
        })}
      </div>
    );
  }

  if (tab === "evidence") {
    return (
      <div style={{ display: "grid", gap: 16 }}>
        <div className="card">
          <h3 style={{ margin: "0 0 12px" }}>Evidence Verification Summary</h3>
          <p style={{ margin: 0, color: "var(--text-secondary)" }}>
            <strong style={{ color: "#86efac" }}>{s.verified}</strong> of <strong>{s.total}</strong> claims passed all 3 verification gates.{" "}
            {s.downgraded_unknown_url} dropped (unknown URL), {s.downgraded_quote_not_found} dropped (quote not found),{" "}
            {s.downgraded_not_supported ?? 0} dropped (quote does not support claim).
          </p>
        </div>

        <div className="card">
          <h3 style={{ margin: "0 0 12px" }}>Competitors & Alternatives ({r.competitors?.length ?? 0})</h3>
          {(!r.competitors || r.competitors.length === 0) ? (
            <p style={{ margin: 0, color: "var(--text-muted)" }}>No direct competitors extracted.</p>
          ) : (
            <div style={{ display: "grid", gap: 10 }}>
              {r.competitors.map((c: any) => (
                <div key={c.evidence_id} className="card-subtle" style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 12, flexWrap: "wrap" }}>
                  <div>
                    <a href={c.url} target="_blank" rel="noreferrer" style={{ fontWeight: 600 }}>{c.name}</a>
                    <div style={{ fontSize: 12, color: "var(--text-muted)", marginTop: 2 }}>{c.activity_signal}</div>
                  </div>
                  <span className="pill pill-purple">Overlap: {c.overlap}</span>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    );
  }

  if (tab === "summary") {
    return (
      <div style={{ display: "grid", gap: 16 }}>
        <div className="grid-2">
          <div className="card-green">
            <h3 style={{ margin: "0 0 8px", color: "#86efac" }}>Strongest Case For</h3>
            <p style={{ margin: 0, color: "#dcfce7", lineHeight: 1.6 }}>{r.strongest_for}</p>
          </div>
          <div className="card-purple">
            <h3 style={{ margin: "0 0 8px", color: "#ddd6fe" }}>Strongest Case Against</h3>
            <p style={{ margin: 0, color: "#ede9fe", lineHeight: 1.6 }}>{r.strongest_against}</p>
          </div>
        </div>

        <div className="card">
          <h3 style={{ margin: "0 0 12px" }}>Criteria Evaluation</h3>
          <div style={{ display: "grid", gap: 10 }}>
            {Object.entries<any>(r.criteria ?? {}).map(([k, c]) => (
              <div key={k} className="card-subtle" style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", gap: 12, flexWrap: "wrap" }}>
                <div style={{ flex: 1, minWidth: 200 }}>
                  <div style={{ fontWeight: 600, textTransform: "capitalize" }}>{k.replace(/_/g, " ")}</div>
                  <div style={{ fontSize: 13, color: "var(--text-secondary)", marginTop: 3 }}>{c.reason}</div>
                </div>
                <span className={BAND_CLS[c.band] ?? "pill pill-muted"}>{c.band}</span>
              </div>
            ))}
          </div>
          <p style={{ margin: "12px 0 0", fontSize: 12, color: "var(--text-muted)" }}>
            Rough indicator: {r.rough_score}/100. {r.rough_score_note}
          </p>
        </div>

        {r.pivots?.length > 0 && (
          <div className="card">
            <h3 style={{ margin: "0 0 12px" }}>Suggested Narrower Pivots</h3>
            <div style={{ display: "grid", gap: 10 }}>
              {r.pivots.map((p: any, i: number) => (
                <div key={i} className="card-subtle">
                  <div style={{ fontWeight: 700, color: "#ddd6fe" }}>{p.title}</div>
                  <div style={{ fontSize: 13, color: "var(--text-secondary)", margin: "4px 0" }}>{p.why}</div>
                  <div style={{ fontSize: 12, color: "var(--green)" }}>First test: {p.first_test}</div>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    );
  }

  // Default: Overview (Screen 5 — Conclusion / Results)
  return (
    <div style={{ display: "grid", gap: 18 }}>
      {/* Final Verdict Banner */}
      <div
        className="card"
        style={{
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
          gap: 20,
          flexWrap: "wrap",
          background: "linear-gradient(135deg, rgba(35, 22, 62, 0.9) 0%, rgba(18, 16, 30, 0.95) 100%)",
          borderColor: "var(--border-strong)",
          padding: "24px 26px",
        }}
      >
        <div style={{ flex: 1, minWidth: 240 }}>
          <div style={{ display: "inline-flex", alignItems: "center", gap: 7, color: "#fcd34d", fontWeight: 700, fontSize: 13, marginBottom: 8 }}>
            <TrophyIcon width={16} height={16} />
            <span>Final Verdict</span>
          </div>
          <h2 style={{ margin: "0 0 8px", fontSize: 28, fontWeight: 800, letterSpacing: "-0.02em" }}>
            {LABEL[v.final] ?? v.final}: {r.brief.title}
          </h2>
          <div style={{ display: "flex", gap: 8, flexWrap: "wrap", alignItems: "center", fontSize: 13, color: "var(--text-secondary)" }}>
            <span className="pill pill-purple">Confidence: {v.confidence_label}</span>
            <span className="pill pill-muted">Votes: {v.votes.join(", ")}</span>
            {v.voter_diversity > 1 && <span className="pill pill-green">{v.voter_diversity} model families</span>}
          </div>
          {v.disagreement && (
            <p style={{ margin: "10px 0 0", fontSize: 13, color: "#fcd34d", display: "flex", alignItems: "center", gap: 6 }}>
              <WarnIcon width={15} height={15} />
              <span>Signals disagree: judge leans {v.judge_lean}, neutral leans {v.neutral_lean}.</span>
            </p>
          )}
        </div>

        <ConfidenceRing value={score} size={102} stroke={8} color={verdictRingColor(v.final)} />
      </div>

      {/* Scoreboard: Key Strengths & Limitations */}
      <Scoreboard sb={r.scoreboard} />

      {/* Cheapest Next Test */}
      <div className="card">
        <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 10, marginBottom: 10, flexWrap: "wrap" }}>
          <h3 style={{ margin: 0, fontSize: 17 }}>Cheapest Falsifiable Next Test</h3>
          <div style={{ display: "flex", gap: 8 }}>
            <span className="pill pill-muted">Cost: {r.next_test.cost}</span>
            <span className="pill pill-purple">Time: {r.next_test.time}</span>
          </div>
        </div>
        <p style={{ margin: "0 0 8px", fontSize: 14, color: "#ede9fe", fontWeight: 500 }}>{r.next_test.test}</p>
        <p style={{ margin: "0 0 12px", fontSize: 13, color: "var(--text-secondary)" }}>
          <strong>Assumption tested:</strong> {r.next_test.assumption}
        </p>
        <div className="grid-2">
          <div className="card-subtle" style={{ borderColor: "var(--border-green)" }}>
            <div style={{ display: "flex", alignItems: "center", gap: 6, fontSize: 12, fontWeight: 700, color: "#86efac", marginBottom: 4 }}>
              <CheckIcon width={14} height={14} /> Pass Signal
            </div>
            <div style={{ fontSize: 13, color: "var(--text-secondary)" }}>{r.next_test.pass_signal}</div>
          </div>
          <div className="card-subtle" style={{ borderColor: "var(--border-red)" }}>
            <div style={{ display: "flex", alignItems: "center", gap: 6, fontSize: 12, fontWeight: 700, color: "#fca5a5", marginBottom: 4 }}>
              <WarnIcon width={14} height={14} /> Fail Signal
            </div>
            <div style={{ fontSize: 13, color: "var(--text-secondary)" }}>{r.next_test.fail_signal}</div>
          </div>
        </div>
      </div>

      {/* Footer note */}
      <div style={{ fontSize: 12, color: "var(--text-muted)", display: "flex", justifyContent: "space-between", gap: 12, flexWrap: "wrap" }}>
        <span>
          Models: {Object.entries<string>(r.models_used ?? {}).map(([k, m]) => `${k} (${m})`).join(" · ")}
        </span>
        <em>{r.disclaimer}</em>
      </div>
    </div>
  );
}
