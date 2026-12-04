from fastapi import APIRouter, HTTPException, Response

from coffeeops.api.dependencies import LokiClientDep
from coffeeops.api.log_schemas import (
    HistoricalLogView,
    LogSearchRequest,
    LogSearchResponse,
)
from coffeeops.clients.loki import LokiQueryError, fetch_errors
from coffeeops.repositories.incidents import event_metadata

router = APIRouter(
    prefix="/api/v1/logs",
    tags=["Historical Logs"],
)


@router.post("/search")
def search_logs(
    payload: LogSearchRequest,
    client: LokiClientDep,
    response: Response,
) -> LogSearchResponse:
    """Search a bounded batch of historical error events."""

    response.headers["Cache-Control"] = "no-store"

    try:
        result = fetch_errors(
            client,
            start_ns=int(payload.start_ns),
            end_ns=int(payload.end_ns),
            limit=payload.limit,
        )
    except LokiQueryError:
        raise HTTPException(
            status_code=503,
            detail="Historical log storage unavailable",
        ) from None

    logs: list[HistoricalLogView] = []

    for item in result.events:
        event = item.event

        if payload.scope == "real" and event.synthetic:
            continue

        if payload.scope == "synthetic" and not event.synthetic:
            continue

        if payload.environment is not None and event.environment != payload.environment:
            continue

        if payload.service is not None and event.service != payload.service:
            continue

        logs.append(
            HistoricalLogView.model_validate(
                {
                    **event_metadata(item),
                    "message": event.message,
                    "environment": event.environment,
                    "request_id": (str(event.request_id) if event.request_id is not None else None),
                    "synthetic": event.synthetic,
                }
            )
        )

    return LogSearchResponse(
        received=result.received,
        accepted=len(result.events),
        rejected=result.rejected,
        matched=len(logs),
        limit_reached=result.limit_reached,
        partial=bool(result.rejected or result.limit_reached),
        logs=logs,
    )
