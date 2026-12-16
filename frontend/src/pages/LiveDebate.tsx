import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { cancelDebate, eventsUrl, getMessages, getStatus } from "../lib/api";
import { usePolling } from "../lib/polling";
import { ClaimChip } from "../components/ClaimChip";
import { AppShell } from "../components/AppShell";
import { BotIcon, CheckIcon, ScalesIcon, WarnIcon } from "../components/Icons";

const FINISHED = ["completed", "failed", "cancelled", "out_of_scope"];
const STEPS = ["Setup", "Analyze", "Debate", "Conclude"];

export default function LiveDebate() {
  const { id = "" } = useParams();
  const nav = useNavigate();
  const [tick, setTick] = useState(0);
  const [selectedRound, setSelectedRound] = useState<number>(1);

  useEffect(() => {
    if (typeof EventSource === "undefined") return;
    const source = new EventSource(eventsUrl(id));
    source.onmessage = (e) => {
      setTick((t) => t + 1);
      try {
        if (JSON.parse(e.data).type === "end") source.close();
      } catch {
        /* ignore malformed event */
      }
    };
    source.onerror = () => source.close();
    return () => source.close();
  }, [id]);

  const { data, error } = usePolling(
    async () => ({ status: await getStatus(id), messages: await getMessages(id) }),
    (v) => FINISHED.includes(v.status.status),
    3000,
    tick,
  );

  useEffect(() => {
    if (data?.status.status === "completed") nav(`/report/${id}`);
  }, [data, id, nav]);

  if (error && !data) {
    return (
      <AppShell>
        <div className="error-box">{error}</div>
      </AppShell>
    );
  }

  if (!data) {
    return (
      <AppShell>
        <div className="card" style={{ textAlign: "center", padding: 48 }}>
          <div className="spinner" style={{ margin: "0 auto 12px" }} />
          <p style={{ margin: 0, color: "var(--text-secondary)" }}>Connecting to debate stream...</p>
        </div>
      </AppShell>
    );
  }

  const { status, messages } = data;
  const debateMsgs = messages.filter((m) => m.role === "supporter" || m.role === "opposer");
  const hasDebateMsgs = debateMsgs.length > 0;
  const maxRoundSeen = Math.max(1, ...debateMsgs.map((m) => m.round || 1));
  const totalRounds = status.rounds || 2;
  const activeRound = Math.min(selectedRound, maxRoundSeen);

  // Determine 4-step stepper state
  const stepIndex = (() => {
    if (status.status === "completed") return 3;
    const role = status.step?.role ?? "";
    if (["neutral", "judge", "voter", "tester"].includes(role)) return 3;
    if (hasDebateMsgs || ["supporter", "opposer"].includes(role)) return 2;
    if (status.status === "running" || status.status === "researching") return 1;
    return 0;
  })();

  const checklist = [
    { label: "Understanding your claim", done: stepIndex >= 1 || messages.length > 0, active: stepIndex === 0 },
    { label: "Identifying key perspectives", done: stepIndex >= 2 || hasDebateMsgs, active: stepIndex === 1 },
    { label: "Gathering relevant evidence", done: stepIndex >= 2 || messages.some((m) => m.content?.claims?.length), active: stepIndex === 1 && !hasDebateMsgs },
    { label: "Preparing arguments", done: stepIndex >= 3, active: stepIndex === 2 },
  ];

  const supporterMsg = debateMsgs.find((m) => m.role === "supporter" && (m.round || 1) === activeRound);
  const opposerMsg = debateMsgs.find((m) => m.role === "opposer" && (m.round || 1) === activeRound);

  return (
    <AppShell wide>
      {/* Status alerts */}
      {status.status === "out_of_scope" && (
        <div className="card-amber" style={{ marginBottom: 20, display: "flex", alignItems: "center", gap: 10 }}>
          <WarnIcon width={18} height={18} style={{ color: "var(--amber)" }} />
          <div>
            <strong>Out of Scope:</strong> This tool evaluates software and developer-tool ideas. {status.error}
          </div>
        </div>
      )}

      {status.status === "failed" && (
        <div className="error-box" style={{ marginBottom: 20 }}>
          Debate failed: {status.error ?? "Unknown error"}
        </div>
      )}

      {status.status === "needs_clarification" && (
        <div className="card-purple" style={{ marginBottom: 20 }}>
          This debate is waiting for answers to its clarifying questions.
        </div>
      )}

      {/* Header */}
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", gap: 16, flexWrap: "wrap", marginBottom: 8 }}>
        <div>
          <h1 className="page-title">
            {hasDebateMsgs ? `Debate – Round ${activeRound} of ${totalRounds}` : "Debate in Progress"}
          </h1>
          <p className="page-subtitle">
            {hasDebateMsgs
              ? "Live adversarial arguments with real-time 3-gate evidence verification."
              : "The AI agents are analyzing your idea, gathering evidence, and preparing their arguments..."}
          </p>
        </div>
        <div style={{ display: "flex", gap: 10 }}>
          {!FINISHED.includes(status.status) ? (
            <button className="btn btn-danger btn-sm" onClick={() => cancelDebate(id)}>
              Cancel Debate
            </button>
          ) : (
            <Link to="/new" className="btn btn-primary btn-sm">
              New Debate
            </Link>
          )}
        </div>
      </div>

      {/* 4-Step Progress Stepper */}
      <div className="stepper">
        <div className="stepper-line">
          <div className="stepper-line-fill" style={{ width: `${(stepIndex / (STEPS.length - 1)) * 100}%` }} />
        </div>
        {STEPS.map((label, i) => {
          const cls = i < stepIndex ? "step-node done" : i === stepIndex ? "step-node active" : "step-node";
          return (
            <div key={label} className={cls}>
              <div className="step-dot">{i < stepIndex ? <CheckIcon width={15} height={15} /> : i + 1}</div>
              <span className="step-label">{label}</span>
            </div>
          );
        })}
      </div>

      {/* Screen 3: Thinking Orb & Checklist (before debate arguments arrive) */}
      {!hasDebateMsgs ? (
        <div className="card" style={{ padding: "40px 28px" }}>
          <div className="orb-stage">
            <div className="orb-wrap">
              <div className="thinking-orb">
                <ScalesIcon width={52} height={52} />
              </div>
              <div style={{ fontSize: 15, fontWeight: 600, color: "#ddd6fe" }}>
                {status.step?.role ? `Running ${status.step.role} agent...` : "Analyzing your topic..."}
              </div>
            </div>

            <div className="checklist">
              {checklist.map((item) => (
                <div
                  key={item.label}
                  className={`checklist-item ${item.done ? "done" : item.active ? "active" : ""}`}
                >
                  <span>{item.label}</span>
                  {item.done ? (
                    <span style={{ color: "var(--green)" }}><CheckIcon width={16} height={16} /></span>
                  ) : item.active ? (
                    <span className="spinner" />
                  ) : (
                    <span style={{ width: 14, height: 14, borderRadius: "50%", border: "1px solid rgba(255,255,255,0.2)" }} />
                  )}
                </div>
              ))}
            </div>
          </div>
        </div>
      ) : (
        /* Screen 4: Live Debate Round VS Grid */
        <div style={{ display: "grid", gap: 18 }}>
          <div style={{ display: "flex", justifyContent: "center", gap: 8, flexWrap: "wrap" }}>
            {Array.from({ length: totalRounds }, (_, i) => i + 1).map((r) => (
              <button
                key={r}
                className={`btn btn-sm ${r === activeRound ? "btn-primary" : "btn-secondary"}`}
                disabled={r > maxRoundSeen}
                onClick={() => setSelectedRound(r)}
              >
                Round {r}
              </button>
            ))}
          </div>

          <div className="debate-vs-grid">
            {/* Agent A – Support */}
            <div className="card-green">
              <div className="agent-header">
                <span className="agent-avatar support">
                  <BotIcon width={18} height={18} />
                </span>
                <div>
                  <div style={{ fontWeight: 700, fontSize: 15, color: "#86efac" }}>Agent A – Support</div>
                  <div style={{ fontSize: 12, color: "var(--text-muted)" }}>
                    {supporterMsg ? `${supporterMsg.provider}/${supporterMsg.model}` : "Preparing argument..."}
                  </div>
                </div>
              </div>
              {supporterMsg?.content?.claims ? (
                <ul style={{ listStyle: "none", padding: 0, margin: 0 }}>
                  {supporterMsg.content.claims.map((c: any) => (
                    <ClaimChip key={c.id} claim={c} />
                  ))}
                </ul>
              ) : (
                <div style={{ padding: "24px 0", textAlign: "center", color: "var(--text-muted)" }}>
                  <div className="spinner" style={{ margin: "0 auto 8px" }} />
                  Drafting supporting case...
                </div>
              )}
            </div>

            <div className="vs-badge">VS</div>

            {/* Agent B – Oppose */}
            <div className="card-purple">
              <div className="agent-header">
                <span className="agent-avatar oppose">
                  <BotIcon width={18} height={18} />
                </span>
                <div>
                  <div style={{ fontWeight: 700, fontSize: 15, color: "#ddd6fe" }}>Agent B – Oppose</div>
                  <div style={{ fontSize: 12, color: "var(--text-muted)" }}>
                    {opposerMsg ? `${opposerMsg.provider}/${opposerMsg.model}` : "Preparing rebuttal..."}
                  </div>
                </div>
              </div>
              {opposerMsg?.content?.claims ? (
                <ul style={{ listStyle: "none", padding: 0, margin: 0 }}>
                  {opposerMsg.content.claims.map((c: any) => (
                    <ClaimChip key={c.id} claim={c} />
                  ))}
                </ul>
              ) : (
                <div style={{ padding: "24px 0", textAlign: "center", color: "var(--text-muted)" }}>
                  <div className="spinner" style={{ margin: "0 auto 8px" }} />
                  Drafting counter-arguments...
                </div>
              )}
            </div>
          </div>

          {/* Pagination Footer */}
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", paddingTop: 8 }}>
            <button
              className="btn btn-secondary btn-sm"
              disabled={activeRound <= 1}
              onClick={() => setSelectedRound((r) => Math.max(1, r - 1))}
            >
              ← Previous
            </button>
            <div style={{ display: "flex", gap: 6 }}>
              {Array.from({ length: totalRounds }, (_, i) => i + 1).map((r) => (
                <span
                  key={r}
                  style={{
                    width: r === activeRound ? 20 : 8,
                    height: 8,
                    borderRadius: 99,
                    background: r === activeRound ? "#a855f7" : "rgba(255,255,255,0.18)",
                    transition: "all 0.2s ease",
                  }}
                />
              ))}
            </div>
            <button
              className="btn btn-primary btn-sm"
              disabled={activeRound >= maxRoundSeen}
              onClick={() => setSelectedRound((r) => Math.min(maxRoundSeen, r + 1))}
            >
              Next Round →
            </button>
          </div>
        </div>
      )}
    </AppShell>
  );
}
