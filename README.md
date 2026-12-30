# NanoStreet watchlist

Watchlists for stocks and crypto: a FastAPI backend that reads Yahoo Finance and CoinGecko, and an Expo app that talks only to that backend.

| Watchlist | Reorder by dragging | CoinGecko down | Backend down |
|---|---|---|---|
| <img src="documents/screenshots/watchlist.png" width="200" alt="Watchlist with stocks and a coin, their prices and daily changes"> | <img src="documents/screenshots/reorder.png" width="200" alt="A row being dragged to a new place"> | <img src="documents/screenshots/coingecko-down.png" width="200" alt="Yellow notice naming the coins without prices; stocks keep theirs"> | <img src="documents/screenshots/backend-down.png" width="200" alt="Red error with a Try again button"> |

Taken from a browser build of the app with live prices on 31 December 2026.

## You need

- [uv](https://docs.astral.sh/uv/getting-started/installation/), which also installs Python 3.12 if it is missing
- Node.js 22.13 or later (24.3 or later if you use version 24)
- One of these to run the app:
  - a Mac with the [iOS Simulator](https://docs.expo.dev/workflow/ios-simulator/) from Xcode 26.4 or later
  - an iPhone with [Expo Go](https://apps.apple.com/us/app/expo-go/id982107779), on the same Wi-Fi as the computer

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

**iOS Simulator:** press `i` in that terminal. Expo installs Expo Go in the simulator and opens the app.

**iPhone:** Expo Go on a real iPhone only opens projects from the account you are signed in to.

1. Run `npx expo login` in `mobile/`, and sign in to Expo Go with the same free account.
2. Scan the QR code with the Camera app.

The app looks for the backend on port 8000 of the computer that runs `npx expo start`. To use another address:

```bash
cd mobile
EXPO_PUBLIC_API_URL=http://192.168.1.20:8000 npx expo start
```

If the app says "Could not load", the terminal running Expo shows the address it tried. The app itself never shows it. Open `http://<your computer's address>:8000/docs` in the browser of the phone or simulator. If that fails too, check the Wi-Fi and the computer's firewall.

I tested the app on an iPhone with Expo Go, and not on the iOS Simulator or Android.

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

## Clean up

Everything the project installs or saves is inside this folder: `backend/.venv`, `backend/nanostreet.db`, `mobile/node_modules` and `mobile/.expo`. Delete the folder to remove it. Only the shared download caches of uv and npm stay on the computer, and Python 3.12 if uv had to install it.

## Why there is no Docker setup

I considered Docker to keep your computer clean, and left it out for three reasons:

- `YAHOO_BASE_URL` and `COINGECKO_BASE_URL` may point at a fake provider on your computer. Inside a container, `localhost` is the container itself, so those addresses would need extra setup.
- Expo Go on a phone has to reach the Expo server over Wi-Fi, which is harder from inside a container.
- Dependencies already stay inside this folder, as described above.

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

## How I work with AI agents

I keep my skills, agent roles and safety hooks for Claude Code in [melvnl/agent-skills](https://github.com/melvnl/agent-skills). For a larger project I use its "Software Factory" workflow. The agents do the work, and I approve the spec, the design decisions and the merge:

1. Write a spec with acceptance criteria.
2. Write the technical design, with a decision record (ADR) for each significant choice.
3. Split the work into small tasks, each with its own tests.
4. Implement one task at a time, starting with a failing test.
5. Run every check, then have a different agent or person review the code.

The full workflow adds 26 workflow files and about 15 project documents, which is too much for a take-home. This is what I kept:

| Part | How I used it here |
|---|---|
| Brief and decision records | The `documents/` folder |
| `backend-engineer` role | Wrote the first version of the backend and its tests |
| `code-reviewer` role | Guided a separate review, which found the timeout bug in `DECISIONS.md` |
| Safety hooks | Blocked risky commands and access to secret files |
| My own checks | Made the open decisions, tested on my iPhone and reported what looked wrong |

## Time spent

About 2 hours 20 minutes, working with AI agents, from the session logs and commit times:

- 30 December, 12:25 to 12:49: read the brief and started calling the APIs.
- 30 December, 23:44 to 31 December, 01:41: design, backend, app, tests and documents.
