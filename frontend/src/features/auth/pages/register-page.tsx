import { Link } from "react-router";

import {
  Card,
  CardContent,
  CardFooter,
  CardHeader,
} from "@/components/ui/card";

/** Public Register page. A placeholder until sign-up is built (FR-AUTH-001). */
export function RegisterPage() {
  return (
    <Card className="w-full max-w-sm shadow-lg">
      <CardHeader>
        <h1 className="text-2xl font-semibold tracking-tight">
          Create an account
        </h1>
      </CardHeader>
      <CardContent>
        <p className="text-muted-foreground">Registration is coming soon.</p>
      </CardContent>
      <CardFooter>
        <Link
          to="/sign-in"
          className="text-sm font-medium text-primary underline underline-offset-4"
        >
          Back to sign in
        </Link>
      </CardFooter>
    </Card>
  );
}
