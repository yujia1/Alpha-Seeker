"""Application configuration using Pydantic BaseSettings.

This module loads environment variables and exposes a strongly-typed
`Settings` object for dependency injection across the app.
"""

from functools import lru_cache
from pydantic import BaseModel, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime settings loaded from environment or `.env` file.

    Attributes
    ----------
    ib_host: str
        Interactive Brokers host address.
    ib_port: int
        Interactive Brokers API port (7497 for TWS, 4002 for Gateway).
    ib_client_id: int
        Client ID used to identify this app's API session.
    app_mock_mode: bool
        If true, the app will not perform live IB requests and
        will return canned data for market endpoints.
    """

    ib_host: str = Field(default="127.0.0.1", alias="IB_HOST")
    ib_port: int = Field(default=7497, alias="IB_PORT")
    ib_client_id: int = Field(default=27, alias="IB_CLIENT_ID")
    app_mock_mode: bool = Field(default=False, alias="APP_MOCK_MODE")
    polygon_api_key: str | None = Field(default=None, alias="POLYGON_API_KEY")
    polygon_redis_url: str | None = Field(default=None, alias="POLYGON_REDIS_URL")
    data_source: str = Field(default="polygon", alias="DATA_SOURCE")

    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )


class AppInfo(BaseModel):
    """Basic app metadata returned by health and diagnostics endpoints."""

    name: str = "AlphaSeeker API"
    version: str = "0.1.0"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached settings instance.

    Using an LRU cache ensures we don't repeatedly parse environment files.
    """

    return Settings()  # type: ignore[arg-type]


