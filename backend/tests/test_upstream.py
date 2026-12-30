import asyncio

import httpx
import pytest

from app.models.assets import Provider
from app.repositories import upstream
from app.repositories.upstream import UpstreamClient, UpstreamError


def test_a_response_that_keeps_trickling_in_still_times_out(monkeypatch):
    """httpx limits each read, so a provider sending one byte at a time never trips it."""
    monkeypatch.setattr(upstream, "TIMEOUT_SECONDS", 0.05)

    async def trickle(request):
        await asyncio.sleep(0.5)
        return httpx.Response(200, json={})

    async def fetch():
        async with httpx.AsyncClient(
            base_url="http://yahoo.test", transport=httpx.MockTransport(trickle)
        ) as http:
            await UpstreamClient(Provider.YAHOO, "Yahoo Finance", http).get_json("/slow")

    with pytest.raises(UpstreamError) as caught:
        asyncio.run(fetch())
    assert caught.value.reason == "provider_timeout"
