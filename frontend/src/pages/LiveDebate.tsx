import { useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { cancelDebate, eventsUrl, getMessages, getStatus } from "../lib/api";
import { usePolling } from "../lib/polling";
import { ClaimChip } from "../components/ClaimChip";

const AGENTS = ["supporter", "opposer", "neutral", "judge", "voter", "tester"];
const FINISHED = ["completed", "failed", "cancelled", "out_of_scope"];

export default function LiveDebate() {
  const { id = "" } = useParams();
  const nav = useNavigate();
  const [tick, setTick] = useState(0);

  // Server-sent events give instant updates. If the connection fails, polling keeps working.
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
    4000,
    tick,
  );

  useEffect(() => {
    if (data?.status.status === "completed") nav(`/report/${id}`);
  }, [data, id, nav]);

  if (error && !data) return <pre style={{ color: "crimson" }}>{error}</pre>;
  if (!data) return <p>Loading...</p>;
  const { status, messages } = data;

  return (
    <div style={{ maxWidth: 900, margin: "2rem auto" }}>
      <h2>Live debate - {status.status}</h2>
      {status.status === "out_of_scope" && (
        <p>This tool evaluates software and developer-tool ideas. {status.error}</p>
      )}
      {status.status === "needs_clarification" && <p>This debate is waiting for answers to its clarifying questions.</p>}
      {status.error && status.status === "failed" && <p style={{ color: "crimson" }}>Failed: {status.error}</p>}
      {!FINISHED.includes(status.status) && <button onClick={() => cancelDebate(id)}>Cancel</button>}
      <div style={{ display: "flex", gap: 8, margin: "12px 0", flexWrap: "wrap" }}>
        {AGENTS.map((a) => {
          const done = messages.some((m) => m.role === a);
          const active = status.step?.role === a && !done;
          return (
            <span key={a} style={{ padding: "4px 10px", borderRadius: 12, background: done ? "#d1fadf" : active ? "#fef3c7" : "#eee" }}>
              {a}
            </span>
          );
        })}
      </div>
      {messages.map((m) => (
        <section key={m.id} style={{ border: "1px solid #ddd", borderRadius: 8, padding: 12, marginBottom: 10 }}>
          <strong>{m.role.toUpperCase()}</strong> {m.round ? `(round ${m.round})` : ""}{" "}
          <small>{m.provider}/{m.model}</small>
          {m.content.claims ? (
            <ul style={{ listStyle: "none", padding: 0 }}>
              {m.content.claims.map((c: any) => <ClaimChip key={c.id} claim={c} />)}
            </ul>
          ) : (
            <pre style={{ whiteSpace: "pre-wrap", fontSize: 13 }}>{JSON.stringify(m.content, null, 2)}</pre>
          )}
        </section>
      ))}
    </div>
  );
}
