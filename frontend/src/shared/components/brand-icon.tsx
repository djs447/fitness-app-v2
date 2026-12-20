import type { IconDefinition } from "@fortawesome/free-brands-svg-icons";

/**
 * Draws a Font Awesome icon as a plain inline SVG. The icon packages carry the
 * path data; this skips Font Awesome's runtime renderer and its injected CSS,
 * which would weigh far more than the few icons we show.
 */
export function BrandIcon({ icon, className }: BrandIconProps) {
  const [width, height, , , path] = icon.icon;
  return (
    <svg
      aria-hidden="true"
      focusable="false"
      viewBox={`0 0 ${String(width)} ${String(height)}`}
      className={className}
      fill="currentColor"
    >
      {(Array.isArray(path) ? path : [path]).map((d) => (
        <path key={d} d={d} />
      ))}
    </svg>
  );
}

interface BrandIconProps {
  icon: IconDefinition;
  className?: string;
}
