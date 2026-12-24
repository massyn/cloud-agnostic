"""Cloud-agnostic services for Python apps. This version supports local disk storage only."""

from pathlib import Path

__version__ = "0.0.1"
__all__ = ["read", "write"]


def _local_path(target: str) -> Path:
    """Return *target* as a path, refusing URLs for backends that do not exist yet."""
    if "://" in target:
        raise ValueError(f"Only local paths are supported in {__version__}: {target}")
    return Path(target)


def write(target: str, data: bytes) -> None:
    """Write *data* to *target*, creating parent folders."""
    path = _local_path(target)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)


def read(target: str) -> bytes:
    """Return the contents of *target*."""
    return _local_path(target).read_bytes()
