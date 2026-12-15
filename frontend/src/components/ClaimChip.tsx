import { useState } from "react";
import type { Claim } from "../lib/api";

export function ClaimChip({ claim }: { claim: Claim }) {
  const [open, setOpen] = useState(false);
  const partial = claim.verified && claim.entailment === "partial";
  const label = claim.downgrade_reason === "quote_does_not_support"
    ? "quote does not support"
    : claim.verified ? (partial ? "partly supported" : "verified") : claim.downgrade_reason ? "source rejected" : "assumption";
  const color = claim.verified ? (partial ? "#8a6d00" : "#1a7f37") : claim.downgrade_reason ? "#b35900" : "#6b7280";
  return (
    <li style={{ marginBottom: 8 }}>
      <span
        onClick={() => claim.verified && setOpen(!open)}
        style={{ background: color, color: "white", borderRadius: 10, padding: "1px 8px", fontSize: 12, cursor: claim.verified ? "pointer" : "default" }}
      >
        {label}
      </span>{" "}
      {claim.text}
      {open && claim.verified && (
        <blockquote style={{ margin: "6px 0 0 12px", fontSize: 13 }}>
          "{claim.quote}" - <a href={claim.source_url ?? "#"} target="_blank" rel="noreferrer">{claim.source_url}</a>
        </blockquote>
      )}
    </li>
  );
}
