/**
 * Where the Route map's tiles come from (OD-001, ADR-0004). Changing provider
 * means changing this one setting.
 *
 * OpenStreetMap's tile usage policy asks for visible attribution, no
 * prefetching and no bulk or offline use; the map honours each.
 */
export const MAP_TILES = {
  url: "https://tile.openstreetmap.org/{z}/{x}/{y}.png",
  attribution:
    '© <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noreferrer">OpenStreetMap</a> contributors',
  tileSize: 256,
  maxZoom: 19,
} as const;
