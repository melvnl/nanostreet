import { act, fireEvent, screen, waitFor, within } from '@testing-library/react-native';
import { renderRouter } from 'expo-router/testing-library';

import type { components } from '../../../data/api/generated/schema';

type Schemas = components['schemas'];

// Gestures need a real device; here the list only reports where a row was dropped.
jest.mock('react-native-reorderable-list', () => ({
  __esModule: true,
  default: jest.requireActual('react-native').FlatList,
  useReorderableDrag: () => () => {},
}));

const originalFetch = globalThis.fetch;
beforeEach(() => {
  jest.spyOn(console, 'log').mockImplementation(() => {});
});
afterEach(() => {
  globalThis.fetch = originalFetch;
  jest.restoreAllMocks();
});

/** Answers by "METHOD /path". A request nobody registered fails like a dead server. */
function fakeBackend(answers: Record<string, () => { status: number; body?: unknown }>) {
  const requests: { route: string; body: unknown }[] = [];
  globalThis.fetch = jest.fn(async (url: string, options: RequestInit) => {
    const route = `${options.method} ${url.replace(/^http:\/\/[^/]+/, '')}`;
    requests.push({ route, body: options.body ? JSON.parse(options.body as string) : undefined });
    if (!(route in answers)) {
      throw new TypeError('Network request failed');
    }
    const { status, body } = answers[route]();
    return {
      ok: status < 400,
      status,
      text: async () => (body === undefined ? '' : JSON.stringify(body)),
    };
  }) as unknown as typeof fetch;
  return requests;
}

function item(
  id: number,
  symbol: string,
  change: number | null,
  missing: Schemas['MissingData'] | null = null,
): Schemas['QuotedItem'] {
  const price = missing ? null : 100;
  return {
    id,
    symbol,
    asset_type: 'stock',
    provider_id: symbol,
    name: `${symbol} Inc.`,
    quote: {
      currency: price && 'USD',
      latest_price: price,
      latest_price_at: price && '2026-12-30T11:47:06-05:00',
      previous_price: change === null ? null : 99,
      previous_price_at: null,
      previous_close_date: change === null ? null : '2026-12-29',
      change_percent: change,
      change_basis: 'previous_close',
      missing,
    },
  };
}

const outage: Schemas['MissingData'] = {
  reason: 'provider_unreachable',
  message: 'Yahoo Finance could not be reached.',
};

const detailOf = (...items: Schemas['QuotedItem'][]) => ({
  status: 200,
  body: { id: 1, name: 'Tech', items },
});

const open = (initialUrl: string) => renderRouter('./src/app', { initialUrl });

const shownSymbols = () =>
  screen.getAllByLabelText(/^Remove \w+$/).map((button) => {
    const label: string = button.props.accessibilityLabel;
    return label.split(' ')[1];
  });

const press = async (label: string) => {
  await fireEvent.press(screen.getByLabelText(label));
};

const moveInReorder = async (symbol: string, actionName: string) => {
  const row = screen.getByLabelText(new RegExp(`^${symbol}, .* position`));
  await fireEvent(row, 'accessibilityAction', { nativeEvent: { actionName } });
};

test('an unreachable backend shows an error with a retry, never an empty list', async () => {
  const answers: Parameters<typeof fakeBackend>[0] = {};
  fakeBackend(answers);
  await open('/');

  await screen.findByText('Could not load');
  expect(screen.queryByText('No watchlists yet')).toBeNull();

  answers['GET /watchlists'] = () => ({ status: 200, body: [] });
  await press('Try again');
  await screen.findByText('No watchlists yet');
  expect(screen.queryByText('Could not load')).toBeNull();
});

