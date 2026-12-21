import "maplibre-gl/dist/maplibre-gl.css";

import { LngLatBounds, Map as MapLibreMap } from "maplibre-gl";
import { useEffect, useId, useRef, useState } from "react";

import { MAP_TILES } from "@/shared/config/map";

import { useRoute } from "../hooks/use-route";

/**
 * The Workout page's interactive Route map, start and finish marked
 * (FR-MET-005). Loaded lazily: MapLibre is large and only this page needs it.
 */
export function RouteMap({ workoutId, color, isHidden }: RouteMapProps) {
  const headingId = useId();
  const route = useRoute(workoutId);

  return (
    <section aria-labelledby={headingId} className="flex flex-col gap-2">
      <div className="flex items-baseline gap-2">
        <h2 id={headingId} className="text-lg font-semibold">
          Route map
        </h2>
        {isHidden && (
          <span className="text-sm text-muted-foreground">
            Hidden from others
          </span>
        )}
      </div>
      {route.isError && <p role="alert">Could not load the Route.</p>}
      {route.isPending && <p role="status">Loading the map…</p>}
      {route.data && <MapCanvas points={route.data} color={color} />}
    </section>
  );
}

function MapCanvas({ points, color }: MapCanvasProps) {
  const container = useRef<HTMLDivElement>(null);
  const [tilesFailed, setTilesFailed] = useState(false);

  useEffect(() => {
    if (!container.current) return;
    // GeoJSON and MapLibre take [longitude, latitude].
    const line = points.map(
      ([lat = 0, lon = 0]) => [lon, lat] as [number, number],
    );
    const start = line[0];
    const finish = line.at(-1);
    if (!start || !finish) return;
    const bounds = line.reduce(
      (box, point) => box.extend(point),
      new LngLatBounds(start, start),
    );
    const map = new MapLibreMap({
      container: container.current,
      style: {
        version: 8,
        sources: {
          osm: {
            type: "raster",
            tiles: [MAP_TILES.url],
            tileSize: MAP_TILES.tileSize,
            maxzoom: MAP_TILES.maxZoom,
            attribution: MAP_TILES.attribution,
          },
        },
        layers: [{ id: "osm", type: "raster", source: "osm" }],
      },
      bounds,
      fitBoundsOptions: { padding: 32 },
      maxZoom: MAP_TILES.maxZoom,
      // ADR-0004: keep OpenStreetMap's credit in view, never collapsed.
      // MapLibre 6 asks only for the tiles in view; it does no prefetching.
      attributionControl: { compact: false },
    });
    map.on("load", () => {
      map.addSource("route", {
        type: "geojson",
        data: {
          type: "FeatureCollection",
          features: [
            {
              type: "Feature",
              properties: {},
              geometry: { type: "LineString", coordinates: line },
            },
            endpoint(start, "start"),
            endpoint(finish, "finish"),
          ],
        },
      });
      map.addLayer({
        id: "route-line",
        type: "line",
        source: "route",
        filter: ["==", ["geometry-type"], "LineString"],
        paint: { "line-color": color, "line-width": 4 },
        layout: { "line-cap": "round", "line-join": "round" },
      });
      map.addLayer({
        id: "route-ends",
        type: "circle",
        source: "route",
        filter: ["==", ["geometry-type"], "Point"],
        paint: {
          "circle-radius": 7,
          "circle-color": [
            "match",
            ["get", "end"],
            "start",
            "#16a34a",
            "#dc2626",
          ],
          "circle-stroke-color": "#ffffff",
          "circle-stroke-width": 2,
        },
      });
    });
    // No SLA (ADR-0004): if tiles fail, the line still draws and we say why.
    map.on("error", () => {
      setTilesFailed(true);
    });
    return () => {
      map.remove();
    };
  }, [points, color]);

  return (
    <>
      <div
        ref={container}
        className="h-80 w-full overflow-hidden rounded-lg border bg-muted"
      />
      <p className="sr-only">
        The Route drawn on a map, from its start (green dot) to its finish (red
        dot).
      </p>
      {tilesFailed && (
        <p role="status" className="text-sm text-muted-foreground">
          Map tiles are unavailable right now.
        </p>
      )}
    </>
  );
}

function endpoint(position: [number, number], end: "start" | "finish") {
  return {
    type: "Feature" as const,
    properties: { end },
    geometry: { type: "Point" as const, coordinates: position },
  };
}

interface RouteMapProps {
  workoutId: number;
  /** The Activity Type's color, for the line. */
  color: string;
  /** Whether the owner has hidden the Route from everyone else (FR-WKT-025). */
  isHidden: boolean;
}

interface MapCanvasProps {
  points: number[][];
  color: string;
}
