# NanoStreet watchlist

Take-home: FastAPI backend in `backend/`, Expo app in `mobile/`, one git repository. The app calls only our backend.

## Fixed by the brief
- Backend layers: `app/routers` (HTTP only), `app/services` (watchlist behavior, daily change), `app/repositories` (public APIs, SQLite), `app/models` (request and response models).
- Mobile layers: `src/features/watchlist/{presentation,business,data,service}`, `src/infrastructure/http`.
- `YAHOO_BASE_URL` and `COINGECKO_BASE_URL` override the public URLs. Reviewers point them at a fake upstream that returns awkward data and failures.
- `backend/openapi.json` generates `mobile/src/data/api/generated/`. The app never recalculates daily change.
- Tests never call Yahoo or CoinGecko.
- Out of scope: login, deployment, live streaming, charts, renaming watchlists, pixel-perfect design.

## Decisions
- Asset identity: asset type + provider id, for example `stock:BRK-B`, `crypto:ethereum`. Symbols are not unique: five coins use `PEPE`.
- `stock` includes Yahoo `EQUITY` and `ETF`; `ETH` is an ETF. Drop Yahoo `CRYPTOCURRENCY` results because CoinGecko supplies coins.
- Send Yahoo `BRK-B`; display `BRK.B`.
- Stock search also looks up the exact symbol through the chart endpoint, because Yahoo search omits `ETH`.
- Stock daily change: latest price against the previous trading day's close, taken from daily bars. Never use `chartPreviousClose` with `range=5d`.
- Crypto daily change: latest price against the price 24 hours earlier.
- Return currency with every price. `GBp`, `ZAc` and `ILA` are hundredths of the pound, rand and shekel. The API returns them unchanged; the app shows the main currency with the original quote below.
- A missing value is `null` with a reason, never 0. A provider failure keeps every item in the response.
- Coins: one `/coins/markets` request, falling back to `market_chart` when that endpoint returns 404.
- Upstream answers are shared for 30 seconds. `UPSTREAM_CACHE_SECONDS=0` turns that off.
- Items without a daily change sort last. Sorting never changes the saved order.

## Commands
- Backend for a phone: `uv run uvicorn app.main:app --host 0.0.0.0 --port 8000`. The app finds it on the computer that runs `npx expo start`; `EXPO_PUBLIC_API_URL` overrides that.
- After any change to the API models or routes: `uv run python -m scripts.export_openapi` in `backend/`, then `npm run generate:api` in `mobile/`. A backend test fails if the export is out of date.
- Backend checks: `uv run pytest`, `uv run ruff check .`, `uv run ruff format --check .`
- Mobile checks: `npm test`, `npm run typecheck`, `npm run lint`

## Documents
- `documents/brief.md`: requirements with ids and status. Update the status when a requirement is finished.
- `documents/api-quirks.md`: observed Yahoo and CoinGecko behavior. Read it before changing `app/repositories` or `app/services`. Add only what a real call showed, with its date.
- `documents/adr/`: the reasoning behind the decisions above. To change a decision, add a new ADR that replaces the old one.

The owner's usual agentic engineering workflow is a Software Factory: PRD, specs, ADRs and task files with approval gates. It is too heavy for this take-home, so only this folder is kept. Do not add `.factory/`, `specs/` or `tasks/`.

## Order of work
1. Backend and failure tests
2. OpenAPI export and generated mobile types
3. Mobile screens and the partial-data mapping test
4. E2 upstream load, then E1 safe reorder
5. README, including what `documents/` is for, with commands checked from a clean clone

Commit at each step; never squash. The owner writes `DECISIONS.md` in their own words.
