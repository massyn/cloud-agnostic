"""The calls every secrets backend provides, and the checks they share."""

from abc import ABC, abstractmethod

from ..names import check_secret_name, check_secret_value


class Secrets(ABC):
    """Named secret strings under one location."""

    def get(self, name: str) -> str:
        """Return the secret. Raises ``NotFoundError`` if there is no such secret."""
        return self._get(check_secret_name(name))

    def set(self, name: str, value: str) -> None:
        """Create the secret, or replace its value."""
        self._set(check_secret_name(name), check_secret_value(value))

    def delete(self, name: str) -> None:
        """Remove the secret. It is not an error if there is no such secret."""
        self._delete(check_secret_name(name))

    @abstractmethod
    def _get(self, name: str) -> str: ...

    @abstractmethod
    def _set(self, name: str, value: str) -> None: ...

    @abstractmethod
    def _delete(self, name: str) -> None: ...
