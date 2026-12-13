import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useNavigate } from "react-router";

import { api } from "@/api/client";

import { currentUserQueryKey } from "./use-current-user";

/**
 * Ends the session (FR-AUTH-006), then empties the query cache so nothing of
 * this User's stays in memory, and goes to sign-in.
 */
export function useSignOut() {
  const queryClient = useQueryClient();
  const navigate = useNavigate();

  return useMutation({
    mutationFn: async () => {
      const { response } = await api.POST("/api/accounts/sign-out/");
      // 403: the session had already ended, which is what signing out wants.
      if (!response.ok && response.status !== 403)
        throw new Error(
          `Could not sign out (HTTP ${String(response.status)}).`,
        );
    },
    onSuccess: async () => {
      queryClient.removeQueries();
      queryClient.setQueryData(currentUserQueryKey, null);
      await navigate("/sign-in", { replace: true });
    },
  });
}
