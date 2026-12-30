# ADR-0007: Show pence prices in pounds, with the original quote below

Status: Accepted, 2026-12-31

## Context
Yahoo prices most London shares in pence and marks them `GBp`. Only the lowercase `p` separates that from `GBP`, pounds. The app first showed `SHEL.L` as `3,886.50 GBp`. While testing it, the owner did not know what `GBp` meant, so other users may not either. South African (`ZAc`) and Israeli (`ILA`) shares are also priced in hundredths.

## Decision
- The app shows the price in the main currency, with the exchange's own quote below: `£38.865`, then "Quoted as 3,886.50p".
- Converted prices have up to three decimals, because `SHEL.L` can move by half a penny and `£38.87` would hide that.
- The backend returns Yahoo's price and currency code unchanged. Only the app converts, and only for display.
- Only the exact codes `GBp`, `ZAc` and `ILA` are divided by 100.

Daily change is not affected: both prices are in the same unit, and the app shows the backend's percentage.

## Options considered
| Option | Why not |
|---|---|
| Show `3,886.50 GBp` | Exact, but the code is unclear and looks like pounds |
| Show only pounds | Easy to read, but harder to compare with a broker that quotes pence |
| Convert in the backend | The API would no longer match what the provider sent |

## Consequences
- These shares take one extra line in the watchlist.
- Another client of the API has to handle the three codes itself.
- A new code for hundredths would be shown as it is until it is added to `QUOTED_IN_CENTS` in `format.ts`.

## Revisit when
A second client uses the API, or users can choose their own currency.
