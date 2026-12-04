export function Indicator({
  label,
  value,
  suffix = "",
}: {
  label: string;
  value: number | null;
  suffix?: string;
}) {
  return (
    <div className="indicator">
      <span>{label}</span>
      <b>{value === null ? "—" : value + suffix}</b>
    </div>
  );
}
export function ScoreChart({
  trend,
}: {
  trend: { date: string; score: number }[];
}) {
  if (!trend.length)
    return (
      <p className="emptyhint">
        Complete an interview to see how your scores change over time.
      </p>
    );
  const data = trend.slice(-20),
    width = 600,
    height = 145;
  const coords = data.map((r, i) => [
    40 + (i * (width - 65)) / Math.max(data.length - 1, 1),
    12 + ((100 - r.score) * (height - 38)) / 100,
  ]);
  return (
    <>
      <svg
        className="scorechart"
        viewBox={`0 0 ${width} ${height}`}
        role="img"
        aria-label="Interview scores on a 0 to 100 scale"
      >
        {[0, 50, 100].map((y) => (
          <g key={y}>
            <text
              x="2"
              y={16 + ((100 - y) * (height - 38)) / 100}
              fontSize="10"
            >
              {y}
            </text>
            <line
              x1="30"
              x2="590"
              y1={12 + ((100 - y) * (height - 38)) / 100}
              y2={12 + ((100 - y) * (height - 38)) / 100}
              stroke="#d8dce8"
            />
          </g>
        ))}
        <polyline
          fill="none"
          stroke="#6358bd"
          strokeWidth="3"
          points={coords.map((p) => p.join(",")).join(" ")}
        />
        {coords.map(([x, y], i) => (
          <circle key={i} cx={x} cy={y} r={3} fill="#51499d">
            <title>
              {`${new Date(data[i].date).toLocaleDateString()} · ${data[i].score}/100`}
            </title>
          </circle>
        ))}
      </svg>
      <details>
        <summary>View chart data</summary>
        <ul>
          {data.map((r, i) => (
            <li key={i}>
              {new Date(r.date).toLocaleDateString()} · {r.score}/100
            </li>
          ))}
        </ul>
      </details>
    </>
  );
}
