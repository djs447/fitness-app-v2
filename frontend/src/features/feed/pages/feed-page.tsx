import { PageShell } from "@/shared/components/page-shell";

/** The Feed, where a signed-in User lands. Placeholder until the Feed is built (FR-FEED-002). */
export function FeedPage() {
  return (
    <PageShell title="Feed">
      <p className="text-muted-foreground">
        Workouts from the people you follow will appear here.
      </p>
    </PageShell>
  );
}
