import secrets
from typing import Annotated

from fastapi import HTTPException, Request, Security
from fastapi.security import (
    HTTPAuthorizationCredentials,
    HTTPBearer,
)

bearer_scheme = HTTPBearer(
    auto_error=False,
    scheme_name="OperatorToken",
)


def require_operator(
    request: Request,
    credentials: Annotated[
        HTTPAuthorizationCredentials | None,
        Security(bearer_scheme),
    ],
) -> None:
    """Require a valid operator bearer token."""

    expected = request.app.state.settings.api_token.get_secret_value()

    if credentials is None or not secrets.compare_digest(
        credentials.credentials.encode("utf-8"),
        expected.encode("utf-8"),
    ):
        raise HTTPException(
            status_code=401,
            detail="Authentication required",
            headers={"WWW-Authenticate": "Bearer"},
        )
