---
description: Performance habits for React
paths:
  - "frontend/**"
---

## Performance optimization

- Prefer fewer ad-hoc **`useState` / `useEffect`**; use reducers or feature hooks when state is shared or complex.
- The Feed and My Workouts load with **`useInfiniteQuery`**, 20 Workout Cards per page, fetching the next page as the viewer nears the end (FR-FEED-004).
- Route thumbnails use `loading="lazy"` and explicit width and height.
- Lazy-load heavy, non-critical UI such as maps and charts with **`React.lazy`** / **Suspense** when it materially helps bundle size or time to interactive.
- Reduce avoidable re-renders: **`useMemo`**, **`useCallback`**, memoized children where profiling shows benefit.
