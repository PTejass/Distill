"use client";

const GENRE_AXES = [
  { key: "general", label: "General" },
  { key: "contradictory", label: "Contradictory" },
  { key: "philosophical", label: "Philosophical" },
  { key: "fictional", label: "Fictional" },
  { key: "biographical", label: "Biographical" },
] as const;

const TIER_LETTERS = ["—", "E", "D", "C", "B", "A"] as const;

function countToTier(count: number): number {
  if (count <= 0) return 0;
  return Math.min(5, Math.ceil(count / 3));
}

function polarToCartesian(cx: number, cy: number, radius: number, angleDeg: number) {
  const rad = (angleDeg * Math.PI) / 180;
  return {
    x: cx + radius * Math.cos(rad),
    y: cy + radius * Math.sin(rad),
  };
}

interface GenreRadarChartProps {
  counts: Record<string, number>;
  total: number;
}

export function GenreRadarChart({ counts, total }: GenreRadarChartProps) {
  const cx = 180;
  const cy = 180;
  const outerRingRadius = 152;
  const chartRadius = 92;
  const labelRadius = 124;

  const points = GENRE_AXES.map((axis, idx) => {
    const angle = -90 + idx * 72;
    const count = counts[axis.key] ?? 0;
    const tier = countToTier(count);
    const r = (tier / 5) * chartRadius;
    const vertex = polarToCartesian(cx, cy, r, angle);
    const spokeEnd = polarToCartesian(cx, cy, chartRadius, angle);
    const labelPos = polarToCartesian(cx, cy, labelRadius, angle);
    return {
      ...axis,
      angle,
      count,
      tier,
      rank: TIER_LETTERS[tier],
      vertex,
      spokeEnd,
      labelPos,
    };
  });

  const polygonPoints = points.map((p) => `${p.vertex.x.toFixed(1)},${p.vertex.y.toFixed(1)}`).join(" ");

  const ariaSummary = points.map((p) => `${p.label}: ${p.count} (${p.rank})`).join(", ");

  return (
    <div id="genre-radar-card" className="rounded-md border border-border bg-card p-5">
      <div className="mb-3 flex flex-wrap items-baseline justify-between gap-2">
        <div>
          <h2 className="font-display text-lg font-medium text-foreground">Genre radar</h2>
          <p className="text-xs text-muted-foreground">
            Updates automatically across your {total} {total === 1 ? "analysis" : "analyses"} (E:
            1–3, D: 4–6, C: 7–9, B: 10–12, A: 13+ runs).
          </p>
        </div>
      </div>

      <div className="flex flex-col items-center gap-6 sm:flex-row sm:items-center sm:justify-between">
        <svg
          id="genre-radar-svg"
          viewBox="0 0 360 360"
          role="img"
          aria-label={`Pentagonal genre stats: ${ariaSummary}`}
          className="h-64 w-64 shrink-0 sm:h-72 sm:w-72"
        >
          {/* Outer graduated Stand-style ring */}
          <circle
            cx={cx}
            cy={cy}
            r={outerRingRadius}
            fill="none"
            stroke="var(--border)"
            strokeWidth={6}
            strokeDasharray="2 3"
          />
          <circle
            cx={cx}
            cy={cy}
            r={outerRingRadius - 5}
            fill="none"
            stroke="var(--border)"
            strokeWidth={1}
          />
          <circle
            cx={cx}
            cy={cy}
            r={chartRadius}
            fill="none"
            stroke="var(--border)"
            strokeWidth={1.25}
          />

          {/* 5 radial spokes + E/D/C/B/A tick dots */}
          {points.map((p) => (
            <g key={p.key}>
              <line
                x1={cx}
                y1={cy}
                x2={p.spokeEnd.x}
                y2={p.spokeEnd.y}
                stroke="var(--border)"
                strokeWidth={1}
              />
              {[1, 2, 3, 4, 5].map((step) => {
                const dot = polarToCartesian(cx, cy, (step / 5) * chartRadius, p.angle);
                return (
                  <circle
                    key={step}
                    cx={dot.x}
                    cy={dot.y}
                    r={2}
                    fill="var(--muted-foreground)"
                    opacity={0.55}
                  />
                );
              })}
            </g>
          ))}

          {/* Tier letters on vertical top spoke */}
          {["E", "D", "C", "B", "A"].map((letter, idx) => {
            const step = idx + 1;
            const pos = polarToCartesian(cx, cy, (step / 5) * chartRadius, -90);
            return (
              <text
                key={letter}
                x={pos.x + 7}
                y={pos.y + 3}
                fontSize="9"
                fontFamily="var(--font-mono)"
                fill="var(--muted-foreground)"
              >
                {letter}
              </text>
            );
          })}

          {/* Filled genre polygon */}
          {total > 0 && (
            <polygon
              points={polygonPoints}
              fill="var(--primary)"
              fillOpacity={0.28}
              stroke="var(--primary)"
              strokeWidth={2}
              strokeLinejoin="round"
            />
          )}

          {/* Vertex dots */}
          {points.map((p) =>
            p.tier > 0 ? (
              <circle
                key={`${p.key}-dot`}
                cx={p.vertex.x}
                cy={p.vertex.y}
                r={3.5}
                fill="var(--primary)"
              />
            ) : null
          )}

          {/* Outer genre labels + rank letters */}
          {points.map((p) => (
            <g key={`${p.key}-label`}>
              <text
                x={p.labelPos.x}
                y={p.labelPos.y - 4}
                textAnchor="middle"
                fontSize="11"
                fontWeight="600"
                fontFamily="var(--font-sans)"
                fill="var(--foreground)"
              >
                {p.label}
              </text>
              <text
                x={p.labelPos.x}
                y={p.labelPos.y + 12}
                textAnchor="middle"
                fontSize="13"
                fontWeight="700"
                fontFamily="var(--font-mono)"
                fill={p.tier > 0 ? "var(--primary)" : "var(--muted-foreground)"}
              >
                {p.rank}
              </text>
            </g>
          ))}
        </svg>

        <dl className="grid w-full flex-1 grid-cols-1 gap-2 text-sm">
          {points.map((p) => (
            <div
              key={p.key}
              className="flex items-center justify-between rounded-md border border-border bg-background px-3 py-2"
            >
              <dt className="font-medium text-foreground">{p.label}</dt>
              <dd className="flex items-center gap-2 font-mono text-xs tabular-nums">
                <span className="text-muted-foreground">
                  {p.count} {p.count === 1 ? "run" : "runs"}
                </span>
                <span
                  className={`inline-flex h-5 w-5 items-center justify-center rounded-full border font-bold ${
                    p.tier > 0
                      ? "border-primary/40 bg-primary/10 text-primary"
                      : "border-border text-muted-foreground"
                  }`}
                >
                  {p.rank}
                </span>
              </dd>
            </div>
          ))}
        </dl>
      </div>
    </div>
  );
}
