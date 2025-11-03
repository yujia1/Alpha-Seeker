"""Shared FastAPI dependencies for settings and services."""

from typing import Annotated
from fastapi import Depends

from .config import Settings, get_settings
from .ib_service import IBService


def get_ib_service(settings: Annotated[Settings, Depends(get_settings)]) -> IBService:
    """Provide the IB service singleton for endpoints and services.

    Parameters
    ----------
    settings:
        Application settings for configuring the service.
    """

    # Singleton per-process; IBService manages its own lazy connection.
    return IBService(settings=settings)


