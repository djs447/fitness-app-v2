import { useMutation, useQueryClient } from "@tanstack/react-query";

import { api } from "@/api/client";
import type { components } from "@/api/schema";

import { currentUserQueryKey } from "./use-current-user";

/**
 * Signs in with a Username or Email and a password (FR-AUTH-003). On success
 * the returned User goes straight into the query cache, which is what tells
 * the rest of the app the session has started.
 */
export function useSignIn() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async (credentials: SignInRequest) => {
      const { data, error } = await api.POST("/api/accounts/sign-in/", {
        body: credentials,
      });
      if (data) return data;
      if (isSignInRefusal(error))
        throw new SignInError(error.code, error.retry_after);
      throw new SignInError("unexpected");
    },
    onSuccess: (currentUser) => {
      queryClient.setQueryData(currentUserQueryKey, currentUser);
    },
  });
}

/** Why sign-in failed: a refusal code from the API, or `unexpected` for anything else. */
export class SignInError extends Error {
  readonly code: SignInErrorCode | "unexpected";
  readonly retryAfterSeconds: number | undefined;

  constructor(
    code: SignInErrorCode | "unexpected",
    retryAfterSeconds?: number,
  ) {
    super(`Sign-in refused: ${code}`);
    this.name = "SignInError";
    this.code = code;
    this.retryAfterSeconds = retryAfterSeconds;
  }
}

function isSignInRefusal(error: unknown): error is SignInRefusal {
  return (
    typeof error === "object" &&
    error !== null &&
    "code" in error &&
    typeof error.code === "string" &&
    SIGN_IN_ERROR_CODES.has(error.code)
  );
}

const SIGN_IN_ERROR_CODES: ReadonlySet<string> = new Set<SignInErrorCode>([
  "invalid_credentials",
  "email_not_verified",
  "rate_limited",
]);

type SignInRequest = components["schemas"]["SignInRequest"];
type SignInRefusal = components["schemas"]["SignInError"];
type SignInErrorCode = components["schemas"]["SignInErrorCodeEnum"];
