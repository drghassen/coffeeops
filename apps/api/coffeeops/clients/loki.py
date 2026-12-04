from dataclasses import dataclass
from typing import Literal

import httpx
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from coffeeops.models.event import LogEvent, parse_event

ERROR_SELECTOR = '{job="coffeeops",level=~"ERROR|FATAL"}'

MAX_LIMIT = 1000
MAX_RANGE_NS = 7 * 24 * 60 * 60 * 1_000_000_000


class LokiQueryError(RuntimeError):
    """Loki request or response failure."""


class LokiStream(BaseModel):
    model_config = ConfigDict(strict=True)

    stream: dict[str, str]
    values: list[list[str]]


class LokiData(BaseModel):
    model_config = ConfigDict(strict=True)

    result_type: Literal["streams"] = Field(alias="resultType")
    result: list[LokiStream]


class LokiResponse(BaseModel):
    model_config = ConfigDict(strict=True)

    status: Literal["success"]
    data: LokiData


@dataclass(frozen=True, slots=True)
class LokiEvent:
    timestamp_ns: int
    event: LogEvent


@dataclass(frozen=True, slots=True)
class QueryResult:
    events: tuple[LokiEvent, ...]
    received: int
    rejected: int
    limit_reached: bool


def fetch_errors(
    client: httpx.Client,
    start_ns: int,
    end_ns: int,
    limit: int = MAX_LIMIT,
) -> QueryResult:
    """Fetch and validate a bounded batch of error events."""

    if start_ns < 0 or end_ns <= start_ns:
        raise ValueError("Invalid query time range")

    if end_ns - start_ns > MAX_RANGE_NS:
        raise ValueError("Query range exceeds seven days")

    if not 1 <= limit <= MAX_LIMIT:
        raise ValueError("Invalid query limit")

    params = {
        "query": ERROR_SELECTOR,
        "start": str(start_ns),
        "end": str(end_ns),
        "limit": str(limit),
        "direction": "forward",
    }

    try:
        response = client.get(
            "/loki/api/v1/query_range",
            params=params,
            timeout=15.0,
        )
        response.raise_for_status()
    except httpx.HTTPError:
        raise LokiQueryError("Loki HTTP request failed") from None

    try:
        payload = LokiResponse.model_validate_json(response.content)
    except ValidationError:
        raise LokiQueryError("Invalid Loki response") from None

    events: list[LokiEvent] = []
    received = 0
    rejected = 0

    for stream in payload.data.result:
        for entry in stream.values:
            received += 1

            try:
                if len(entry) != 2:
                    raise ValueError("Invalid Loki entry")

                timestamp_raw, raw_line = entry

                if not timestamp_raw.isascii() or not timestamp_raw.isdigit():
                    raise ValueError("Invalid Loki timestamp")

                timestamp_ns = int(timestamp_raw)

                if not start_ns <= timestamp_ns < end_ns:
                    raise ValueError("Timestamp outside query range")

                event = parse_event(raw_line)

                if not event.is_error:
                    raise ValueError("Unexpected log level")

                expected_labels = {
                    "job": "coffeeops",
                    "service_name": event.service,
                    "environment": event.environment,
                    "level": event.level,
                }

                if any(stream.stream.get(key) != value for key, value in expected_labels.items()):
                    raise ValueError("Stream labels mismatch")

                events.append(
                    LokiEvent(
                        timestamp_ns=timestamp_ns,
                        event=event,
                    )
                )

            except (ValueError, ValidationError):
                rejected += 1

    return QueryResult(
        events=tuple(sorted(events, key=lambda item: item.timestamp_ns)),
        received=received,
        rejected=rejected,
        limit_reached=received >= limit,
    )
