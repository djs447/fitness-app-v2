import { useEffect, useRef } from "react";

/**
 * Calls `loadMore` when the returned element scrolls near the viewport, so a
 * list extends itself as the viewer nears its end (FR-FEED-004). Browsers
 * without IntersectionObserver keep the visible "Load more" button.
 */
export function useLoadMoreOnScroll(loadMore: () => void, isEnabled: boolean) {
  const sentinel = useRef<HTMLDivElement>(null);
  const latestLoadMore = useRef(loadMore);

  useEffect(() => {
    latestLoadMore.current = loadMore;
  });

  useEffect(() => {
    const element = sentinel.current;
    if (!element || !isEnabled || !("IntersectionObserver" in window)) return;
    const observer = new IntersectionObserver(
      (entries) => {
        if (entries.some((entry) => entry.isIntersecting))
          latestLoadMore.current();
      },
      // Start loading a screen early, so the viewer rarely waits.
      { rootMargin: "100% 0px" },
    );
    observer.observe(element);
    return () => {
      observer.disconnect();
    };
  }, [isEnabled]);

  return sentinel;
}
