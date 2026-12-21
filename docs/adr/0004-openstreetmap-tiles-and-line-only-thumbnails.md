# OpenStreetMap tiles for the Route map; thumbnails draw the line alone

Resolves OD-001.
- **The map:** the Workout page's Route map uses OpenStreetMap's own raster tiles (`https://tile.openstreetmap.org/{z}/{x}/{y}.png`) through MapLibre GL JS. It needs no API key and no account.
- **Thumbnails:** Route thumbnails on Workout Cards are drawn by our Celery worker as the Route's line alone, an SVG on a plain background, with no map tiles behind it.

## Why line-only thumbnails
The OSM Foundation's tile usage policy allows interactive maps that request only the tiles on screen. It prohibits bulk downloading, prefetching, offline use and building tile archives. It does not address rendering images from its tiles on a server, which is closest to those prohibited uses. Thumbnails therefore use no tiles.

## What the policy requires of the map
- **Attribution:** visible on the map at all times, not collapsible.
- **Referer:** an accurate one. `index.html` sets `strict-origin-when-cross-origin`, so OSM sees the site's origin but never a Workout's URL.
- **No prefetching:** MapLibre 6 requests only the tiles in view and has no prefetching. If a later version adds prefetching, it must be turned off.
- **Caching:** browsers follow OSM's cache headers. We put no caching proxy in front of the tiles.

## Cost
- **No SLA:** OSM promises no availability and may block access without notice. Commercial services are warned that access may be withdrawn. If tiles fail, the Route line still draws on a blank map with a notice.
- **Switching later:** the tile URL and attribution are one frontend setting (`src/shared/config/map.ts`). Moving to MapTiler, Stadia Maps or self-hosted Protomaps changes that setting. At that point we can also decide whether thumbnails should get a map behind them.
