from urllib.parse import quote

import httpx

from app.models.assets import Provider
from app.repositories.upstream import UpstreamClient


class CoinGeckoRepository:
    def __init__(
        self,
        base_url: str,
        transport: httpx.AsyncBaseTransport | None = None,
        cache_seconds: float = 0,
    ):
        self.http = httpx.AsyncClient(base_url=base_url, transport=transport)
        self.client = UpstreamClient(Provider.COINGECKO, "CoinGecko", self.http, cache_seconds)

    async def search(self, query: str) -> list[dict]:
        path = "/search"
        match await self.client.get_json(path, {"query": query}):
            case {"coins": list() as coins}:
                return [coin for coin in coins if isinstance(coin, dict)]
        raise self.client.invalid_response(path)

    async def get_markets(self, coin_ids: list[str]) -> dict[str, dict]:
        """Market rows by coin id. CoinGecko leaves out ids it does not know."""
        path = "/coins/markets"
        params = {
            "vs_currency": "usd",
            "ids": ",".join(coin_ids),
            "per_page": 250,  # the default of 100 would silently drop the rest
            "precision": "full",  # the default rounds tiny prices to 8 decimals
        }
        rows = await self.client.get_json(path, params)
        if not isinstance(rows, list):
            raise self.client.invalid_response(path)
        return {
            row["id"]: row
            for row in rows
            if isinstance(row, dict) and isinstance(row.get("id"), str)
        }

    async def get_price_history(self, coin_id: str) -> list:
        """Hourly [milliseconds, price] points for the last two days."""
        path = f"/coins/{quote(coin_id, safe='')}/market_chart"
        match await self.client.get_json(path, {"vs_currency": "usd", "days": 2}):
            case {"prices": list() as points}:
                return points
        raise self.client.invalid_response(path)
