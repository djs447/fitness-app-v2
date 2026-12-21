/** Query keys for Follows, Blocks and other Users. */
export const socialQueryKeys = {
  all: ["social"] as const,
  user: (id: number) => ["social", "user", id] as const,
  /** Every search: update them all when a User's Follow state changes. */
  searches: ["social", "search"] as const,
  search: (text: string) => ["social", "search", text] as const,
  blocks: ["social", "blocks"] as const,
  followRequests: ["social", "follow-requests"] as const,
};
