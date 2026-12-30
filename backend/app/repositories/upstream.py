import asyncio
import logging

import httpx

from app.models.assets import MissingReason, Provider

logger = logging.getLogger(__name__)

TIMEOUT_SECONDS = 5
MAX_CONCURRENT_REQUESTS = 10


class UpstreamError(Exception):
    def __init__(
        self,
        provider: Provider,
        reason: MissingReason,
        message: str,
        status_code: int | None = None,
    ):
        super().__init__(message)
        self.provider = provider
        self.reason = reason
        self.message = message
        self.status_code = status_code


class UpstreamClient:
    """Fetches JSON from one provider and turns every kind of failure into UpstreamError."""

    def __init__(self, provider: Provider, label: str, http: httpx.AsyncClient):
        self.provider = provider
        self.label = label
        self.http = http
        self.slots = asyncio.Semaphore(MAX_CONCURRENT_REQUESTS)

    async def get_json(self, path: str, params: dict | None = None):
        try:
            # httpx limits each read, not the whole request, so a slow trickle needs its own limit.
            async with self.slots, asyncio.timeout(TIMEOUT_SECONDS):
                response = await self.http.get(path, params=params, timeout=TIMEOUT_SECONDS)
        except (httpx.TimeoutException, TimeoutError) as error:
            raise self.error(
                MissingReason.PROVIDER_TIMEOUT, "did not answer in time", path
            ) from error
        except httpx.RequestError as error:
            raise self.error(
                MissingReason.PROVIDER_UNREACHABLE, "could not be reached", path
            ) from error

        status = response.status_code
        if status == 429:
            raise self.error(
                MissingReason.PROVIDER_RATE_LIMITED, "is limiting our requests", path, status
            )
        if status != 200:
            raise self.error(
                MissingReason.PROVIDER_ERROR, f"answered with an error ({status})", path, status
            )
        try:
            return response.json()
        except ValueError as error:
            raise self.invalid_response(path) from error

    def invalid_response(self, path: str) -> UpstreamError:
        return self.error(
            MissingReason.PROVIDER_INVALID_RESPONSE, "sent a response we could not read", path
        )

    def error(
        self, reason: MissingReason, problem: str, path: str, status_code: int | None = None
    ) -> UpstreamError:
        logger.warning("%s %s (%s)", self.label, problem, path)
        return UpstreamError(self.provider, reason, f"{self.label} {problem}.", status_code)
