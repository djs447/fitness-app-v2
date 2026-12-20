import { useQuery } from "@tanstack/react-query";

import { api } from "@/api/client";
import type { components } from "@/api/schema";

import { workoutQueryKeys } from "./query-keys";

/**
 * The Activity Type definitions from the API (FR-MET-002). They change only
 * with a deploy, so one fetch serves the whole session.
 */
export function useActivityTypes() {
  return useQuery({
    queryKey: workoutQueryKeys.activityTypes,
    queryFn: fetchActivityTypes,
    staleTime: Infinity,
    select: indexByKey,
  });
}

async function fetchActivityTypes() {
  const { data, response } = await api.GET("/api/workouts/activity-types/");
  if (!data)
    throw new Error(
      `Could not load the Activity Types (HTTP ${String(response.status)}).`,
    );
  return data;
}

function indexByKey(list: ActivityType[]): ActivityTypes {
  return { list, byKey: new Map(list.map((type) => [type.key, type])) };
}

export interface ActivityTypes {
  /** In menu order. */
  list: ActivityType[];
  byKey: ReadonlyMap<string, ActivityType>;
}

export type ActivityType = components["schemas"]["ActivityType"];
