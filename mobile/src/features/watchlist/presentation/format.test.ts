import {
  formatChange,
  formatComparedWith,
  formatPrice,
  formatQuotedInCents,
  formatTime,
} from './format';

test.each([
  [700000, 'USD', '$700,000.00'],
  [340.09, 'USD', '$340.09'],
  [0.5, 'USD', '$0.50'],
  [0.000003833708305564902, 'USD', '$0.000003834'],
  [0.00000000001234, 'USD', '$0.00000000001234'],
  [3627, 'JPY', '¥3,627.00'],
])('%p %s is readable as %s', (price, currency, expected) => {
  expect(formatPrice(price, currency)).toBe(expected);
});

test('a price quoted in pence is converted once, and keeps its half pennies', () => {
  expect(formatPrice(3886.5, 'GBp')).toBe('£38.865');
  expect(formatPrice(3886, 'GBp')).toBe('£38.86');
  expect(formatPrice(0.45, 'GBp')).toBe('£0.0045');
  expect(formatPrice(38.86, 'GBP')).toBe('£38.86');
  expect(formatPrice(13210, 'ILA')).toBe('₪132.10');
  expect(formatPrice(450025, 'ZAc')).toMatch(/^ZAR\s4,500\.25$/);
});

test('only a price quoted in pence or cents shows the original quote', () => {
  expect(formatQuotedInCents(3886.5, 'GBp')).toBe('Quoted as 3,886.50p');
  expect(formatQuotedInCents(450025, 'ZAc')).toBe('Quoted as 450,025.00c');
  expect(formatQuotedInCents(13210, 'ILA')).toBe('Quoted as 13,210.00 agorot');
  expect(formatQuotedInCents(38.86, 'GBP')).toBeNull();
  expect(formatQuotedInCents(10, null)).toBeNull();
});

test('an unknown currency is not shown as dollars', () => {
  expect(formatPrice(10, null)).toBe('10.00 (unknown currency)');
});

test('a change keeps its direction, and a tiny fall is not shown as -0.00%', () => {
  expect(formatChange(1.2345)).toBe('+1.23%');
  expect(formatChange(-0.964)).toBe('-0.96%');
  expect(formatChange(-0.001)).toBe('0.00%');
});

beforeAll(() => {
  jest.useFakeTimers({ now: new Date(2026, 11, 31) });
});
afterAll(() => {
  jest.useRealTimers();
});

test('an old price shows its year, so it cannot pass for a recent one', () => {
  expect(formatTime(new Date(2026, 11, 30, 9, 5))).toBe('30 Dec, 9:05');
  expect(formatTime(new Date(2024, 11, 30, 9, 5))).toBe('30 Dec 2024, 9:05');
  expect(formatComparedWith({ kind: 'previousClose', date: '2024-12-27' })).toBe(
    'vs 27 Dec 2024 close',
  );
});

test('the closing date does not move with the phone timezone', () => {
  expect(formatComparedWith({ kind: 'previousClose', date: '2026-12-01' })).toBe('vs 1 Dec close');
});
