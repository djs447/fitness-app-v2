import { type SubmitEvent, useId, useState } from "react";
import { useSearchParams } from "react-router";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { useLoadMoreOnScroll } from "@/features/workouts/hooks/use-load-more-on-scroll";
import { PageShell } from "@/shared/components/page-shell";

import { UserListItem } from "../components/user-list-item";
import { useUserSearch } from "../hooks/use-user-search";
import { searchSchema } from "../validation/search";

/**
 * Find People: search other Users by Username or display name and follow
 * them (FR-SOC-009). The search lives in the URL, so it can be shared.
 */
export function FindPeoplePage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const [error, setError] = useState<string | null>(null);
  const errorId = useId();
  const parsed = searchSchema.safeParse(searchParams.get("q") ?? "");
  const text = parsed.success ? parsed.data : null;

  function submit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault();
    const result = searchSchema.safeParse(
      new FormData(event.currentTarget).get("q"),
    );
    if (!result.success) {
      setError(result.error.issues[0]?.message ?? "Enter a search.");
      return;
    }
    setError(null);
    setSearchParams({ q: result.data });
  }

  return (
    <PageShell title="Find People">
      <form role="search" onSubmit={submit} className="flex gap-2">
        <Input
          type="search"
          name="q"
          aria-label="Search people"
          placeholder="Username or name"
          defaultValue={text ?? ""}
          aria-invalid={error !== null}
          aria-describedby={error ? errorId : undefined}
        />
        <Button type="submit">Search</Button>
      </form>
      {error && (
        <p id={errorId} role="alert" className="text-sm text-destructive">
          {error}
        </p>
      )}
      {text !== null && <SearchResults text={text} />}
    </PageShell>
  );
}

function SearchResults({ text }: { text: string }) {
  const search = useUserSearch(text);
  const sentinel = useLoadMoreOnScroll(() => {
    void search.fetchNextPage();
  }, search.hasNextPage && !search.isFetchingNextPage);

  if (search.isError) throw search.error;
  if (search.isPending) return <p role="status">Searching…</p>;
  const users = search.data.pages.flatMap((page) => page.results);
  if (users.length === 0) return <p>No one matches “{text}”.</p>;

  return (
    <>
      <ul className="flex flex-col gap-2">
        {users.map((user) => (
          <UserListItem key={user.id} user={user} />
        ))}
      </ul>
      {search.hasNextPage && (
        <div ref={sentinel}>
          <Button
            variant="outline"
            disabled={search.isFetchingNextPage}
            onClick={() => {
              void search.fetchNextPage();
            }}
          >
            Load more people
          </Button>
        </div>
      )}
    </>
  );
}
