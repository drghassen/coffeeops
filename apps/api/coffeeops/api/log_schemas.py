from typing import Literal

from pydantic import BaseModel

from coffeeops.api.schemas import EventView, RefreshRequest
from coffeeops.models.event import Environment, Identifier


class LogSearchRequest(RefreshRequest):
    scope: Literal["real", "synthetic", "all"] = "real"
    environment: Environment | None = None
    service: Identifier | None = None


class HistoricalLogView(EventView):
    message: str
    environment: Environment
    request_id: str | None
    synthetic: bool


class LogSearchResponse(BaseModel):
    received: int
    accepted: int
    rejected: int
    matched: int
    limit_reached: bool
    partial: bool
    logs: list[HistoricalLogView]
