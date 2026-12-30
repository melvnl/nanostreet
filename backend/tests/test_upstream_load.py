import asyncio
from collections import Counter

import httpx
import pytest
from conftest import load, make_chart

from app.main import create_app
from app.models.assets import Asset
from app.repositories import upstream as upstream_module
from app.repositories.watchlists import WatchlistRepository

MARKETS = "gecko.test/api/v3/coins/markets"
STOCKS = [f"S{number}" for number in range(20)]
COINS = [f"coin-{number}" for number in range(10)]


class Clock:
    def __init__(self):
        self.now = 1000.0

    def monotonic(self) -> float:
        return self.now


@pytest.fixture
def clock(monkeypatch) -> Clock:
    clock = Clock()
    monkeypatch.setattr(upstream_module, "time", clock)
    return clock


@pytest.fixture
def big_list(api, upstream, clock, monkeypatch, tmp_path):
    """An API with the cache on, and the id of a watchlist holding 20 stocks and 10 coins."""
    monkeypatch.setenv("UPSTREAM_CACHE_SECONDS", "30")
    storage = WatchlistRepository(str(tmp_path / "test.db"))
    watchlist_id = storage.create("Big").id
    for asset_type, ids in (("stock", STOCKS), ("crypto", COINS)):
        for id in ids:
            asset = Asset(asset_type=asset_type, provider_id=id, symbol=id, name=id)
            storage.add_item(watchlist_id, asset)

    for symbol in STOCKS:
        upstream.on(f"yahoo.test/v8/finance/chart/{symbol}", make_chart(symbol))
    row = load("coingecko_markets_unknown_id_omitted.json")[0]
    upstream.on(MARKETS, [{**row, "id": coin} for coin in COINS])
    return watchlist_id


def open_list(upstream, watchlist_id, *, times=1, before_next=lambda: None):
    """Opens the list `times` times at once, then once more after `before_next`."""

    async def run():
        app = create_app(httpx.MockTransport(upstream.handle_slowly))
        async with (
            app.router.lifespan_context(app),
            httpx.AsyncClient(transport=httpx.ASGITransport(app), base_url="http://api") as client,
        ):
            url = f"/watchlists/{watchlist_id}"
            first = await asyncio.gather(*(client.get(url) for _ in range(times)))
            sent_first = len(upstream.requests)
            before_next()
            second = await client.get(url)
            return first, sent_first, second, len(upstream.requests) - sent_first

    return asyncio.run(run())


def reasons(response) -> Counter:
    missing = [item["quote"]["missing"] for item in response.json()["items"]]
    return Counter(entry and entry["reason"] for entry in missing)


def test_opening_30_items_again_sends_no_requests_until_the_answers_are_old(
    upstream, big_list, clock
):
    [first], sent_first, second, sent_again = open_list(upstream, big_list)
    assert (sent_first, sent_again) == (21, 0)  # one per stock, one for all coins
    assert reasons(first) == {None: 30}
    assert second.json() == first.json()

    def wait():
        clock.now += 30

    upstream.requests.clear()
    _, _, _, sent_after_expiry = open_list(upstream, big_list, before_next=wait)
    assert sent_after_expiry == 21


def test_phones_opening_a_list_together_share_the_requests(upstream, big_list):
    responses, sent, _, _ = open_list(upstream, big_list, times=3)

    assert sent == 21
    assert [reasons(response) for response in responses] == [{None: 30}] * 3


def test_a_rate_limited_provider_is_left_alone_for_as_long_as_it_asks(upstream, big_list, clock):
    healthy = upstream.responses[MARKETS]
    upstream.on(MARKETS, httpx.Response(429, headers={"retry-after": "60"}))

    [first], _, second, sent_again = open_list(upstream, big_list)
    assert reasons(first) == reasons(second) == {None: 20, "provider_rate_limited": 10}
    assert sent_again == 0

    def recover():
        clock.now += 60
        upstream.on(MARKETS, healthy)

    _, _, recovered, _ = open_list(upstream, big_list, before_next=recover)
    assert reasons(recovered) == {None: 30}


@pytest.mark.parametrize(
    ("failure", "reason"),
    [
        (httpx.Response(500), "provider_error"),
        ({"chart": "maintenance"}, "provider_invalid_response"),
    ],
)
def test_other_failures_are_not_remembered(upstream, big_list, failure, reason):
    failing = "yahoo.test/v8/finance/chart/S0"
    upstream.on(failing, failure)

    [first], _, second, sent_again = open_list(
        upstream, big_list, before_next=lambda: upstream.on(failing, make_chart("S0"))
    )

    assert reasons(first) == {None: 29, reason: 1}
    assert reasons(second) == {None: 30}
    assert sent_again == 1
