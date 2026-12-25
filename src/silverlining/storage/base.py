"""The calls every storage backend provides, and the checks they share."""

from __future__ import annotations

import builtins
from abc import ABC, abstractmethod
from typing import Any

from ..names import check_bucket, check_name, check_prefix


class Storage(ABC):
    """Files in a default bucket. Every call takes ``bucket=`` to use another one."""

    def read(self, name: str, *, bucket: str | None = None) -> bytes:
        """Return the contents of *name*. Raises ``NotFoundError`` if there is no such file."""
        return self._read(self._bucket(bucket), check_name(name))

    def write(self, name: str, data: bytes, *, bucket: str | None = None) -> None:
        """Write *data* to *name*, replacing anything already there."""
        if not isinstance(data, (bytes, bytearray, memoryview)):
            raise TypeError(f"data must be bytes, not {type(data).__name__}")
        self._write(self._bucket(bucket), check_name(name), bytes(data))

    def delete(self, name: str, *, bucket: str | None = None) -> None:
        """Remove *name*. It is not an error if there is no such file."""
        self._delete(self._bucket(bucket), check_name(name))

    def list(self, prefix: str = "", *, bucket: str | None = None) -> builtins.list[str]:
        """Return the names that start with *prefix*, sorted."""
        return sorted(self._list(self._bucket(bucket), check_prefix(prefix)))

    def _bucket(self, bucket: str | None) -> Any:
        return self._location(None if bucket is None else check_bucket(bucket))

    @abstractmethod
    def _location(self, bucket: str | None) -> Any:
        """Return this backend's handle for *bucket*, or for the default when it is ``None``."""

    @abstractmethod
    def _read(self, location: Any, name: str) -> bytes: ...

    @abstractmethod
    def _write(self, location: Any, name: str, data: bytes) -> None: ...

    @abstractmethod
    def _delete(self, location: Any, name: str) -> None: ...

    @abstractmethod
    def _list(self, location: Any, prefix: str) -> builtins.list[str]: ...
