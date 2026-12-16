import { CheckIcon, WarnIcon } from "./Icons";

type Flag = { id: string; label: string; reason: string };

const Stat = ({ label, value, sub }: { label: string; value: string | number; sub?: string }) => (
  <div className="card-subtle" style={{ padding: "14px 16px" }}>
    <div style={{ fontSize: 22, fontWeight: 800, letterSpacing: "-0.02em" }}>{value}</div>
    <div style={{ fontSize: 12, color: "var(--text-secondary)", marginTop: 2 }}>{label}</div>
    {sub && <div style={{ fontSize: 11, color: "var(--text-muted)", marginTop: 3 }}>{sub}</div>}
  </div>
);

export function Scoreboard({ sb }: { sb: any }) {
  const c = sb.counts;
  return (
    <section style={{ display: "flex", flexDirection: "column", gap: 16 }}>
      <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(135px, 1fr))", gap: 12 }}>
        <Stat label="Claims verified" value={`${c.verified}/${c.claims_total}`} sub={`${c.dropped} dropped, ${c.assumptions} assumptions`} />
        <Stat label="Competitors" value={c.competitors} sub={`${c.competitors_active} active, ${c.competitors_abandoned} abandoned`} />
        <Stat label="Green flags" value={c.green_flags} />
        <Stat label="Red flags" value={c.red_flags} />
        <Stat label="Limitations" value={c.limitations} />
        <Stat label="Unresolved" value={c.unresolved} />
      </div>

      <div className="grid-2">
        <div className="card-green">
          <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 12, fontWeight: 700, color: "#86efac" }}>
            <CheckIcon width={17} height={17} />
            <span>Key Strengths ({sb.green_flags.length})</span>
          </div>
          {sb.green_flags.length === 0 ? (
            <p style={{ margin: 0, color: "var(--text-secondary)", fontSize: 13 }}>No strong green flags triggered yet.</p>
          ) : (
            <ul style={{ listStyle: "none", padding: 0, margin: 0, display: "grid", gap: 9 }}>
              {sb.green_flags.map((f: Flag) => (
                <li key={f.id} style={{ display: "flex", gap: 8, fontSize: 13, lineHeight: 1.45 }}>
                  <span style={{ color: "var(--green)", flexShrink: 0, marginTop: 2 }}><CheckIcon width={14} height={14} /></span>
                  <span><strong style={{ color: "#f0fdf4" }}>{f.label}:</strong> <span style={{ color: "#c9e8d3" }}>{f.reason}</span></span>
                </li>
              ))}
            </ul>
          )}
        </div>

        <div className="card-amber">
          <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 12, fontWeight: 700, color: "#fcd34d" }}>
            <WarnIcon width={17} height={17} />
            <span>Limitations & Red Flags ({sb.red_flags.length + sb.limitations.length})</span>
          </div>
          <ul style={{ listStyle: "none", padding: 0, margin: 0, display: "grid", gap: 9 }}>
            {sb.red_flags.map((f: Flag) => (
              <li key={f.id} style={{ display: "flex", gap: 8, fontSize: 13, lineHeight: 1.45 }}>
                <span style={{ color: "var(--red)", flexShrink: 0, marginTop: 2 }}><WarnIcon width={14} height={14} /></span>
                <span><strong style={{ color: "#fef2f2" }}>{f.label}:</strong> <span style={{ color: "#f5d0d0" }}>{f.reason}</span></span>
              </li>
            ))}
            {sb.limitations.map((l: string, i: number) => (
              <li key={i} style={{ display: "flex", gap: 8, fontSize: 13, lineHeight: 1.45 }}>
                <span style={{ color: "var(--amber)", flexShrink: 0, marginTop: 2 }}><WarnIcon width={14} height={14} /></span>
                <span style={{ color: "#e9dec2" }}>{l}</span>
              </li>
            ))}
          </ul>
        </div>
      </div>

      <small style={{ color: "var(--text-muted)", fontSize: 12 }}>
        Flag rules v{sb.rules_version}. Counts are computed deterministically on the server from structured evidence, not model opinions.
      </small>
    </section>
  );
}
