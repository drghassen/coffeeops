from pathlib import Path

from pydantic import AnyHttpUrl, Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """CoffeeOps runtime configuration."""

    model_config = SettingsConfigDict(
        env_prefix="COFFEEOPS_",
        frozen=True,
        hide_input_in_errors=True,
        secrets_dir=("/run/secrets" if Path("/run/secrets").is_dir() else None),
    )

    db_path: Path
    loki_url: AnyHttpUrl = "http://127.0.0.1:3100"
    api_token: SecretStr = Field(min_length=32)
