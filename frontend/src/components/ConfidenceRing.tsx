export function ConfidenceRing({
  value,
  size = 92,
  stroke = 7,
  label = "Confidence",
  color = "#a855f7",
}: {
  value: number;
  size?: number;
  stroke?: number;
  label?: string;
  color?: string;
}) {
  const pct = Math.max(0, Math.min(100, Math.round(value)));
  const r = (size - stroke) / 2;
  const c = 2 * Math.PI * r;
  const offset = c - (pct / 100) * c;

  return (
    <div className="ring-wrap" style={{ width: size, height: size }}>
      <svg width={size} height={size} style={{ transform: "rotate(-90deg)" }}>
        <circle cx={size / 2} cy={size / 2} r={r} fill="none" stroke="rgba(255,255,255,0.1)" strokeWidth={stroke} />
        <circle
          cx={size / 2}
          cy={size / 2}
          r={r}
          fill="none"
          stroke={color}
          strokeWidth={stroke}
          strokeLinecap="round"
          strokeDasharray={c}
          strokeDashoffset={offset}
          style={{ filter: `drop-shadow(0 0 8px ${color}88)`, transition: "stroke-dashoffset 0.6s ease" }}
        />
      </svg>
      <div className="ring-center">
        {label && size >= 80 && <span style={{ fontSize: 10, color: "var(--text-secondary)", lineHeight: 1.1 }}>{label}</span>}
        <span style={{ fontSize: size >= 80 ? 22 : 14, fontWeight: 800, letterSpacing: "-0.02em" }}>{pct}%</span>
      </div>
    </div>
  );
}

