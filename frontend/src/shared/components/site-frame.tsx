import type { ReactNode } from "react";

import { cn } from "@/shared/lib/utils";

import { SiteFooter } from "./site-footer";

/**
 * Every page's frame: a skip link, the given header, the page, and the footer.
 * The footer sits at the bottom of the window on short pages and after the
 * content on long ones.
 */
export function SiteFrame({ header, children, mainClassName }: SiteFrameProps) {
  return (
    <div className="flex min-h-svh flex-col">
      <a
        href="#main"
        className="sr-only z-50 rounded-md bg-background px-4 py-2 text-foreground focus:not-sr-only focus:fixed focus:top-2 focus:left-2"
      >
        Skip to main content
      </a>
      {header}
      <main
        id="main"
        tabIndex={-1}
        className={cn("flex flex-1 flex-col outline-none", mainClassName)}
      >
        {children}
      </main>
      <SiteFooter />
    </div>
  );
}

interface SiteFrameProps {
  header: ReactNode;
  children: ReactNode;
  mainClassName?: string;
}
