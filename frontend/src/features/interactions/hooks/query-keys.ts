/** Query keys for Likes and Comments. */
export const interactionQueryKeys = {
  likers: (workoutId: number) => ["interactions", "likers", workoutId] as const,
  /** Every Comment list of one Workout: invalidate it after adding or deleting one. */
  comments: (workoutId: number) =>
    ["interactions", "comments", workoutId] as const,
  allComments: (workoutId: number) =>
    ["interactions", "comments", workoutId, "all"] as const,
  latestComments: (workoutId: number) =>
    ["interactions", "comments", workoutId, "latest"] as const,
};
