/** Query keys for Workout data. Invalidating `all` refreshes every Workout view. */
export const workoutQueryKeys = {
  all: ["workouts"] as const,
  activityTypes: ["workouts", "activity-types"] as const,
  mine: ["workouts", "mine"] as const,
  detail: (id: number) => ["workouts", "detail", id] as const,
};
