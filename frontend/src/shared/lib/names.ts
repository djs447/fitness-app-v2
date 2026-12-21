/** The name others see for a User: their display name, or their Username if they set none. */
export function nameOf(user: NamedUser) {
  return user.display_name || user.username;
}

interface NamedUser {
  username: string;
  display_name: string;
}
