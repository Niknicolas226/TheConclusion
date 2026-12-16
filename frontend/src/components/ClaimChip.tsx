import { useState } from "react";
import type { Claim } from "../lib/api";

export function ClaimChip({ claim }: { claim: Claim }) {
  const [open, setOpen] = useState(false);
  const partial = claim.verified && claim.entailment === "partial";
  const label =
    claim.downgrade_reason === "quote_does_not_support"
      ? "quote unsupported"
      : claim.verified
        ? partial
          ? "partly supported"
          : "verified"
        : claim.downgrade_reason
          ? "source rejected"
          : "assumption";
  const cls = claim.verified
    ? partial
      ? "pill pill-amber"
      : "pill pill-green"
    : claim.downgrade_reason
      ? "pill pill-red"
      : "pill pill-muted";

  return (
    <li className="claim-item" style={{ listStyle: "none" }}>
      <div style={{ display: "flex", alignItems: "flex-start", gap: 10, flexWrap: "wrap" }}>
        <span
          className={cls}
          onClick={() => claim.verified && setOpen(!open)}
          style={{ cursor: claim.verified ? "pointer" : "default", flexShrink: 0 }}
        >
          {label}
        </span>
        <span style={{ color: "#e6e4f2", flex: 1, minWidth: 180 }}>{claim.text}</span>
      </div>
      {open && claim.verified && (
        <blockquote className="claim-quote">
          "{claim.quote}" —{" "}
          <a href={claim.source_url ?? "#"} target="_blank" rel="noreferrer">
            {claim.source_url}
          </a>
        </blockquote>
      )}
    </li>
  );
}
