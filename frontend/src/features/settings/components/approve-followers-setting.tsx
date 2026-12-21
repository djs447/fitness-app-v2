import { useId } from "react";

import { Checkbox } from "@/components/ui/checkbox";
import { Label } from "@/components/ui/label";

import { useSettings, useUpdateSettings } from "../hooks/use-settings";

/** The Approve Followers switch, which makes new Follows wait for approval (FR-SOC-003). */
export function ApproveFollowersSetting() {
  const settings = useSettings();
  const update = useUpdateSettings();
  const descriptionId = useId();

  if (settings.isError) throw settings.error;
  if (settings.isPending) return <p role="status">Loading…</p>;
  const isOn = settings.data.approve_followers;

  return (
    <div className="flex items-start gap-3">
      <Checkbox
        id="approve-followers"
        checked={isOn}
        disabled={update.isPending}
        aria-describedby={descriptionId}
        onCheckedChange={(checked) => {
          update.mutate({ approve_followers: checked === true });
        }}
      />
      <div className="flex flex-col gap-1">
        <Label htmlFor="approve-followers">Approve Followers</Label>
        <p id={descriptionId} className="text-sm text-muted-foreground">
          {isOn
            ? "New Follows wait for you to accept them. Turning this off accepts every waiting request."
            : "Anyone can follow you at once. Turn this on to accept or decline each new Follower."}
        </p>
      </div>
    </div>
  );
}
