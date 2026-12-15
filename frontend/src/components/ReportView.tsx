import { ClaimChip } from "./ClaimChip";
import { Scoreboard } from "./Scoreboard";

const LABEL: Record<string, string> = { proceed: "Proceed", validate_first: "Validate first", dont_proceed: "Don't proceed" };
const BAND: Record<string, string> = { low: "#b42318", medium: "#b54708", high: "#1a7f37" };

// Pure display of a report object. Used by the private report page and the public shared page.
export function ReportView({ r }: { r: any }) {
  const v = r.verdict;
  const s = r.verification;
  return (
    <div>
      <h1>{r.brief.title}</h1>
      <p>
        <span style={{ fontSize: 13, background: "#eee", borderRadius: 10, padding: "2px 10px" }}>
          Verdict: {LABEL[v.final]}
        </span>{" "}
        <small>confidence {v.confidence_label}, votes {v.votes.join(", ")}</small>
      </p>
      {v.disagreement && <p><b>Signals disagree:</b> judge leans {v.judge_lean}, neutral leans {v.neutral_lean}.</p>}
      {v.voter_diversity > 1 && <p><small>Votes came from {v.voter_diversity} different providers: {v.voter_providers.join(", ")}.</small></p>}
      <p><b>Cheapest next test:</b> {r.next_test.test}</p>
      <Scoreboard sb={r.scoreboard} />
      <h3>Possible competitors and alternatives</h3>
      <ul>
        {r.competitors.map((c: any) => (
          <li key={c.evidence_id}>
            <a href={c.url} target="_blank" rel="noreferrer">{c.name}</a> <small>{c.activity_signal} - overlap {c.overlap}</small>
          </li>
        ))}
      </ul>
      <h3>Criteria</h3>
      <ul>
        {Object.entries<any>(r.criteria).map(([k, c]) => (
          <li key={k}><b>{k.replace(/_/g, " ")}</b>: <span style={{ color: BAND[c.band], fontWeight: 600 }}>{c.band}</span> - {c.reason}</li>
        ))}
      </ul>
      <small>Rough indicator {r.rough_score}/100. {r.rough_score_note}</small>
      <h3>Strongest for</h3><p>{r.strongest_for}</p>
      <h3>Strongest against</h3><p>{r.strongest_against}</p>
      <h3>Unresolved</h3>
      <ul>{r.unresolved.map((u: string, i: number) => <li key={i}>{u}</li>)}</ul>
      <h3>Cheapest next test</h3>
      <p><b>Assumption:</b> {r.next_test.assumption}</p>
      <p><b>Test:</b> {r.next_test.test}</p>
      <p><b>Cost:</b> {r.next_test.cost} - <b>Time:</b> {r.next_test.time}</p>
      <p><b>Pass:</b> {r.next_test.pass_signal}<br /><b>Fail:</b> {r.next_test.fail_signal}</p>
      {r.pivots?.length > 0 && (
        <>
          <h3>Possible pivots</h3>
          <ul>{r.pivots.map((p: any, i: number) => <li key={i}><b>{p.title}</b>: {p.why} <i>First test: {p.first_test}</i></li>)}</ul>
        </>
      )}
      <h3>Debate claims</h3>
      {r.transcript.map((t: any, i: number) => (
        <div key={i}>
          <b>{t.role} (round {t.round})</b>
          <ul style={{ listStyle: "none", padding: 0 }}>{t.claims.map((c: any) => <ClaimChip key={c.id} claim={c} />)}</ul>
        </div>
      ))}
      <p>
        Evidence check: {s.verified} of {s.total} claims verified; {s.downgraded_unknown_url} dropped (unknown URL),{" "}
        {s.downgraded_quote_not_found} dropped (quote not found), {s.downgraded_not_supported ?? 0} dropped (quote does not support the claim).
      </p>
      <p><small>Models: {Object.entries<string>(r.models_used).map(([k, m]) => `${k} ${m}`).join(" | ")}</small></p>
      <p><i>{r.disclaimer}</i></p>
    </div>
  );
}
