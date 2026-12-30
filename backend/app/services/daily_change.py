"""Turns raw provider data into quotes.

Stock: latest price against the close of the previous trading day.
Coin: latest price against the price 24 hours earlier.
"""

import sys
from datetime import UTC, date, datetime, timedelta, tzinfo
from zoneinfo import ZoneInfo

from app.models.assets import MissingReason
from app.models.watchlists import ChangeBasis, MissingData, Quote

DAY = timedelta(hours=24)
# History points are an hour apart, so without gaps one is within 30 minutes of any time.
HISTORY_TOLERANCE = timedelta(hours=1)


def stock_quote(chart: dict) -> Quote:
    meta = chart["meta"]
    timezone = exchange_timezone(meta.get("exchangeTimezoneName"))
    latest_at = to_datetime(meta.get("regularMarketTime"), timezone or UTC)
    previous, previous_date = None, None
    if timezone and latest_at:
        previous, previous_date = previous_close(chart, latest_at.date(), timezone)
    return build_quote(
        ChangeBasis.PREVIOUS_CLOSE,
        currency=text(meta.get("currency")),
        latest=positive_number(meta.get("regularMarketPrice")),
        latest_at=latest_at,
        previous=previous,
        previous_close_date=previous_date,
    )


def previous_close(
    chart: dict, latest_date: date, timezone: tzinfo
) -> tuple[float | None, date | None]:
    match chart:
        case {
            "timestamp": list() as timestamps,
            "indicators": {"quote": [{"close": list() as closes}, *_]},
        } if len(timestamps) == len(closes):
            times = [to_datetime(timestamp, timezone) for timestamp in timestamps]
        case _:
            return None, None
    if None in times:
        return None, None  # the undated bar could be the one we need

    earlier = [
        (time, close)
        for time, close in zip(times, closes, strict=True)
        if time.date() < latest_date
    ]
    if not earlier:
        return None, None
    time, close = max(earlier, key=lambda bar: bar[0])
    # If this close is missing, an older bar would give a change over several days.
    price = positive_number(close)
    return price, time.date() if price is not None else None


def coin_quote(row: dict) -> Quote:
    """Quote from a /coins/markets row."""
    latest = positive_number(row.get("current_price"))
    latest_at = parse_iso(row.get("last_updated"))
    change = number(row.get("price_change_24h"))
    previous = None
    if latest is not None and latest_at and change is not None:
        previous = positive_number(latest - change)
    return build_quote(
        ChangeBasis.ROLLING_24H,
        currency="USD",
        latest=latest,
        latest_at=latest_at,
        previous=previous,
        previous_at=latest_at - DAY if previous is not None else None,
    )


def coin_quote_from_history(points: list) -> Quote:
    """Quote from hourly /market_chart points."""
    prices = {}
    for point in points:
        match point:
            case [milliseconds, value]:
                milliseconds, price = number(milliseconds), positive_number(value)
                if milliseconds is not None and price is not None:
                    time = to_datetime(milliseconds / 1000, UTC)
                    if time:
                        prices[time] = price

    latest_at = max(prices, default=None)
    previous_at = None
    if latest_at:
        target = latest_at - DAY
        nearest = min(prices, key=lambda time: abs(time - target))
        if abs(nearest - target) <= HISTORY_TOLERANCE:
            previous_at = nearest
    return build_quote(
        ChangeBasis.ROLLING_24H,
        currency="USD",
        latest=prices.get(latest_at),
        latest_at=latest_at,
        previous=prices.get(previous_at),
        previous_at=previous_at,
    )


def empty_quote(basis: ChangeBasis, reason: MissingReason, message: str) -> Quote:
    return Quote(
        currency=None,
        latest_price=None,
        latest_price_at=None,
        previous_price=None,
        previous_price_at=None,
        previous_close_date=None,
        change_percent=None,
        change_basis=basis,
        missing=MissingData(reason=reason, message=message),
    )


def build_quote(
    basis: ChangeBasis,
    *,
    currency: str | None,
    latest: float | None,
    latest_at: datetime | None,
    previous: float | None,
    previous_at: datetime | None = None,
    previous_close_date: date | None = None,
) -> Quote:
    change = None
    if latest is not None and previous is not None:
        change = (latest - previous) / previous * 100

    missing = None
    if latest is None:
        missing = MissingData(
            reason=MissingReason.LATEST_PRICE_MISSING,
            message="The provider sent no usable latest price.",
        )
    elif latest_at is None:
        missing = MissingData(
            reason=MissingReason.LATEST_PRICE_UNDATED,
            message="The provider did not say when the latest price is from, "
            "so there is no daily change.",
        )
    elif previous is None:
        missing = MissingData(
            reason=MissingReason.PREVIOUS_PRICE_MISSING,
            message="The provider sent no usable previous price, so there is no daily change.",
        )
    elif currency is None:
        missing = MissingData(
            reason=MissingReason.CURRENCY_MISSING,
            message="The provider did not say which currency the prices are in.",
        )

    return Quote(
        currency=currency,
        latest_price=latest,
        latest_price_at=latest_at if latest is not None else None,
        previous_price=previous,
        previous_price_at=previous_at,
        previous_close_date=previous_close_date,
        change_percent=change,
        change_basis=basis,
        missing=missing,
    )


def number(value) -> float | None:
    """A finite float, or None. Python counts True as an int, and its JSON parser accepts NaN."""
    if isinstance(value, bool) or not isinstance(value, int | float):
        return None
    return float(value) if abs(value) <= sys.float_info.max else None


def positive_number(value) -> float | None:
    value = number(value)
    return value if value is not None and value > 0 else None


def text(value) -> str | None:
    return value if isinstance(value, str) and value else None


def to_datetime(seconds, timezone: tzinfo) -> datetime | None:
    seconds = positive_number(seconds)
    if seconds is None:
        return None
    try:
        return datetime.fromtimestamp(seconds, timezone)
    except (ValueError, OverflowError, OSError):
        return None


def parse_iso(value) -> datetime | None:
    try:
        parsed = datetime.fromisoformat(value)
    except (TypeError, ValueError):
        return None
    # Going through a timestamp rejects placeholders such as 0001-01-01.
    return to_datetime(parsed.timestamp(), UTC) if parsed.tzinfo else None


def exchange_timezone(name) -> ZoneInfo | None:
    try:
        return ZoneInfo(name)
    except (TypeError, ValueError, KeyError, OSError):  # an unknown name is a KeyError
        return None
