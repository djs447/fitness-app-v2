import { describe, expect, it } from "vitest";

import {
  elevationUnitFor,
  formatDistance,
  formatDuration,
  formatElevation,
  formatMetric,
  formatPace,
  formatSpeed,
  fromMetres,
  fromSeconds,
  toMetres,
  toSeconds,
} from "./units";

describe("Length conversion", () => {
  it("turns every entry unit into metres and back", () => {
    expect(toMetres(5, "km")).toBe(5000);
    expect(toMetres(1, "mi")).toBeCloseTo(1609.344);
    expect(toMetres(100, "yd")).toBeCloseTo(91.44);
    expect(toMetres(400, "m")).toBe(400);
    expect(fromMetres(1609.344, "mi")).toBeCloseTo(1);
  });

  it("enters elevation in metres or feet, by unit system", () => {
    expect(elevationUnitFor("metric")).toBe("m");
    expect(elevationUnitFor("imperial")).toBe("ft");
    expect(toMetres(1000, "ft")).toBeCloseTo(304.8);
  });
});

describe("Duration", () => {
  it("splits seconds into hours, minutes and seconds and joins them again", () => {
    expect(fromSeconds(3723)).toEqual({ hours: 1, minutes: 2, seconds: 3 });
    expect(toSeconds({ hours: 1, minutes: 2, seconds: 3 })).toBe(3723);
  });

  it("shows hours only when there are some", () => {
    expect(formatDuration(3723)).toBe("1:02:03");
    expect(formatDuration(305)).toBe("5:05");
  });
});

describe("Distance display", () => {
  it("shows kilometres and miles to two decimals", () => {
    expect(formatDistance(10000, "km")).toBe("10.00 km");
    expect(formatDistance(16093.44, "mi")).toBe("10.00 mi");
  });

  it("shows metres and yards as whole numbers", () => {
    expect(formatDistance(2743.2, "m")).toBe("2,743 m");
    expect(formatDistance(2743.2, "yd")).toBe("3,000 yd");
  });

  it("shows elevation in the unit system's unit", () => {
    expect(formatElevation(120.4, "metric")).toBe("120 m");
    expect(formatElevation(120.4, "imperial")).toBe("395 ft");
  });
});

describe("Pace and speed display", () => {
  it("quotes pace per one unit for a Run", () => {
    expect(formatPace(1500, 5000, "km", 1)).toBe("5:00 /km");
  });

  it("quotes pace per 100 units for a Swim", () => {
    expect(formatPace(1800, 2000, "m", 100)).toBe("1:30 /100 m");
  });

  it("quotes speed per hour", () => {
    expect(formatSpeed(3600, 30000, "km")).toBe("30.0 km/h");
    expect(formatSpeed(3600, 16093.44, "mi")).toBe("10.0 mph");
  });
});

describe("formatMetric", () => {
  const run = {
    lengthUnit: "km",
    units: "metric",
    cadenceUnit: "spm",
    speedDisplay: "pace",
    paceDistance: 1,
  } as const;

  it("shows cadence in the Activity Type's unit", () => {
    expect(formatMetric("cadence", 168.4, run)).toBe("168 spm");
  });

  it("shows best speed as pace when the Activity Type shows pace", () => {
    // 4 m/s is 250 s per km.
    expect(formatMetric("speed", 4, run)).toBe("4:10 /km");
  });

  it("shows best speed per hour when the Activity Type shows speed", () => {
    expect(
      formatMetric("speed", 10, {
        ...run,
        speedDisplay: "speed",
      }),
    ).toBe("36.0 km/h");
  });
});
