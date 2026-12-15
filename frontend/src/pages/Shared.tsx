import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { getShared } from "../lib/api";
import { ReportView } from "../components/ReportView";

export default function Shared() {
  const { token = "" } = useParams();
  const [r, setR] = useState<any>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => { getShared(token).then(setR).catch(() => setError("This shared report does not exist or was revoked.")); }, [token]);
  if (error) return <p>{error}</p>;
  if (!r) return <p>Loading...</p>;
  return (
    <div style={{ maxWidth: 900, margin: "2rem auto" }}>
      <ReportView r={r} />
      <p><small>Made with TheConclusion. <Link to="/">Test your own idea</Link></small></p>
    </div>
  );
}
