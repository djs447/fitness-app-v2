import { Outlet } from "react-router";

import { SiteFrame } from "@/shared/components/site-frame";

import { AppHeader } from "./app-header";

/** Frame for signed-in pages: the navigation header above the page. */
export function AppLayout() {
  return (
    <SiteFrame header={<AppHeader />}>
      <Outlet />
    </SiteFrame>
  );
}
