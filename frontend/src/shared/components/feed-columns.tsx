import type { ReactNode } from "react";

/**
 * The Feed and My Workouts layout: a central column of Workout Cards, with a
 * rail on each side held free for future content. Phones show the column only.
 */
export function FeedColumns({ title, actions, children }: FeedColumnsProps) {
  return (
    <div className="mx-auto grid w-full max-w-7xl grid-cols-1 gap-6 px-4 py-8 sm:px-6 lg:grid-cols-[minmax(0,1fr)_minmax(0,40rem)_minmax(0,1fr)]">
      <div className="hidden lg:block" />
      <div className="flex min-w-0 flex-col gap-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h1 className="text-2xl font-semibold tracking-tight">{title}</h1>
          {actions}
        </div>
        {children}
      </div>
      <div className="hidden lg:block" />
    </div>
  );
}

interface FeedColumnsProps {
  title: string;
  actions?: ReactNode;
  children: ReactNode;
}
