"""Storage: read, write, list and delete files as bytes."""

from ..errors import ConfigError
from ..urls import split_url
from .base import Storage

__all__ = ["Storage", "open_storage"]


def open_storage(url: str) -> Storage:
    """Return the storage backend that *url* names, importing only that backend."""
    scheme, rest = split_url(url)
    if scheme == "file":
        from .local import LocalStorage

        return LocalStorage(rest)
    if scheme == "s3":
        try:
            from .aws import S3Storage
        except ImportError as err:
            raise ConfigError("s3:// needs boto3: pip install silverlining[aws]") from err
        return S3Storage(rest)
    raise ConfigError(f"No storage backend for {scheme}://. Supported: file://, s3://")
