/** Counts a noun in English, e.g. "1 Like", "3 Comments". */
export function countOf(count: number, noun: string) {
  return `${String(count)} ${noun}${count === 1 ? "" : "s"}`;
}
