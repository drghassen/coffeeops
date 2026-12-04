import re
from datetime import UTC, datetime
from typing import Annotated, Literal, Self
from uuid import UUID

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_validator,
)

LogLevel = Literal["DEBUG", "INFO", "WARN", "ERROR", "FATAL"]

Environment = Literal[
    "sandbox",
    "development",
    "demo",
    "production",
]

Identifier = Annotated[
    str,
    Field(
        min_length=1,
        max_length=128,
        pattern=r"^[a-z0-9][a-z0-9_.-]*$",
    ),
]

ErrorCode = Annotated[
    str,
    Field(
        min_length=1,
        max_length=128,
        pattern=r"^[A-Z][A-Z0-9_]*$",
    ),
]


class LogEvent(BaseModel):
    """Validated application log event."""

    model_config = ConfigDict(
        strict=True,
        extra="forbid",
        frozen=True,
        str_strip_whitespace=True,
        hide_input_in_errors=True,
        allow_inf_nan=False,
    )

    timestamp: datetime
    level: LogLevel
    service: Identifier
    environment: Environment

    request_id: UUID | None = None

    event: Identifier

    error_code: ErrorCode | None = None

    message: str = Field(
        min_length=1,
        max_length=4096,
    )

    synthetic: bool

    http_status: int | None = Field(
        default=None,
        ge=100,
        le=599,
    )

    duration_ms: float | None = Field(
        default=None,
        ge=0,
    )

    dependency: Identifier | None = None

    exception_type: str | None = Field(
        default=None,
        max_length=256,
    )

    trace_id: str | None = Field(
        default=None,
        pattern=r"^[0-9a-f]{32}$",
    )

    span_id: str | None = Field(
        default=None,
        pattern=r"^[0-9a-f]{16}$",
    )

    @field_validator("timestamp", mode="before")
    @classmethod
    def validate_timestamp_format(cls, value: object) -> object:
        if not isinstance(value, str):
            raise ValueError("Timestamp must be an ISO 8601 string")  # noqa: TRY004

        pattern = (
            r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}"
            r"(?:\.\d{1,9})?(?:Z|[+-]\d{2}:\d{2})$"
        )

        if not re.fullmatch(pattern, value):
            raise ValueError("Invalid timestamp format")

        return datetime.fromisoformat(value)

    @field_validator("timestamp")
    @classmethod
    def normalize_timestamp(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("Timestamp must include a timezone")

        return value.astimezone(UTC)

    @model_validator(mode="after")
    def validate_error_fields(self) -> Self:
        if self.level in {"ERROR", "FATAL"} and self.error_code is None:
            raise ValueError("Error events require an error_code")

        return self

    @property
    def is_error(self) -> bool:
        return self.level in {"ERROR", "FATAL"}


def parse_event(raw_line: str) -> LogEvent:
    """Parse and validate a structured JSON log line."""
    return LogEvent.model_validate_json(raw_line)