test.each([
  ['the backend is down', undefined, /can't connect to NanoStreet/],
  ['the backend crashes', { status: 500, body: 'KeyError: price' }, /went wrong on our side/],
  [
    'a proxy answers for the backend',
    { status: 502, body: { message: 'upstream 10.0.0.7:8000 refused' } },
    /went wrong on our side/,
  ],
  ['the answer is unreadable', { status: 200 }, /went wrong on our side/],
])('when %s, the user sees no technical details', async (_case, answer, expected) => {
  fakeBackend(answer ? { 'GET /watchlists': () => answer } : {});
  await open('/');

  const message = await screen.findByText(expected);
  expect(message.props.children).not.toMatch(/http|\d|KeyError|upstream/);
});

test('loading looks different from empty', async () => {
  globalThis.fetch = jest.fn(() => new Promise(() => {})) as unknown as typeof fetch;
  await open('/watchlist/1');

  expect(screen.getByText('Loading prices…')).toBeTruthy();
  expect(screen.queryByText('Nothing here yet')).toBeNull();
});

test('a provider outage keeps every item, says why, and shows no made-up number', async () => {
  fakeBackend({ 'GET /watchlists/1': () => detailOf(item(1, 'AAPL', 1), item(2, 'MSFT', null, outage)) });
  await open('/watchlist/1');

  await screen.findByText('Some data is missing');
  expect(screen.getByText('Yahoo Finance could not be reached. (MSFT)')).toBeTruthy();
  expect(shownSymbols()).toEqual(['AAPL', 'MSFT']);
  expect(screen.getByText('No price')).toBeTruthy();
  expect(screen.getByText('No daily change')).toBeTruthy();
  expect(screen.getByText('$100.00')).toBeTruthy();
  expect(screen.queryByText(/\$0|^0\.00%|NaN|null/)).toBeNull();
});

test('sorting puts unknown changes last and leaves the saved order untouched', async () => {
  const requests = fakeBackend({
    'GET /watchlists/1': () =>
      detailOf(item(1, 'LOW', -3), item(2, 'NONE', null, outage), item(3, 'ZERO', 0), item(4, 'TOP', 5)),
  });
  await open('/watchlist/1');
  await screen.findByText('LOW');

  await fireEvent.press(screen.getByText('Daily change'));
  expect(shownSymbols()).toEqual(['TOP', 'ZERO', 'LOW', 'NONE']);

  await fireEvent.press(screen.getByText('My order'));
  expect(shownSymbols()).toEqual(['LOW', 'NONE', 'ZERO', 'TOP']);
  expect(requests.map(({ route }) => route)).toEqual(['GET /watchlists/1']);
});

test('reordering sends every item once, in the new order', async () => {
  const requests = fakeBackend({
    'GET /watchlists/1': () => detailOf(item(1, 'A', 1), item(2, 'B', 2), item(3, 'C', 3)),
    'PUT /watchlists/1/items/order': () => ({ status: 200, body: [] }),
  });
  await open('/watchlist/1');
  await screen.findByText('A');

  await press('Reorder');
  await moveInReorder('C', 'moveUp');
  await moveInReorder('C', 'moveUp');
  await press('Save order');

  await screen.findByLabelText('Remove C');
  expect(requests.at(-1)).toEqual({
    route: 'PUT /watchlists/1/items/order',
    body: { item_ids: [3, 1, 2] },
  });
  expect(shownSymbols()).toEqual(['C', 'A', 'B']);
});

test('a row dropped at the bottom is saved at the bottom, and Cancel forgets the move', async () => {
  const requests = fakeBackend({
    'GET /watchlists/1': () => detailOf(item(1, 'A', 1), item(2, 'B', 2), item(3, 'C', 3)),
    'PUT /watchlists/1/items/order': () => ({ status: 200, body: [] }),
  });
  await open('/watchlist/1');
  await screen.findByText('A');
  const dropFirstRowLast = () =>
    fireEvent(screen.getByLabelText('Items to reorder'), 'reorder', { from: 0, to: 2 });

  await press('Reorder');
  await dropFirstRowLast();
  await press('Cancel');
  expect(shownSymbols()).toEqual(['A', 'B', 'C']);

  await press('Reorder');
  await dropFirstRowLast();
  await press('Save order');
  await screen.findByLabelText('Remove A');
  expect(requests.at(-1)?.body).toEqual({ item_ids: [2, 3, 1] });
});

test('a reorder of an out-of-date list is explained and shows the current items', async () => {
  let current = detailOf(item(1, 'A', 1), item(2, 'B', 2));
  fakeBackend({
    'GET /watchlists/1': () => current,
    'PUT /watchlists/1/items/order': () => ({
      status: 409,
      body: { code: 'order_mismatch', message: 'The watchlist has changed.' },
    }),
  });
  await open('/watchlist/1');
  await screen.findByText('A');
  await press('Reorder');
  await moveInReorder('B', 'moveUp');

  // Another phone removes B and adds C.
  current = detailOf(item(1, 'A', 1), item(3, 'C', 3));
  await press('Save order');

  await screen.findByText('The watchlist has changed.');
  await waitFor(() => expect(shownSymbols()).toEqual(['A', 'C']));
});

test('a failed refresh keeps the prices and says they may be old', async () => {
  let healthy = true;
  fakeBackend({
    'GET /watchlists/1': () => (healthy ? detailOf(item(1, 'A', 1)) : { status: 500 }),
  });
  await open('/watchlist/1');
  await screen.findByText('$100.00');

  healthy = false;
  await act(async () => {
    screen.getByLabelText('Watchlist items').props.refreshControl.props.onRefresh();
  });

  await screen.findByText(/may be out of date/);
  expect(screen.getByText('$100.00')).toBeTruthy();
});

test('a search during an outage is called incomplete, not "no matches"', async () => {
  const response: Schemas['SearchResponse'] = {
    results: [],
    failures: [
      { provider: 'yahoo', reason: 'provider_unreachable', message: 'Yahoo Finance could not be reached.' },
    ],
  };
  fakeBackend({
    'GET /search?q=BRK.B': () => ({ status: 200, body: response }),
    'GET /search?q=zzz': () => ({ status: 200, body: { results: [], failures: [] } }),
  });
  await open('/watchlist/1/add');
  const input = await screen.findByLabelText('Search stocks and crypto');

  await fireEvent.changeText(input, 'BRK.B');
  await screen.findByText('This search is incomplete', {}, { timeout: 3000 });
  expect(screen.queryByText('No matches')).toBeNull();

  await fireEvent.changeText(input, 'zzz');
  await screen.findByText('No matches', {}, { timeout: 3000 });
  expect(screen.queryByText('This search is incomplete')).toBeNull();
});

test('search marks assets that are already in the watchlist, but not a coin with the same symbol', async () => {
  const found = (asset_type: 'stock' | 'crypto', name: string): Schemas['SearchResult'] => ({
    asset_type,
    provider_id: 'ETH',
    symbol: 'ETH',
    name,
    exchange: null,
    market_cap_rank: null,
  });
  fakeBackend({
    'GET /watchlists/1': () => detailOf(item(1, 'AAPL', 1), item(2, 'ETH', 1)),
    'GET /search?q=eth': () => ({
      status: 200,
      body: { results: [found('stock', 'Ether ETF'), found('crypto', 'Ether coin')], failures: [] },
    }),
  });
  await open('/watchlist/1');
  await screen.findByText('AAPL');
  await press('Add asset');
  await fireEvent.changeText(await screen.findByLabelText('Search stocks and crypto'), 'eth');

  await screen.findByText('Ether ETF', {}, { timeout: 3000 });
  expect(screen.getByLabelText('Add Ether ETF')).toHaveTextContent('Added');
  expect(screen.getByLabelText('Add Ether coin')).toHaveTextContent('Add');
});

test('a failed removal keeps the item and stays visible however far the list is scrolled', async () => {
  fakeBackend({ 'GET /watchlists/1': () => detailOf(item(1, 'A', 1), item(2, 'B', 2)) });
  await open('/watchlist/1');
  await screen.findByText('B');

  await press('Remove B');

  await screen.findByText('Could not remove B');
  expect(within(screen.getByLabelText('Watchlist items')).queryByText('Could not remove B')).toBeNull();
  expect(shownSymbols()).toEqual(['A', 'B']);
});
