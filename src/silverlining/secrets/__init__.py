"""Secrets: get, set and delete."""

from ..errors import ConfigError
from ..urls import split_url
from .base import Secrets

__all__ = ["Secrets", "open_secrets"]


def open_secrets(url: str) -> Secrets:
    """Return the secrets backend that *url* names, importing only that backend."""
    scheme, rest = split_url(url)
    if scheme == "file":
        from .local import LocalSecrets

        return LocalSecrets(rest)
    if scheme == "ssm":
        try:
            from .aws import SsmSecrets
        except ImportError as err:
            raise ConfigError("ssm:// needs boto3: pip install silverlining[aws]") from err
        return SsmSecrets(rest)
    if scheme == "secretsmanager":
        try:
            from .aws import SecretsManagerSecrets
        except ImportError as err:
            raise ConfigError(
                "secretsmanager:// needs boto3: pip install silverlining[aws]"
            ) from err
        return SecretsManagerSecrets(rest)
    raise ConfigError(
        f"No secrets backend for {scheme}://. Supported: file://, ssm://, secretsmanager://"
    )
