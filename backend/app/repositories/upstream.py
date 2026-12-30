import asyncio
import json
import logging
import math
import time
from dataclasses import dataclass

import httpx

from app.models.assets import MissingReason, Provider

logger = logging.getLogger(__name__)

TIMEOUT_SECONDS = 5
MAX_CONCURRENT_REQUESTS = 10
LONGEST_PAUSE_SECONDS = 60


class UpstreamError(Exception):
    def __init__(
        self,
        provider: Provider,
        reason: MissingReason,
        message: str,
        status_code: int | None = None,
        retry_after: int = 0,
    ):
        super().__init__(message)
        self.provider = provider
        self.reason = reason
        self.message = message
        self.status_code = status_code
        self.retry_after = retry_after


@dataclass
class Answer:
    task: asyncio.Task
    expires_at: float = math.inf  # until the provider has answered


class UpstreamClient:
    """Fetches JSON from one provider and turns every kind of failure into UpstreamError."""

    def __init__(
        self, provider: Provider, label: str, http: httpx.AsyncClient, cache_seconds: float = 0
    ):
        self.provider = provider
        self.label = label
        self.http = http
        self.cache_seconds = cache_seconds
        self.answers: dict[tuple, Answer] = {}
        self.slots = asyncio.Semaphore(MAX_CONCURRENT_REQUESTS)

    async def get_json(self, path: str, params: dict | None = None):
        """The provider's answer, shared by callers who ask the same within `cache_seconds`."""
        now = time.monotonic()
        self.answers = {key: a for key, a in self.answers.items() if a.expires_at > now}
        key = (path, *(params or {}).items())
        if key not in self.answers:
            task = asyncio.create_task(self.fetch(path, params))
            self.answers[key] = answer = Answer(task)
            task.add_done_callback(lambda done: self.set_expiry(answer, done))
        # Without the shield, one caller giving up would cancel the request for the others.
        return await asyncio.shield(self.answers[key].task)

    def set_expiry(self, answer: Answer, done: asyncio.Task) -> None:
        keep_seconds = 0
        if not done.cancelled():
            error = done.exception()
            if error is None:
                keep_seconds = self.cache_seconds
            elif isinstance(error, UpstreamError):
                keep_seconds = error.retry_after
        answer.expires_at = time.monotonic() + keep_seconds

    async def fetch(self, path: str, params: dict | None):
        try:
            # httpx limits each read, not the whole request, so a slow trickle needs its own limit.
            async with self.slots, asyncio.timeout(TIMEOUT_SECONDS):
                response = await self.http.get(path, params=params, timeout=TIMEOUT_SECONDS)
        except (httpx.TimeoutException, TimeoutError) as error:
            raise self.error(
                MissingReason.PROVIDER_TIMEOUT, "did not answer in time", path
            ) from error
        except httpx.DecodingError as error:
            raise self.invalid_response(path) from error
        except httpx.RequestError as error:
            raise self.error(
                MissingReason.PROVIDER_UNREACHABLE, "could not be reached", path
            ) from error

        status = response.status_code
        if status == 429:
            raise self.error(
                MissingReason.PROVIDER_RATE_LIMITED,
                "is limiting our requests",
                path,
                status,
                retry_after=pause_seconds(response.headers.get("retry-after", "")),
            )
        if status != 200:
            raise self.error(
                MissingReason.PROVIDER_ERROR, f"answered with an error ({status})", path, status
            )
        try:
            payload = response.json()
            # JSON can hold half a character ("\ud800"), which our own response could not send.
            json.dumps(payload, ensure_ascii=False).encode()
            return payload
        except (ValueError, RecursionError) as error:
            raise self.invalid_response(path) from error

    def invalid_response(self, path: str) -> UpstreamError:
        # Forget the unreadable answer, so that trying again asks the provider again.
        self.answers = {key: a for key, a in self.answers.items() if key[0] != path}
        return self.error(
            MissingReason.PROVIDER_INVALID_RESPONSE, "sent a response we could not read", path
        )

    def error(
        self,
        reason: MissingReason,
        problem: str,
        path: str,
        status_code: int | None = None,
        retry_after: int = 0,
    ) -> UpstreamError:
        logger.warning("%s %s (%s)", self.label, problem, path)
        return UpstreamError(
            self.provider, reason, f"{self.label} {problem}.", status_code, retry_after
        )


def pause_seconds(retry_after: str) -> int:
    """Seconds to wait before asking again, or 0 if the provider did not give a number."""
    return min(int(retry_after), LONGEST_PAUSE_SECONDS) if retry_after.isdecimal() else 0
