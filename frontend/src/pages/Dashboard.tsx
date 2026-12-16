import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { getDashboard } from "../lib/api";
import { listDebates } from "../lib/store";
import { AppShell } from "../components/AppShell";
import { ScalesIcon, SearchIcon } from "../components/Icons";

export default function Dashboard() {
  const mine = listDebates();
  const [agg, setAgg] = useState<any>(null);
  const [error, setError] = useState<string | null>(null);
  const [query, setQuery] = useState("");
  const [filter, setFilter] = useState("all");

  useEffect(() => {
    if (!mine.length) return;
    getDashboard(mine.map(({ id, token }) => ({ id, token })))
      .then(setAgg)
      .catch((e) => setError(String(e)));
  }, []);

  const filtered = mine.filter((d) =>
    d.title.toLowerCase().includes(query.trim().toLowerCase()),
  );

  return (
    <AppShell>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", gap: 14, flexWrap: "wrap", marginBottom: 20 }}>
        <div className="page-header" style={{ marginBottom: 0 }}>
          <h1 className="page-title">Debate History</h1>
          <p className="page-subtitle">Your past debates, verified evidence, and conclusions.</p>
        </div>
        <Link to="/new" className="btn btn-primary btn-sm">
          + New Debate
        </Link>
      </div>

      {/* Aggregate Metrics Strip */}
      {agg && agg.ideas > 0 && (
        <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(150px, 1fr))", gap: 12, marginBottom: 20 }}>
          <div className="card-subtle">
            <div style={{ fontSize: 22, fontWeight: 800 }}>{agg.ideas}</div>
            <div style={{ fontSize: 12, color: "var(--text-secondary)" }}>Finished debates</div>
          </div>
          <div className="card-subtle">
            <div style={{ fontSize: 22, fontWeight: 800, color: "#86efac" }}>{agg.verified_pct ?? "n/a"}%</div>
            <div style={{ fontSize: 12, color: "var(--text-secondary)" }}>Claims verified</div>
          </div>
          <div className="card-subtle">
            <div style={{ fontSize: 22, fontWeight: 800 }}>{agg.avg_green_flags}</div>
            <div style={{ fontSize: 12, color: "var(--text-secondary)" }}>Avg green flags</div>
          </div>
          <div className="card-subtle">
            <div style={{ fontSize: 22, fontWeight: 800 }}>{agg.avg_red_flags}</div>
            <div style={{ fontSize: 12, color: "var(--text-secondary)" }}>Avg red flags</div>
          </div>
        </div>
      )}

      {/* Search & Filter Row (Screen 6) */}
      <div style={{ display: "flex", gap: 12, marginBottom: 18, flexWrap: "wrap" }}>
        <div style={{ position: "relative", flex: 1, minWidth: 220 }}>
          <span style={{ position: "absolute", left: 12, top: "50%", transform: "translateY(-50%)", color: "var(--text-muted)", pointerEvents: "none" }}>
            <SearchIcon width={16} height={16} />
          </span>
          <input
            className="input"
            style={{ paddingLeft: 38 }}
            placeholder="Search debates..."
            value={query}
            onChange={(e) => setQuery(e.target.value)}
          />
        </div>
        <select className="select" style={{ width: 150 }} value={filter} onChange={(e) => setFilter(e.target.value)}>
          <option value="all">All</option>
          <option value="recent">Most Recent</option>
        </select>
      </div>

      {error && <div className="error-box" style={{ marginBottom: 16 }}>{error}</div>}

      {filtered.length === 0 ? (
        <div className="card" style={{ textAlign: "center", padding: "48px 24px" }}>
          <div style={{ color: "#a78bfa", marginBottom: 10 }}>
            <ScalesIcon width={32} height={32} />
          </div>
          <div style={{ fontWeight: 700, fontSize: 16, marginBottom: 6 }}>
            {mine.length === 0 ? "No debates yet" : "No matching debates"}
          </div>
          <p style={{ margin: "0 0 18px", color: "var(--text-secondary)", fontSize: 13 }}>
            {mine.length === 0
              ? "Start your first adversarial AI debate to see it appear here."
              : "Try a different search query."}
          </p>
          {mine.length === 0 && (
            <Link to="/new" className="btn btn-primary btn-sm">
              Start a Debate →
            </Link>
          )}
        </div>
      ) : (
        <div style={{ display: "grid", gap: 10 }}>
          {filtered.map((d) => (
            <Link key={d.id} to={`/report/${d.id}`} className="history-row">
              <span className="brand-mark" style={{ width: 38, height: 38, borderRadius: 11 }}>
                <ScalesIcon width={18} height={18} />
              </span>
              <div style={{ flex: 1, minWidth: 0 }}>
                <div style={{ fontWeight: 700, fontSize: 15, whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" }}>
                  {d.title}
                </div>
                <div style={{ fontSize: 12, color: "var(--text-muted)", marginTop: 2 }}>
                  ID: {d.id.slice(0, 8)}
                </div>
              </div>
              <span className="pill pill-purple">View Report</span>
              <span style={{ fontSize: 12, color: "var(--text-muted)", whiteSpace: "nowrap" }}>
                {new Date(d.created).toLocaleDateString(undefined, { month: "short", day: "numeric", year: "numeric" })}
              </span>
            </Link>
          ))}
        </div>
      )}
    </AppShell>
  );
}
