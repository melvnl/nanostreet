import asyncio
import copy
import json
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient

from app.main import create_app

FIXTURES = Path(__file__).parent / "fixtures" / "upstream"


def load(name: str):
    return json.loads((FIXTURES / name).read_text())


def make_chart(symbol: str, *, name: str = "Some Company", instrument_type: str = "EQUITY") -> dict:
    """The captured AAPL response, relabelled as another symbol."""
    payload = copy.deepcopy(load("yahoo_chart_aapl_5d.json"))
    payload["chart"]["result"][0]["meta"].update(
        symbol=symbol, longName=name, instrumentType=instrument_type
    )
    return payload


class FakeUpstream:
    """Stands in for both providers. A request nobody registered fails the test."""

    def __init__(self):
        self.responses = {}
        self.requests: list[httpx.Request] = []

    def on(self, url: str, response) -> None:
        """Register JSON data, an httpx.Response or an exception for "host/path".

        A URL ending in "*" matches everything below it. The newest registration wins.
        """
        self.responses = {url: response, **{k: v for k, v in self.responses.items() if k != url}}

    def handle(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        url = f"{request.url.host}{request.url.path}"
        for pattern, response in self.responses.items():
            if url == pattern or (pattern.endswith("*") and url.startswith(pattern[:-1])):
                if isinstance(response, Exception):
                    raise response
                if isinstance(response, httpx.Response):
                    return httpx.Response(
                        response.status_code, headers=response.headers, content=response.content
                    )
                return httpx.Response(200, content=json.dumps(response))
        raise AssertionError(f"Unexpected upstream request: {request.url}")

    async def handle_slowly(self, request: httpx.Request) -> httpx.Response:
        """Answers after other tasks have had a turn, so simultaneous requests overlap."""
        response = self.handle(request)
        await asyncio.sleep(0.01)
        return response


@pytest.fixture
def upstream() -> FakeUpstream:
    return FakeUpstream()


@pytest.fixture
def api(upstream, tmp_path, monkeypatch):
    monkeypatch.setenv("YAHOO_BASE_URL", "http://yahoo.test")
    monkeypatch.setenv("COINGECKO_BASE_URL", "http://gecko.test/api/v3")
    # Tests change what a provider answers. Tests of the cache turn it on themselves.
    monkeypatch.setenv("UPSTREAM_CACHE_SECONDS", "0")
    monkeypatch.setenv("DATABASE_PATH", str(tmp_path / "test.db"))
    with TestClient(create_app(transport=httpx.MockTransport(upstream.handle))) as client:
        yield client


@pytest.fixture
def saved_list(api, upstream):
    """A watchlist holding AAPL, 7203.T, bitcoin and pepe, in that order."""
    upstream.on("yahoo.test/v8/finance/chart/AAPL", load("yahoo_chart_aapl_5d.json"))
    upstream.on(
        "yahoo.test/v8/finance/chart/7203.T", load("yahoo_chart_7203t_null_latest_close.json")
    )
    upstream.on(
        "gecko.test/api/v3/coins/markets", load("coingecko_markets_unknown_id_omitted.json")
    )
    watchlist_id = api.post("/watchlists", json={"name": "Mixed"}).json()["id"]
    for asset_type, provider_id in [
        ("stock", "AAPL"),
        ("stock", "7203.T"),
        ("crypto", "bitcoin"),
        ("crypto", "pepe"),
    ]:
        response = api.post(
            f"/watchlists/{watchlist_id}/items",
            json={"asset_type": asset_type, "provider_id": provider_id},
        )
        assert response.status_code == 201, response.text
    upstream.requests.clear()
    return watchlist_id
