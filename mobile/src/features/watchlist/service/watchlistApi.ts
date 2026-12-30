import type { components } from '../../../data/api/generated/schema';
import { request } from '../../../infrastructure/http/client';
import type { Asset, SearchOutcome, WatchlistDetail, WatchlistSummary } from '../business/models';
import { mapSearch, mapSummary, mapWatchlistDetail } from '../data/mapWatchlist';

type Schemas = components['schemas'];

export async function listWatchlists(): Promise<WatchlistSummary[]> {
  return (await request<Schemas['WatchlistSummary'][]>('GET', '/watchlists')).map(mapSummary);
}

export async function createWatchlist(name: string): Promise<WatchlistSummary> {
  const body: Schemas['CreateWatchlistRequest'] = { name };
  return mapSummary(await request<Schemas['WatchlistSummary']>('POST', '/watchlists', body));
}

export async function deleteWatchlist(id: number): Promise<void> {
  await request<null>('DELETE', `/watchlists/${id}`);
}

export async function getWatchlist(id: number): Promise<WatchlistDetail> {
  return mapWatchlistDetail(await request<Schemas['WatchlistDetail']>('GET', `/watchlists/${id}`));
}

export async function searchAssets(query: string): Promise<SearchOutcome> {
  const path = `/search?q=${encodeURIComponent(query)}`;
  return mapSearch(await request<Schemas['SearchResponse']>('GET', path));
}

export async function addItem(watchlistId: number, asset: Asset): Promise<void> {
  const body: Schemas['AddItemRequest'] = {
    asset_type: asset.assetType,
    provider_id: asset.providerId,
  };
  await request<Schemas['WatchlistItem']>('POST', `/watchlists/${watchlistId}/items`, body);
}

export async function removeItem(watchlistId: number, itemId: number): Promise<void> {
  await request<null>('DELETE', `/watchlists/${watchlistId}/items/${itemId}`);
}

export async function reorderItems(watchlistId: number, itemIds: number[]): Promise<void> {
  const body: Schemas['ReorderRequest'] = { item_ids: itemIds };
  await request<Schemas['WatchlistItem'][]>('PUT', `/watchlists/${watchlistId}/items/order`, body);
}
