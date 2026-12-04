from typing import Annotated

import httpx
from fastapi import Depends, Request

from coffeeops.repositories.incidents import IncidentRepository


def get_repository(request: Request) -> IncidentRepository:
    return request.app.state.repository


def get_loki_client(request: Request) -> httpx.Client:
    return request.app.state.loki_client


RepositoryDep = Annotated[
    IncidentRepository,
    Depends(get_repository),
]

LokiClientDep = Annotated[
    httpx.Client,
    Depends(get_loki_client),
]
