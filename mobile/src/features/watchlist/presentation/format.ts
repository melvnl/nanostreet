import type { ComparedWith } from '../business/models';

const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];

/** Currency codes Yahoo uses for prices in hundredths. Only the case separates GBp from GBP. */
const QUOTED_IN_CENTS = new Map([
  ['GBp', { currency: 'GBP', unit: 'p' }],
  ['ZAc', { currency: 'ZAR', unit: 'c' }],
  ['ILA', { currency: 'ILS', unit: ' agorot' }],
]);

export function formatPrice(price: number, currency: string | null): string {
  const inCents = currency === null ? undefined : QUOTED_IN_CENTS.get(currency);
  if (inCents) {
    const converted = price / 100;
    // A third decimal, because London prices move in half pennies.
    return formatMoney(converted, inCents.currency, Math.max(3, decimalsFor(converted)));
  }
  return formatMoney(price, currency, decimalsFor(price));
}

/** The exchange's own quote, which is what a trader compares with a broker. */
export function formatQuotedInCents(price: number, currency: string | null): string | null {
  const inCents = currency === null ? undefined : QUOTED_IN_CENTS.get(currency);
  return inCents ? `Quoted as ${formatNumber(price, decimalsFor(price))}${inCents.unit}` : null;
}

function formatMoney(price: number, currency: string | null, decimals: number): string {
  if (currency !== null && /^[A-Z]{3}$/.test(currency)) {
    return price.toLocaleString('en-US', {
      style: 'currency',
      currency,
      minimumFractionDigits: 2,
      maximumFractionDigits: decimals,
    });
  }
  return `${formatNumber(price, decimals)} ${currency ?? '(unknown currency)'}`;
}

function formatNumber(value: number, decimals: number): string {
  return value.toLocaleString('en-US', {
    minimumFractionDigits: 2,
    maximumFractionDigits: decimals,
  });
}

/** Two decimals from 1 upwards. Below 1, enough to show four significant digits. */
function decimalsFor(price: number): number {
  return price >= 1 ? 2 : Math.min(20, 3 - Math.floor(Math.log10(price)));
}

export function formatChange(percent: number): string {
  const rounded = percent.toFixed(2);
  if (Number(rounded) === 0) {
    return '0.00%';
  }
  return `${percent > 0 ? '+' : ''}${rounded}%`;
}

export function formatComparedWith(comparedWith: ComparedWith): string {
  if (comparedWith.kind === 'dayEarlier') {
    return 'vs 24h earlier';
  }
  // Split the text: new Date('2026-12-29') would show 28 Dec in American timezones.
  const [year, month, day] = comparedWith.date.split('-').map(Number);
  return `vs ${formatDate(year, month - 1, day)} close`;
}

/** In the phone's timezone. */
export function formatTime(time: Date): string {
  const minutes = String(time.getMinutes()).padStart(2, '0');
  const date = formatDate(time.getFullYear(), time.getMonth(), time.getDate());
  return `${date}, ${time.getHours()}:${minutes}`;
}

/** Shows the year only when it is not this year, so an old price cannot pass for a recent one. */
function formatDate(year: number, monthIndex: number, day: number): string {
  const date = `${day} ${MONTHS[monthIndex]}`;
  return year === new Date().getFullYear() ? date : `${date} ${year}`;
}
