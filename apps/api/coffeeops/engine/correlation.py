from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass
from uuid import UUID

from coffeeops.clients.loki import LokiEvent
from coffeeops.engine.fingerprint import fingerprint

MAX_CORRELATION_WINDOW_NS = 5 * 60 * 1_000_000_000


@dataclass(frozen=True, slots=True)
class CorrelationGroup:
    """Candidate incident containing associated error events."""

    events: tuple[LokiEvent, ...]

    @property
    def request_id(self) -> UUID | None:
        return self.events[0].event.request_id

    @property
    def environment(self) -> str:
        return self.events[0].event.environment

    @property
    def synthetic(self) -> bool:
        return self.events[0].event.synthetic

    @property
    def services(self) -> tuple[str, ...]:
        return tuple(sorted({item.event.service for item in self.events}))

    @property
    def fingerprints(self) -> tuple[str, ...]:
        return tuple(sorted({fingerprint(item.event) for item in self.events}))

    @property
    def first_seen_ns(self) -> int:
        return self.events[0].timestamp_ns

    @property
    def last_seen_ns(self) -> int:
        return self.events[-1].timestamp_ns

    @property
    def duration_ms(self) -> float:
        return (self.last_seen_ns - self.first_seen_ns) / 1_000_000

    @property
    def event_count(self) -> int:
        return len(self.events)

    @property
    def is_multiservice(self) -> bool:
        return len(self.services) > 1


def correlate_events(
    events: Iterable[LokiEvent],
) -> tuple[CorrelationGroup, ...]:
    """Associate error events using request identity and time."""

    buckets: dict[
        tuple[str, bool, UUID],
        list[LokiEvent],
    ] = defaultdict(list)

    groups: list[CorrelationGroup] = []

    for item in events:
        event = item.event

        if not event.is_error:
            raise ValueError("Correlation requires error events")

        if event.request_id is None:
            groups.append(CorrelationGroup(events=(item,)))
            continue

        key = (
            event.environment,
            event.synthetic,
            event.request_id,
        )

        buckets[key].append(item)

    for items in buckets.values():
        ordered = sorted(
            items,
            key=lambda item: item.timestamp_ns,
        )

        current: list[LokiEvent] = []

        for item in ordered:
            if current and item.timestamp_ns - current[0].timestamp_ns > MAX_CORRELATION_WINDOW_NS:
                groups.append(CorrelationGroup(events=tuple(current)))
                current = []

            current.append(item)

        if current:
            groups.append(CorrelationGroup(events=tuple(current)))

    return tuple(
        sorted(
            groups,
            key=lambda group: group.first_seen_ns,
        )
    )
