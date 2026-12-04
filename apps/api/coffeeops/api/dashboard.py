import sqlite3
from typing import Literal

from fastapi import APIRouter, HTTPException

from coffeeops.api.dependencies import RepositoryDep
from coffeeops.api.schemas import SummaryView
from coffeeops.models.event import Environment

router = APIRouter(
    prefix="/api/v1",
    tags=["Dashboard"],
)

Scope = Literal["real", "synthetic", "all"]


@router.get("/summary")
def get_summary(
    repository: RepositoryDep,
    scope: Scope = "real",
    environment: Environment | None = None,
) -> SummaryView:
    synthetic = {
        "real": False,
        "synthetic": True,
        "all": None,
    }[scope]

    try:
        counts = repository.summarize(
            environment=environment,
            synthetic=synthetic,
        )
    except sqlite3.Error:
        raise HTTPException(
            status_code=503,
            detail="Incident storage unavailable",
        ) from None

    return SummaryView.model_validate(
        {
            **counts,
            "scope": scope,
            "environment": environment,
        }
    )
