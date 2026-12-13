import { useQuery } from "@tanstack/react-query";

import { api } from "@/api/client";
import type { components } from "@/api/schema";

export const currentUserQueryKey = ["accounts", "me"] as const;

/**
 * The signed-in User, or `null` for a visitor. The query cache is the only
 * copy; read it through this hook rather than storing it in state or Context.
 */
export function useCurrentUser() {
  return useQuery({ queryKey: currentUserQueryKey, queryFn: fetchCurrentUser });
}

async function fetchCurrentUser(): Promise<CurrentUser | null> {
  const { data, response } = await api.GET("/api/accounts/me/");
  // Django answers 403 to a request without a signed-in session.
  if (NOT_SIGNED_IN_STATUSES.has(response.status)) return null;
  if (!data)
    throw new Error(
      `Could not load the signed-in User (HTTP ${String(response.status)}).`,
    );
  return data;
}

const NOT_SIGNED_IN_STATUSES = new Set([401, 403]);

type CurrentUser = components["schemas"]["CurrentUser"];
