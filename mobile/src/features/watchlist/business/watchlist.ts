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

export function moveBy<T>(list: T[], index: number, step: -1 | 1): T[] {
  const moved = [...list];
  [moved[index], moved[index + step]] = [moved[index + step], moved[index]];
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
