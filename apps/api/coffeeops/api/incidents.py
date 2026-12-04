import sqlite3
from typing import Annotated

from fastapi import APIRouter, HTTPException, Path, Query

from coffeeops.api.dependencies import LokiClientDep, RepositoryDep
from coffeeops.api.schemas import (
    IncidentView,
    RefreshRequest,
    RefreshResponse,
    StatusRequest,
)
from coffeeops.clients.loki import LokiQueryError
from coffeeops.services.incidents import (
    IncompleteBatchError,
    refresh_incidents,
)

router = APIRouter(
    prefix="/api/v1/incidents",
    tags=["Incidents"],
)

IncidentId = Annotated[
    str,
    Path(pattern=r"^inc-v1-[a-f0-9]{64}$"),
]


@router.get("")
def list_incidents(
    repository: RepositoryDep,
    limit: Annotated[int, Query(ge=1, le=100)] = 100,
) -> list[IncidentView]:
    try:
        records = repository.list_incidents(limit=limit)
    except sqlite3.Error:
        raise HTTPException(
            status_code=503,
            detail="Incident storage unavailable",
        ) from None

    return [IncidentView.from_record(record) for record in records]


@router.post("/refresh")
def refresh(
    payload: RefreshRequest,
    repository: RepositoryDep,
    client: LokiClientDep,
) -> RefreshResponse:
    try:
        result = refresh_incidents(
            client,
            repository,
            start_ns=int(payload.start_ns),
            end_ns=int(payload.end_ns),
            limit=payload.limit,
        )

    except LokiQueryError:
        raise HTTPException(
            status_code=503,
            detail="Loki unavailable or invalid response",
        ) from None

    except IncompleteBatchError:
        raise HTTPException(
            status_code=409,
            detail="Incomplete log batch; analysis rejected",
        ) from None

    except sqlite3.Error:
        raise HTTPException(
            status_code=503,
            detail="Incident storage unavailable",
        ) from None

    return RefreshResponse(
        received_events=result.received,
        incident_count=result.incident_count,
        incidents=[IncidentView.from_record(record) for record in result.records],
    )


@router.get("/{incident_id}")
def get_incident(
    incident_id: IncidentId,
    repository: RepositoryDep,
) -> IncidentView:
    try:
        record = repository.get(incident_id)

    except sqlite3.Error:
        raise HTTPException(
            status_code=503,
            detail="Incident storage unavailable",
        ) from None

    if record is None:
        raise HTTPException(
            status_code=404,
            detail="Incident not found",
        )

    return IncidentView.from_record(record)


@router.patch("/{incident_id}/status")
def update_status(
    incident_id: IncidentId,
    payload: StatusRequest,
    repository: RepositoryDep,
) -> IncidentView:
    try:
        record = repository.set_status(
            incident_id,
            payload.status,
        )

    except KeyError:
        raise HTTPException(
            status_code=404,
            detail="Incident not found",
        ) from None

    except sqlite3.Error:
        raise HTTPException(
            status_code=503,
            detail="Incident storage unavailable",
        ) from None

    return IncidentView.from_record(record)
