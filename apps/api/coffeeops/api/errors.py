from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse


async def validation_error(
    _request: Request,
    _exc: RequestValidationError,
) -> JSONResponse:
    """Return a sanitized request validation error."""

    return JSONResponse(
        status_code=422,
        content={
            "detail": [
                {
                    "loc": ["request"],
                    "msg": "Invalid request parameters",
                    "type": "validation_error",
                }
            ]
        },
    )
