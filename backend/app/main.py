import os
from contextlib import asynccontextmanager
from pathlib import Path

import httpx
from fastapi import FastAPI

from app.errors import AppError
from app.repositories.coingecko import CoinGeckoRepository
from app.repositories.watchlists import WatchlistRepository
from app.repositories.yahoo import YahooRepository
from app.routers import search, watchlists
from app.routers.errors import handle_app_error
from app.services.assets import AssetService
from app.services.watchlists import WatchlistService

YAHOO_URL = "https://query1.finance.yahoo.com"
COINGECKO_URL = "https://api.coingecko.com/api/v3"
CACHE_SECONDS = "30"  # CoinGecko marks its own prices as fresh for 30 seconds
DATABASE_FILE = Path(__file__).parent.parent / "nanostreet.db"


def create_app(transport: httpx.AsyncBaseTransport | None = None) -> FastAPI:
    """Tests pass a transport that answers instead of the network."""
    cache_seconds = float(os.environ.get("UPSTREAM_CACHE_SECONDS", CACHE_SECONDS))
    yahoo = YahooRepository(os.environ.get("YAHOO_BASE_URL", YAHOO_URL), transport, cache_seconds)
    coingecko = CoinGeckoRepository(
        os.environ.get("COINGECKO_BASE_URL", COINGECKO_URL), transport, cache_seconds
    )
    storage = WatchlistRepository(os.environ.get("DATABASE_PATH", str(DATABASE_FILE)))

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        storage.create_tables()
        async with yahoo.http, coingecko.http:
            yield

    app = FastAPI(
        title="NanoStreet watchlist",
        lifespan=lifespan,
        # Use function names as operation ids, for readable generated client code.
        generate_unique_id_function=lambda route: route.name,
    )
    app.state.assets = AssetService(yahoo, coingecko)
    app.state.watchlists = WatchlistService(storage, app.state.assets, yahoo, coingecko)
    app.add_exception_handler(AppError, handle_app_error)
    app.include_router(search.router)
    app.include_router(watchlists.router)
    return app


app = create_app()
