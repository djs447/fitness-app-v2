import type { ReactNode } from "react";

/** Page frame with the page's single top-level heading, responsive from phone to desktop. */
export function PageShell({ title, children }: PageShellProps) {
  return (
    <main className="mx-auto flex w-full max-w-3xl flex-col gap-4 px-4 py-8 sm:px-6">
      <h1 className="text-2xl font-semibold tracking-tight">{title}</h1>
      {children}
    </main>
  );
}

interface PageShellProps {
  title: string;
  children?: ReactNode;
}
