/** The geometric swan (DESIGN_SPEC §1): a 48-unit grid; body, two facets, back-bowed neck, head and bill. */
export function Logo({ size = 28, title = "Black Swan" }: { size?: number; title?: string }) {
  return (
    <svg width={size} height={size} viewBox="0 0 48 48" role="img" aria-label={title}>
      <g fill="var(--ivory)">
        <path d="M5 30 A22 22 0 0 0 41 30 Z" />
        <path d="M5 31 L11 13 L28 31 Z" opacity={0.5} />
        <path d="M9 31 L16 20 L31 31 Z" />
        <circle cx={36.2} cy={8} r={3.4} />
        <path d="M39 6.8 L44 9.6 L38.8 9.8 Z" />
      </g>
      <path d="M37 30.5 A15 15 0 0 1 34.6 8.2" fill="none" stroke="var(--ivory)" strokeWidth={3.2} />
    </svg>
  );
}
