import type { components } from '../../../data/api/generated/schema';
import type {
  ComparedWith,
  SearchOutcome,
  WatchlistDetail,
  WatchlistItem,
  WatchlistSummary,
} from '../business/models';

type Schemas = components['schemas'];

export function mapSummary(summary: Schemas['WatchlistSummary']): WatchlistSummary {
  return { id: summary.id, name: summary.name, itemCount: summary.item_count };
}

export function mapWatchlistDetail(detail: Schemas['WatchlistDetail']): WatchlistDetail {
  return { id: detail.id, name: detail.name, items: detail.items.map(mapItem) };
}

export function mapSearch(response: Schemas['SearchResponse']): SearchOutcome {
  return {
    results: response.results.map((result) => ({
      ...mapAsset(result),
      exchange: result.exchange,
      marketCapRank: result.market_cap_rank,
    })),
    failures: response.failures.map((failure) => failure.message),
  };
}

function mapItem(item: Schemas['QuotedItem']): WatchlistItem {
  const { quote } = item;
  return {
    ...mapAsset(item),
    id: item.id,
    price: quote.latest_price,
    currency: quote.currency,
    pricedAt: quote.latest_price_at === null ? null : new Date(quote.latest_price_at),
    changePercent: quote.change_percent,
    comparedWith: mapComparedWith(quote),
    problem: quote.missing?.message ?? null,
  };
}

function mapAsset(asset: Schemas['WatchlistItem'] | Schemas['SearchResult']) {
  return {
    assetType: asset.asset_type,
    providerId: asset.provider_id,
    symbol: asset.symbol,
    name: asset.name,
  };
}

function mapComparedWith(quote: Schemas['Quote']): ComparedWith | null {
  if (quote.change_percent === null) {
    return null;
  }
  if (quote.change_basis === 'rolling_24h') {
    return { kind: 'dayEarlier' };
  }
  return quote.previous_close_date === null
    ? null
    : { kind: 'previousClose', date: quote.previous_close_date };
}
