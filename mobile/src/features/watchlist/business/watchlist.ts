import type { Asset, WatchlistItem } from './models';

/** Identifies an asset. Symbols do not: ETH is a coin and a stock. */
export function assetKey(asset: Asset): string {
  return `${asset.assetType}:${asset.providerId}`;
}

/** Highest daily change first. Items without one go last: unknown is not zero. */
export function sortByDailyChange(items: WatchlistItem[]): WatchlistItem[] {
  return [...items].sort(
    (a, b) => (b.changePercent ?? -Infinity) - (a.changePercent ?? -Infinity) || 0,
  );
}

/** Takes the entry at `from` out and puts it back at `to`; the entries between shift by one. */
export function moveItem<T>(list: T[], from: number, to: number): T[] {
  const moved = list.filter((_, index) => index !== from);
  moved.splice(to, 0, list[from]);
  return moved;
}

/** Items in the order of `ids`. */
export function inOrder(items: WatchlistItem[], ids: number[]): WatchlistItem[] {
  return ids.flatMap((id) => items.find((item) => item.id === id) ?? []);
}

/** Each different problem once, with the symbols it affects. */
export function summarizeProblems(items: WatchlistItem[]): string[] {
  const symbolsByProblem = new Map<string, string[]>();
  for (const { problem, symbol } of items) {
    if (problem) {
      symbolsByProblem.set(problem, [...(symbolsByProblem.get(problem) ?? []), symbol]);
    }
  }
  return [...symbolsByProblem].map(([problem, symbols]) => `${problem} (${symbols.join(', ')})`);
}
