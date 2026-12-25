"""Cloud services for Python apps, chosen by settings rather than code."""

import os

from .errors import (
    AccessDeniedError,
    ConfigError,
    InvalidNameError,
    InvalidValueError,
    NotFoundError,
    SilverliningError,
)
from .secrets import Secrets, open_secrets
from .storage import Storage, open_storage

__version__ = "0.0.2"
__all__ = [
    "AccessDeniedError",
    "Cloud",
    "ConfigError",
    "InvalidNameError",
    "InvalidValueError",
    "NotFoundError",
    "Secrets",
    "SilverliningError",
    "Storage",
    "connect",
]


class Cloud:
    """The services an app is connected to."""

    def __init__(self, *, storage: Storage | None = None, secrets: Secrets | None = None) -> None:
        """Hold the services given. An app's tests can pass their own fakes here."""
        self._storage = storage
        self._secrets = secrets

    @property
    def storage(self) -> Storage:
        if self._storage is None:
            raise ConfigError("Storage is not set: pass storage= or set SILVERLINING_STORAGE")
        return self._storage

    @property
    def secrets(self) -> Secrets:
        if self._secrets is None:
            raise ConfigError("Secrets are not set: pass secrets= or set SILVERLINING_SECRETS")
        return self._secrets


def connect(*, storage: str | None = None, secrets: str | None = None) -> Cloud:
    """Connect each service to the backend its URL names.

    A service left out is read from ``SILVERLINING_STORAGE`` or ``SILVERLINING_SECRETS``. A service
    with no setting raises ``ConfigError`` only when it is used.
    """
    if storage is None:
        storage = os.environ.get("SILVERLINING_STORAGE") or None
    if secrets is None:
        secrets = os.environ.get("SILVERLINING_SECRETS") or None
    return Cloud(
        storage=None if storage is None else open_storage(storage),
        secrets=None if secrets is None else open_secrets(secrets),
    )
