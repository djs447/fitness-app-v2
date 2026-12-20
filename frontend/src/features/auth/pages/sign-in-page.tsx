import { Eye, EyeOff } from "lucide-react";
import { useId, useState, type SubmitEvent } from "react";
import { Link, Navigate, useLocation, type Location } from "react-router";

import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardFooter,
  CardHeader,
} from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";

import { useCurrentUser } from "../hooks/use-current-user";
import { SignInError, useSignIn } from "../hooks/use-sign-in";

/**
 * Public sign-in page (FR-AUTH-003). A signed-in User, including one who has
 * just signed in here, goes on to the page they first asked for, or the Feed.
 */
export function SignInPage() {
  const location = useLocation();
  const { data: currentUser, isPending } = useCurrentUser();

  if (isPending) return <p role="status">Loading…</p>;
  if (currentUser) return <Navigate to={returnPath(location.state)} replace />;
  return <SignInCard />;
}

function SignInCard() {
  const signIn = useSignIn();
  const [showPassword, setShowPassword] = useState(false);
  const errorId = useId();

  const error = signIn.error instanceof SignInError ? signIn.error : null;
  const credentialsRejected = error?.code === "invalid_credentials";

  function handleSubmit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    signIn.mutate({
      identifier: formText(form, "identifier"),
      password: formText(form, "password"),
    });
  }

  return (
    <Card className="w-full max-w-sm shadow-lg">
      <CardHeader>
        <h1 className="text-2xl font-semibold tracking-tight">Sign in</h1>
        <CardDescription>
          Welcome back. Sign in to see your Feed.
        </CardDescription>
      </CardHeader>
      <form onSubmit={handleSubmit}>
        <CardContent className="flex flex-col gap-4">
          <div role="alert" id={errorId} className="text-sm text-destructive">
            {error && errorMessage(error)}
          </div>
          <div className="flex flex-col gap-2">
            <Label htmlFor="sign-in-identifier">Username or Email</Label>
            <Input
              id="sign-in-identifier"
              name="identifier"
              autoComplete="username"
              autoCapitalize="none"
              spellCheck={false}
              required
              aria-invalid={credentialsRejected || undefined}
              aria-describedby={error ? errorId : undefined}
            />
          </div>
          <div className="flex flex-col gap-2">
            <Label htmlFor="sign-in-password">Password</Label>
            <div className="relative">
              <Input
                id="sign-in-password"
                name="password"
                type={showPassword ? "text" : "password"}
                autoComplete="current-password"
                required
                className="pr-10"
                aria-invalid={credentialsRejected || undefined}
                aria-describedby={error ? errorId : undefined}
              />
              <Button
                type="button"
                variant="ghost"
                size="icon-sm"
                aria-label="Show password"
                aria-pressed={showPassword}
                className="absolute top-1/2 right-1 -translate-y-1/2"
                onClick={() => {
                  setShowPassword((shown) => !shown);
                }}
              >
                {showPassword ? (
                  <EyeOff aria-hidden="true" />
                ) : (
                  <Eye aria-hidden="true" />
                )}
              </Button>
            </div>
          </div>
          <span
            role="link"
            aria-disabled="true"
            tabIndex={0}
            className="w-fit cursor-not-allowed rounded-sm text-sm text-muted-foreground focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none"
          >
            Forgot My Password <span>(coming soon)</span>
          </span>
        </CardContent>
        <CardFooter className="mt-6 flex flex-col gap-4">
          <Button type="submit" className="w-full" disabled={signIn.isPending}>
            {signIn.isPending ? "Signing in…" : "Sign in"}
          </Button>
          <p className="text-sm text-muted-foreground">
            New here?{" "}
            <Link
              to="/register"
              className="font-medium text-primary underline underline-offset-4"
            >
              Register
            </Link>
          </p>
        </CardFooter>
      </form>
    </Card>
  );
}

function formText(form: FormData, name: string): string {
  const value = form.get(name);
  return typeof value === "string" ? value : "";
}

function errorMessage(error: SignInError): string {
  switch (error.code) {
    case "invalid_credentials":
      return "That Username, Email or password is incorrect.";
    case "email_not_verified":
      return "Verify your Email before signing in. Use the link we sent to your inbox.";
    case "rate_limited":
      return `Too many failed attempts. Try again in ${waitText(error.retryAfterSeconds)}.`;
    case "unexpected":
      return "Sign-in failed. Try again in a moment.";
  }
}

function waitText(seconds = 15 * 60): string {
  const minutes = Math.max(1, Math.ceil(seconds / 60));
  return minutes === 1 ? "1 minute" : `${String(minutes)} minutes`;
}

/**
 * Where to go after sign-in: the page RequireSignedIn saved in the router
 * state, or the Feed. Only an in-app path is accepted.
 */
function returnPath(state: unknown): string {
  const from = (state as { from?: Partial<Location> } | null)?.from;
  const pathname = from?.pathname;
  if (
    typeof pathname !== "string" ||
    !pathname.startsWith("/") ||
    pathname.startsWith("//")
  )
    return "/";
  if (pathname === "/sign-in") return "/";
  return `${pathname}${from?.search ?? ""}${from?.hash ?? ""}`;
}
