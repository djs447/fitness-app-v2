import { Outlet } from "react-router";

import { SiteFrame } from "@/shared/components/site-frame";

import { Backdrop } from "./backdrop";
import { PublicHeader } from "./public-header";

/** Frame for the pages a visitor can open: the plain header over the backdrop graphic. */
export function PublicLayout() {
  return (
    <SiteFrame header={<PublicHeader />} mainClassName="relative isolate">
      <Backdrop className="absolute inset-0 -z-10 size-full" />
      <div className="flex flex-1 items-center justify-center px-4 py-12">
        <Outlet />
      </div>
    </SiteFrame>
  );
}
