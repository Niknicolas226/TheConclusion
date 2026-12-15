import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { getDashboard } from "../lib/api";
import { listDebates } from "../lib/store";

// Counts across the debates this browser started. The server only counts debates whose token matches.
export default function Dashboard() {
  const mine = listDebates();
  const [agg, setAgg] = useState<any>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => {
    if (!mine.length) return;
    getDashboard(mine.map(({ id, token }) => ({ id, token }))).then(setAgg).catch((e) => setError(String(e)));
  }, []);
  return (
    <div style={{ maxWidth: 900, margin: "2rem auto" }}>
      <p><Link to="/">New idea</Link></p>
      <h2>Your ideas</h2>
      {!mine.length && <p>Nothing here yet. Debates you start in this browser appear here.</p>}
      {error && <pre style={{ color: "crimson" }}>{error}</pre>}
      {agg && agg.ideas > 0 && (
        <section>
          <p>
            <b>{agg.ideas}</b> finished ideas | claims verified <b>{agg.verified_pct ?? "n/a"}%</b> | average red flags <b>{agg.avg_red_flags}</b>,
            green flags <b>{agg.avg_green_flags}</b>, limitations <b>{agg.avg_limitations}</b>
          </p>
          <p>Verdicts: {Object.entries<number>(agg.verdicts).map(([k, n]) => `${k.replace(/_/g, " ")} ${n}`).join(", ")}</p>
          <p>Most common red flags: {agg.top_red_flags.map(([k, n]: [string, number]) => `${k} (${n})`).join(", ") || "none"}</p>
          <p>Most common green flags: {agg.top_green_flags.map(([k, n]: [string, number]) => `${k} (${n})`).join(", ") || "none"}</p>
        </section>
      )}
      <ul>
        {mine.map((d) => (
          <li key={d.id}><Link to={`/report/${d.id}`}>{d.title}</Link> <small>{new Date(d.created).toLocaleString()}</small></li>
        ))}
      </ul>
    </div>
  );
}
