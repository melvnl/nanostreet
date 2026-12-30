from urllib.parse import quote

import httpx

from app.models.assets import Provider
from app.repositories.upstream import UpstreamClient, UpstreamError

# Yahoo answers 429 to clients that do not look like a browser.
USER_AGENT = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"


class YahooRepository:
    def __init__(
        self,
        base_url: str,
        transport: httpx.AsyncBaseTransport | None = None,
        cache_seconds: float = 0,
    ):
        self.http = httpx.AsyncClient(
            base_url=base_url, headers={"User-Agent": USER_AGENT}, transport=transport
        )
        self.client = UpstreamClient(Provider.YAHOO, "Yahoo Finance", self.http, cache_seconds)

    async def search(self, query: str) -> list[dict]:
        path = "/v1/finance/search"
        match await self.client.get_json(path, {"q": query}):
            case {"quotes": list() as quotes}:
                return [row for row in quotes if isinstance(row, dict)]
        raise self.client.invalid_response(path)

    async def get_chart(self, symbol: str) -> dict | None:
        """Five daily bars plus metadata, or None if Yahoo does not know the symbol."""
        path = f"/v8/finance/chart/{quote(symbol, safe='')}"
        try:
            payload = await self.client.get_json(path, {"range": "5d", "interval": "1d"})
        except UpstreamError as error:
            if error.status_code == 404:
                return None
            raise
        match payload:
            case {"chart": {"result": [{"meta": dict()} as chart, *_]}}:
                return chart
            case {"chart": {"error": {"code": "Not Found"}}}:
                return None
        raise self.client.invalid_response(path)
