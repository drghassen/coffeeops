from dataclasses import dataclass

import httpx

from coffeeops.clients.loki import MAX_LIMIT, fetch_errors
from coffeeops.engine.correlation import correlate_events
from coffeeops.engine.triage import assess_incident
from coffeeops.repositories.incidents import (
    IncidentRecord,
    IncidentRepository,
)


class IncompleteBatchError(RuntimeError):
    """The log batch cannot be safely processed."""


@dataclass(frozen=True, slots=True)
class RefreshResult:
    received: int
    records: tuple[IncidentRecord, ...]

    @property
    def incident_count(self) -> int:
        return len(self.records)


def refresh_incidents(
    client: httpx.Client,
    repository: IncidentRepository,
    start_ns: int,
    end_ns: int,
    limit: int = MAX_LIMIT,
) -> RefreshResult:
    """Fetch, correlate, assess and persist an error batch."""

    result = fetch_errors(
        client,
        start_ns,
        end_ns,
        limit=limit,
    )

    if result.limit_reached:
        raise IncompleteBatchError("Query limit reached; reduce the time range.")

    if result.rejected:
        raise IncompleteBatchError("Invalid events detected in the log batch.")

    groups = correlate_events(result.events)

    assessments = tuple(assess_incident(group) for group in groups)

    records = tuple(repository.save(assessment) for assessment in assessments)

    return RefreshResult(
        received=result.received,
        records=records,
    )
