"""Secrets in an encrypted local file, for development and demos.

The passphrase comes from ``SILVERLINING_SECRETS_KEY``. Use a long, random one: it is all that protects
a copied file. Writers take turns through a ``.lock`` file beside it.
"""

import base64
import hashlib
import json
import os
from collections.abc import Iterator
from contextlib import contextmanager

from cryptography.fernet import Fernet, InvalidToken

from ..errors import AccessDeniedError, ConfigError, NotFoundError, SilverliningError
from ..files import atomic_write, locked, when_free
from ..urls import local_path
from .base import Secrets

KEY_VARIABLE = "SILVERLINING_SECRETS_KEY"
# A new version is needed to change how the key is derived. These settings are never read from the file.
FORMAT_VERSION = 1


class LocalSecrets(Secrets):
    def __init__(self, rest: str) -> None:
        self._path = local_path(rest)
        self._passphrase = os.environ.get(KEY_VARIABLE, "")
        if not self._passphrase:
            raise ConfigError(f"file:// secrets need a passphrase in {KEY_VARIABLE}")

    def _cipher(self, salt: bytes) -> Fernet:
        key = hashlib.scrypt(self._passphrase.encode(), salt=salt, n=2**14, r=8, p=5, dklen=32)
        return Fernet(base64.urlsafe_b64encode(key))

    def _load(self) -> dict[str, str]:
        try:
            envelope = json.loads(when_free(lambda: self._path.read_text(encoding="utf-8")))
            if envelope["version"] != FORMAT_VERSION:
                raise SilverliningError(f"{self._path} is in a format this version cannot read")
            cipher = self._cipher(base64.b64decode(envelope["salt"]))
            return json.loads(cipher.decrypt(envelope["data"].encode()))
        except FileNotFoundError:
            return {}
        except InvalidToken as err:
            raise AccessDeniedError(
                f"Wrong {KEY_VARIABLE} for {self._path}, or it is damaged"
            ) from err
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as err:
            raise SilverliningError(f"Cannot read the secrets file {self._path}: {err}") from err

    def _save(self, values: dict[str, str]) -> None:
        salt = os.urandom(16)
        envelope = {
            "version": FORMAT_VERSION,
            "salt": base64.b64encode(salt).decode(),
            "data": self._cipher(salt).encrypt(json.dumps(values).encode()).decode(),
        }
        atomic_write(self._path, json.dumps(envelope).encode(), mode=0o600)

    @contextmanager
    def _changing(self) -> Iterator[None]:
        """Stop other writers between reading the file and replacing it."""
        try:
            with locked(self._path):
                yield
        except OSError as err:
            raise SilverliningError(f"Cannot write the secrets file {self._path}: {err}") from err

    def _get(self, name: str) -> str:
        values = self._load()
        if name not in values:
            raise NotFoundError(f"No secret called {name!r} in {self._path}")
        return values[name]

    def _set(self, name: str, value: str) -> None:
        with self._changing():
            self._save({**self._load(), name: value})

    def _delete(self, name: str) -> None:
        with self._changing():
            values = self._load()
            if values.pop(name, None) is not None:
                self._save(values)
