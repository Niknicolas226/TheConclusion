// Renders report.scoreboard. Every number here was computed on the server from structured data;
// nothing on this card is a model's opinion. Counts sit next to the criteria, not instead of them.
type Flag = { id: string; label: string; reason: string };

const Stat = ({ label, value, sub }: { label: string; value: string | number; sub?: string }) => (
  <div style={{ border: "1px solid #ddd", borderRadius: 8, padding: "8px 12px", minWidth: 120 }}>
    <div style={{ fontSize: 22, fontWeight: 700 }}>{value}</div>
    <div style={{ fontSize: 12, color: "#555" }}>{label}</div>
    {sub && <div style={{ fontSize: 11, color: "#777" }}>{sub}</div>}
  </div>
);

function FlagList({ title, flags, color }: { title: string; flags: Flag[]; color: string }) {
  if (!flags.length) return null;
  return (
    <div style={{ flex: 1, minWidth: 260 }}>
      <h4 style={{ margin: "8px 0", color }}>{title} ({flags.length})</h4>
      <ul style={{ paddingLeft: 18, margin: 0 }}>
        {flags.map((f) => (
          <li key={f.id}><b>{f.label}</b>: {f.reason}</li>
        ))}
      </ul>
    </div>
  );
}

export function Scoreboard({ sb }: { sb: any }) {
  const c = sb.counts;
  return (
    <section style={{ margin: "16px 0" }}>
      <h3>Scoreboard</h3>
      <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
        <Stat label="claims verified" value={`${c.verified}/${c.claims_total}`} sub={`${c.dropped} dropped, ${c.assumptions} assumptions`} />
        <Stat label="competitors" value={c.competitors} sub={`${c.competitors_active} active, ${c.competitors_abandoned} abandoned`} />
        <Stat label="red flags" value={c.red_flags} />
        <Stat label="green flags" value={c.green_flags} />
        <Stat label="limitations" value={c.limitations} />
        <Stat label="unresolved" value={c.unresolved} />
      </div>
      <div style={{ display: "flex", gap: 16, flexWrap: "wrap" }}>
        <FlagList title="Red flags" flags={sb.red_flags} color="#b42318" />
        <FlagList title="Green flags" flags={sb.green_flags} color="#1a7f37" />
      </div>
      <h4 style={{ margin: "8px 0" }}>Limitations</h4>
      <ul style={{ paddingLeft: 18, margin: 0 }}>
        {sb.limitations.map((l: string, i: number) => <li key={i}>{l}</li>)}
      </ul>
      <small>Flag rules version {sb.rules_version}. Counts are not a grade: a strong idea in a crowded space can have several red flags.</small>
    </section>
  );
}
