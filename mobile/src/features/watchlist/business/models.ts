export type AssetType = 'stock' | 'crypto';

export type Asset = {
  assetType: AssetType;
  providerId: string;
  symbol: string;
  name: string;
};

export type WatchlistSummary = { id: number; name: string; itemCount: number };

/** What the daily change is measured against. */
export type ComparedWith = { kind: 'previousClose'; date: string } | { kind: 'dayEarlier' };

export type WatchlistItem = Asset & {
  id: number;
  price: number | null;
  currency: string | null;
  pricedAt: Date | null;
  changePercent: number | null;
  comparedWith: ComparedWith | null;
  /** Why something above is missing, or null when the item is complete. */
  problem: string | null;
};

export type WatchlistDetail = { id: number; name: string; items: WatchlistItem[] };

export type FoundAsset = Asset & { exchange: string | null; marketCapRank: number | null };

export type SearchOutcome = {
  results: FoundAsset[];
  /** One message per provider that failed. With these, no results does not mean no matches. */
  failures: string[];
};
