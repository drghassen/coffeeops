import hashlib
import json
from collections import defaultdict
from collections.abc import Iterable

from coffeeops.clients.loki import LokiEvent
from coffeeops.models.event import LogEvent

FINGERPRINT_VERSION = "v1"


def fingerprint(event: LogEvent) -> str:
    """Generate a stable fingerprint for an error category."""

    if not event.is_error:
        raise ValueError("Fingerprint requires an error event")

    identity = [
        FINGERPRINT_VERSION,
        event.environment,
        event.service,
        event.event,
        event.error_code,
        event.synthetic,
    ]

    canonical = json.dumps(
        identity,
        separators=(",", ":"),
        ensure_ascii=True,
    )

    digest = hashlib.sha256(canonical.encode("utf-8")).hexdigest()

    return f"{FINGERPRINT_VERSION}:{digest}"


def group_errors(
    events: Iterable[LokiEvent],
) -> dict[str, tuple[LokiEvent, ...]]:
    """Group equivalent error events by fingerprint."""

    groups: dict[str, list[LokiEvent]] = defaultdict(list)

    for item in events:
        key = fingerprint(item.event)
        groups[key].append(item)

    return {
        key: tuple(sorted(items, key=lambda item: item.timestamp_ns))
        for key, items in sorted(groups.items())
    }
