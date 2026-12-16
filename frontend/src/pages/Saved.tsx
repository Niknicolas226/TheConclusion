import { Link } from "react-router-dom";
import { AppShell } from "../components/AppShell";
import { getSavedIds, listDebates } from "../lib/store";
import { BookmarkIcon, ScalesIcon } from "../components/Icons";

export default function Saved() {
  const savedSet = new Set(getSavedIds());
  const saved = listDebates().filter((d) => savedSet.has(d.id));

  return (
    <AppShell>
      <div className="page-header">
        <h1 className="page-title">Saved Debates</h1>
        <p className="page-subtitle">Bookmarked reports for quick reference.</p>
      </div>

      {saved.length === 0 ? (
        <div className="card" style={{ textAlign: "center", padding: "48px 24px" }}>
          <div style={{ color: "#a78bfa", marginBottom: 10 }}>
            <BookmarkIcon width={30} height={30} />
          </div>
          <div style={{ fontWeight: 700, fontSize: 16, marginBottom: 6 }}>No saved debates yet</div>
          <p style={{ margin: "0 0 18px", color: "var(--text-secondary)", fontSize: 13 }}>
            Click Save on any conclusion report to bookmark it here.
          </p>
          <Link to="/dashboard" className="btn btn-secondary btn-sm">
            Browse History
          </Link>
        </div>
      ) : (
        <div style={{ display: "grid", gap: 10 }}>
          {saved.map((d) => (
            <Link key={d.id} to={`/report/${d.id}`} className="history-row">
              <span className="brand-mark" style={{ width: 38, height: 38, borderRadius: 11 }}>
                <ScalesIcon width={18} height={18} />
              </span>
              <div style={{ flex: 1, minWidth: 0 }}>
                <div style={{ fontWeight: 700, fontSize: 15 }}>{d.title}</div>
                <div style={{ fontSize: 12, color: "var(--text-muted)" }}>
                  {new Date(d.created).toLocaleDateString()}
                </div>
              </div>
              <span className="pill pill-purple">Saved</span>
            </Link>
          ))}
        </div>
      )}
    </AppShell>
  );
}

