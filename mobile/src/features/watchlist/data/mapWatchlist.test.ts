import { mapWatchlistDetail } from './mapWatchlist';
import type { components } from '../../../data/api/generated/schema';

type Quote = components['schemas']['Quote'];

const completeQuote: Quote = {
  currency: 'USD',
  latest_price: 340.09,
  latest_price_at: '2026-12-30T11:47:06-05:00',
  previous_price: 343.4,
  previous_price_at: null,
  previous_close_date: '2026-12-29',
  change_percent: -0.964,
  change_basis: 'previous_close',
  missing: null,
};

test('a partial response keeps every item, with nulls and reasons instead of numbers', () => {
  const detail = mapWatchlistDetail({
    id: 1,
    name: 'Mixed',
    items: [
      {
        id: 10,
        asset_type: 'stock',
        provider_id: 'AAPL',
        symbol: 'AAPL',
        name: 'Apple Inc.',
        // Deliberately not what the two prices give: the app must show the backend's number.
        quote: { ...completeQuote, change_percent: -5 },
      },
      {
        id: 11,
        asset_type: 'stock',
        provider_id: 'BRK-B',
        symbol: 'BRK.B',
        name: 'Berkshire Hathaway Inc.',
        quote: {
          ...completeQuote,
          previous_price: null,
          previous_close_date: null,
          change_percent: null,
          missing: { reason: 'previous_price_missing', message: 'No previous price.' },
        },
      },
      {
        id: 12,
        asset_type: 'crypto',
        provider_id: 'ethereum',
        symbol: 'ETH',
        name: 'Ethereum',
        quote: {
          currency: null,
          latest_price: null,
          latest_price_at: null,
          previous_price: null,
          previous_price_at: null,
          previous_close_date: null,
          change_percent: null,
          change_basis: 'rolling_24h',
          missing: { reason: 'provider_unreachable', message: 'CoinGecko could not be reached.' },
        },
      },
    ],
  });

  expect(detail.items.map((item) => item.symbol)).toEqual(['AAPL', 'BRK.B', 'ETH']);
  const [complete, noChange, noPrice] = detail.items;

  expect(complete).toMatchObject({ price: 340.09, changePercent: -5, problem: null });
  expect(complete.comparedWith).toEqual({ kind: 'previousClose', date: '2026-12-29' });

  expect(noChange).toMatchObject({
    price: 340.09,
    changePercent: null,
    comparedWith: null,
    problem: 'No previous price.',
  });

  expect(noPrice).toMatchObject({
    assetType: 'crypto',
    name: 'Ethereum',
    price: null,
    pricedAt: null,
    currency: null,
    changePercent: null,
    problem: 'CoinGecko could not be reached.',
  });
});
