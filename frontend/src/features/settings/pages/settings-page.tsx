import { PageShell } from "@/shared/components/page-shell";

import { ApproveFollowersSetting } from "../components/approve-followers-setting";
import { BlockedUsersList } from "../components/blocked-users-list";

/** Settings: who may follow the User, and whom they have blocked. */
export function SettingsPage() {
  return (
    <PageShell title="Settings">
      <section
        aria-labelledby="followers-heading"
        className="flex flex-col gap-3"
      >
        <h2 id="followers-heading" className="text-lg font-semibold">
          Followers
        </h2>
        <ApproveFollowersSetting />
      </section>
      <section
        aria-labelledby="blocked-heading"
        className="flex flex-col gap-3"
      >
        <h2 id="blocked-heading" className="text-lg font-semibold">
          Blocked Users
        </h2>
        <BlockedUsersList />
      </section>
    </PageShell>
  );
}
