interface Props { groups: number; b: number }

/** groups × (x + b) drawn as rows: one long x bar plus b unit squares per group. */
export default function BlocksVisual({ groups, b }: Props) {
  const unit = 22, gap = 4, bar = 110, rowH = 30, pad = 8;
  const width = pad * 2 + bar + 10 + b * (unit + gap);
  const height = pad * 2 + groups * rowH;
  return (
    <figure>
      <svg viewBox={`0 0 ${width} ${height}`} width="100%" style={{ maxWidth: width * 1.4 }} role="img"
        aria-label={`${groups} groups, each one x and ${b} units`}>
        {Array.from({ length: groups }, (_, g) => {
          const y = pad + g * rowH;
          return (
            <g key={g}>
              <rect x={pad} y={y} width={bar} height={unit} rx={4} fill="#e0e7ff" stroke="#4f46e5" />
              <text x={pad + bar / 2} y={y + unit / 2 + 5} textAnchor="middle" fontSize="14" fontStyle="italic" fill="#3730a3">x</text>
              {Array.from({ length: b }, (_, u) => (
                <rect key={u} x={pad + bar + 10 + u * (unit + gap)} y={y} width={unit} height={unit} rx={3} fill="#fef3c7" stroke="#d97706" />
              ))}
            </g>
          );
        })}
      </svg>
      <figcaption className="mt-2 text-sm text-slate-700">
        {groups} × x + {groups} × {b} = <span className="font-semibold">{groups}x + {groups * b}</span>
        <span className="block text-xs text-slate-500">Every group has an x and {b} units, so both get multiplied by {groups}.</span>
      </figcaption>
    </figure>
  );
}
