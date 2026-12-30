# Product brief

A watchlist app for stocks and crypto: a FastAPI backend that reads public market data, and an Expo app that talks only to that backend.

**The product risk is misleading someone about money.** A wrong or missing price must never look like a real one, and an outage must never look like an empty watchlist.

## Requirements and status

| Id | Requirement | Status |
|---|---|---|
| B1 | Search stocks and crypto; results show their type and can be told apart | Done |
| B2 | Create, list and delete named watchlists in SQLite | Done |
| B3 | Add and remove assets; reject duplicates and unknown assets | Done |
| B4 | Search, save and see `BRK.B` as `BRK.B` | Done |
| B5 | Reorder items and save the order | Done |
| B6 | Detail: type, latest and previous price, daily change, dates | Done |
| B7 | Never present a missing value as a real number | Done |
| B8 | One provider failing keeps the whole watchlist visible, with reasons | Done |
| B9 | Export the schema to `backend/openapi.json` | Done |
| M1 | Generate TypeScript types from the schema and use them in the API layer | Done |
| M2 | Watchlist list: create, delete, open | Done |
| M3 | Watchlist detail: search, add, remove, reorder | Done |
| M4 | Sort by daily change and return to the saved order | Done |
| M5 | Readable prices from $700,000 to a tiny fraction of a cent | Done |
| M6 | Loading, empty, error and partial-data states look different | Done |
| M7 | Show the backend's daily change without recalculating it | Done |
| E1 | A reorder from an out-of-date list never drops or restores an item | Done; tested in the backend and the app |
| E2 | 20 stocks and 10 coins open reliably and repeatedly; upstream requests measured | Done: 21 requests on the first open, 0 on an immediate second |

Out of scope: login, deployment, live streaming prices, charts, renaming watchlists, pixel-perfect design.

## Gaps the brief left open

| Question | Answer |
|---|---|
| What identifies an asset? | [ADR-0001](adr/0001-asset-identity.md) |
| What is "daily change"? | [ADR-0002](adr/0002-daily-change.md) |
| How does a user learn what is missing and why? | [ADR-0003](adr/0003-missing-data-and-provider-failures.md) |
| Which endpoint prices coins? | [ADR-0004](adr/0004-price-coins-in-one-request.md) |
| How often are the providers asked? | [ADR-0006](adr/0006-share-upstream-answers-for-30-seconds.md) |
| What happens to a reorder from an old list? | [ADR-0005](adr/0005-reorder-needs-the-exact-items.md) |
| Is an ETF a stock? | Yes. `ETH`, which the brief calls a stock, is an ETF. |
| Can two watchlists share a name? | Yes. The id identifies a watchlist. |
| Where do items without a daily change go when sorted? | Last. |
