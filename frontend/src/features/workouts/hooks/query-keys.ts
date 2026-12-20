/** Query keys for Workout data. Invalidating `all` refreshes every Workout view. */
export const workoutQueryKeys = {
  all: ["workouts"] as const,
  activityTypes: ["workouts", "activity-types"] as const,
  /** Every paged list: invalidate it after a save or delete. */
  lists: ["workouts", "list"] as const,
  feed: ["workouts", "list", "feed"] as const,
  mine: ["workouts", "list", "mine"] as const,
  detail: (id: number) => ["workouts", "detail", id] as const,
};
