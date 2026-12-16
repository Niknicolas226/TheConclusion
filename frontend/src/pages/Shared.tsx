import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { getShared } from "../lib/api";
import { ReportView } from "../components/ReportView";
import { BrandLogo } from "../components/AppShell";

export default function Shared() {
  const { token = "" } = useParams();
  const [r, setR] = useState<any>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    getShared(token)
      .then(setR)
      .catch(() => setError("This shared report does not exist or was revoked."));
  }, [token]);

  return (
    <div style={{ minHeight: "100vh", background: "var(--bg)", padding: "24px 20px 60px" }}>
      <div style={{ maxWidth: 960, margin: "0 auto" }}>
        <header style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 28 }}>
          <Link to="/" style={{ color: "inherit" }}>
            <BrandLogo />
          </Link>
          <Link to="/new" className="btn btn-primary btn-sm">
            Test Your Own Idea →
          </Link>
        </header>

        {error && <div className="error-box">{error}</div>}
        {!error && !r && (
          <div className="card" style={{ textAlign: "center", padding: 48 }}>
            <div className="spinner" style={{ margin: "0 auto 12px" }} />
            <p style={{ margin: 0, color: "var(--text-secondary)" }}>Loading shared report...</p>
          </div>
        )}
        {r && <ReportView r={r} tab="overview" />}
      </div>
    </div>
  );
}
