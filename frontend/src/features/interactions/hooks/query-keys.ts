/** Query keys for Likes, Comments and Notifications. */
export const interactionQueryKeys = {
  likers: (workoutId: number) => ["interactions", "likers", workoutId] as const,
  /** Every Comment list of one Workout: invalidate it after adding or deleting one. */
  comments: (workoutId: number) =>
    ["interactions", "comments", workoutId] as const,
  allComments: (workoutId: number) =>
    ["interactions", "comments", workoutId, "all"] as const,
  latestComments: (workoutId: number) =>
    ["interactions", "comments", workoutId, "latest"] as const,
  notificationList: ["interactions", "notifications", "list"] as const,
  unreadNotificationCount: [
    "interactions",
    "notifications",
    "unread-count",
  ] as const,
};
