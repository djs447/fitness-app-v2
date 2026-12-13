/**
 * The decorative graphic behind the public pages: contour lines like a trail
 * map, crossed by a route. Hidden from assistive technology.
 */
export function Backdrop({ className }: { className?: string }) {
  return (
    <svg
      aria-hidden="true"
      focusable="false"
      className={className}
      viewBox="0 0 1600 1000"
      preserveAspectRatio="xMidYMid slice"
    >
      <defs>
        <path
          id="backdrop-contour"
          d="M0 -100 C70 -100 120 -50 115 5 C110 60 60 95 0 90 C-65 85 -120 50 -110 -10 C-100 -70 -60 -100 0 -100 Z"
        />
      </defs>
      <rect width="1600" height="1000" className="fill-backdrop" />
      <g fill="none" className="stroke-backdrop-line" strokeWidth="1.5">
        {CONTOUR_HILLS.map(({ x, y, rings, turn }) =>
          Array.from({ length: rings }, (_, ring) => (
            <use
              key={`${String(x)}-${String(ring)}`}
              href="#backdrop-contour"
              vectorEffect="non-scaling-stroke"
              opacity={0.35 + 0.65 * (1 - ring / rings)}
              transform={`translate(${String(x)} ${String(y)}) rotate(${String(ring * turn)}) scale(${String(0.5 + ring * 0.55)})`}
            />
          )),
        )}
      </g>
      <path
        d="M-40 880 C180 820 260 700 420 690 S640 760 780 640 S940 380 1120 360 S1380 300 1460 160 S1600 40 1680 20"
        fill="none"
        className="stroke-brand-accent"
        strokeWidth="5"
        strokeLinecap="round"
        strokeDasharray="2 14"
        opacity="0.8"
      />
    </svg>
  );
}

const CONTOUR_HILLS = [
  { x: 360, y: 260, rings: 9, turn: 6 },
  { x: 1240, y: 740, rings: 10, turn: -5 },
  { x: 1450, y: 120, rings: 4, turn: 9 },
];
