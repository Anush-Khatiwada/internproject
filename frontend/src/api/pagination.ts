import type { Paginated } from "./schemas/common";
export function flattenPages<T>(pages: readonly Paginated<T>[]): T[] {
  return pages.flatMap((page) => page.results);
}
