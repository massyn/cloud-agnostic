"""Read the URL settings that name a backend."""

from pathlib import Path

from .errors import ConfigError


def split_url(url: str) -> tuple[str, str]:
    """Split *url* into its scheme and the rest, raising if it has no scheme."""
    if not isinstance(url, str):
        raise ConfigError(f"A setting must be a URL string, not {type(url).__name__}")
    if url.startswith("arn:"):
        raise ConfigError(f"ARN settings are not supported for this service yet: {url}")
    scheme, separator, rest = url.partition("://")
    if not separator or not scheme:
        raise ConfigError(
            f"{url!r} has no scheme. Use one such as s3:// or ssm://, or file:// for local disk."
        )
    return scheme.lower(), rest


def local_path(rest: str) -> Path:
    """Turn the part of a ``file://`` URL after the scheme into an absolute path.

    ``file://./data`` is relative to the current folder, ``file:///srv/data`` is absolute, and
    ``file:///C:/data`` and ``file://C:/data`` are both the Windows path ``C:/data``.
    """
    if not rest:
        raise ConfigError("file:// needs a path, for example file://./data")
    if len(rest) > 2 and rest[0] == "/" and rest[2] == ":":
        rest = rest[1:]
    try:
        return Path(rest).expanduser().resolve()
    except (OSError, ValueError, RuntimeError) as err:
        raise ConfigError(f"Not a usable path: {rest!r}") from err
