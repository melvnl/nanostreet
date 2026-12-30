# NanoStreet watchlist

Watchlists for stocks and crypto: a FastAPI backend that reads Yahoo Finance and CoinGecko, and an Expo app that talks only to that backend.

## You need

- [uv](https://docs.astral.sh/uv/getting-started/installation/), which also installs Python 3.12 if it is missing
- Node.js 22.13 or later (24.3 or later if you use version 24)
- An iPhone with [Expo Go](https://apps.apple.com/us/app/expo-go/id982107779), on the same Wi-Fi as the computer

No API keys are needed. Each block below starts from the repository root.

## Run the backend

```bash
cd backend
uv sync --frozen
uv run uvicorn app.main:app --host 0.0.0.0 --port 8000
```

The API documentation is at http://localhost:8000/docs. Watchlists are saved in `backend/nanostreet.db`.

## Run the app

In a second terminal, while the backend runs:

```bash
cd mobile
npm ci
npx expo start
```

1. Expo Go on an iPhone only opens projects from the account you are signed in to. Run `npx expo login` in `mobile/`, and sign in to Expo Go with the same free account.
2. Scan the QR code with the Camera app.

The app looks for the backend on port 8000 of the computer that runs `npx expo start`. To use another address:

```bash
cd mobile
EXPO_PUBLIC_API_URL=http://192.168.1.20:8000 npx expo start
```

If the app says "Could not load", open `http://<your computer's address>:8000/docs` in the phone's browser. If that fails too, check the Wi-Fi and the computer's firewall.

The app was tested on an iPhone with Expo Go. Android and the iOS Simulator were not tested.

## Run the tests

No test calls Yahoo or CoinGecko.

```bash
cd backend
uv sync --frozen
uv run pytest
uv run ruff check .
```

```bash
cd mobile
npm ci
npm test
npm run typecheck
npm run lint
```

## Regenerate the mobile types

Run this after changing a backend model or route. The first part writes `backend/openapi.json`, the second `mobile/src/data/api/generated/schema.ts`.

```bash
cd backend
uv sync --frozen
uv run python -m scripts.export_openapi
cd ../mobile
npm ci
npm run generate:api
```

A backend test fails if `openapi.json` is out of date.

## Use a fake or failing provider

| Variable | Default |
|---|---|
| `YAHOO_BASE_URL` | `https://query1.finance.yahoo.com` |
| `COINGECKO_BASE_URL` | `https://api.coingecko.com/api/v3` |
| `UPSTREAM_CACHE_SECONDS` | `30` |
| `DATABASE_PATH` | `backend/nanostreet.db` |

**The backend reuses each provider answer for 30 seconds.** If your fake switches between healthy and failing while the backend runs, set `UPSTREAM_CACHE_SECONDS=0` to see the switch at once.

To see one provider fail, stop the backend and start it with an address where nothing listens:

```bash
cd backend
COINGECKO_BASE_URL=http://127.0.0.1:9 uv run uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Every item stays in the watchlist. Coins show "No price" with the reason, and stocks keep their prices.

## Where things are

```text
backend/app/routers/        HTTP only
backend/app/services/       watchlist behavior and daily change
backend/app/repositories/   Yahoo, CoinGecko and SQLite
backend/app/models/         request and response models
backend/tests/fixtures/     real provider responses, with what each one taught us
mobile/src/app/             routes only; the screens are in features/
mobile/src/features/watchlist/{presentation,business,data,service}/
mobile/src/infrastructure/http/
```

Good places to start reading: `backend/app/services/daily_change.py` and `backend/app/repositories/upstream.py`.

## Documents

- `DECISIONS.md`: the one-page summary of the main choices.
- `documents/`: the detail behind it. [Requirements and status](documents/brief.md), [22 API quirks](documents/api-quirks.md) and [the decision records](documents/adr/).
- `CLAUDE.md`: instructions for the AI agent that helped build this.

I normally build with AI agents through a "Software Factory" workflow of PRDs, specs, decision records and approval gates. That is too heavy for a take-home this size, so I kept only the `documents/` folder from it.
