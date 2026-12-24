"""Rules for names and values, the same on every backend so that an app stays portable."""

import re

from .errors import InvalidNameError, InvalidValueError

# Local writes use temporary files with this ending, so no file may take it.
TEMPORARY_SUFFIX = ".silverlining-tmp"

# What every secrets service accepts. Azure Key Vault is the strictest, and
# ignores case, so capitals are refused rather than meaning different things on different clouds.
_SECRET_NAME = re.compile(r"[a-z0-9-]{1,127}")
_SECRET_VALUE_BYTES = 4096  # The SSM standard parameter limit, the smallest of any backend.

_BUCKET_NAME = re.compile(r"[a-z0-9][a-z0-9._-]*")
_NAME_BYTES = 1024  # The S3 key limit.
# Characters and names that Windows cannot store, or stores as something else.
_BAD_CHARACTERS = re.compile(r'[\x00-\x1f\x7f<>:"|?*\\]')
_DEVICE_NAME = re.compile(r"(con|prn|aux|nul|com[1-9]|lpt[1-9])(\..*)?", re.IGNORECASE)


def _bad_part(part: str) -> bool:
    return (
        part in ("", ".", "..")
        or part.endswith((".", " ", TEMPORARY_SUFFIX))
        or _DEVICE_NAME.fullmatch(part) is not None
    )


def check_name(name: str) -> str:
    """Return *name* if every backend can store it, unchanged, under that name."""
    if not isinstance(name, str):
        raise TypeError(f"A name must be str, not {type(name).__name__}")
    try:
        length = len(name.encode())
    except UnicodeEncodeError as err:
        raise InvalidNameError(f"Not valid Unicode: {name!r}") from err
    if length > _NAME_BYTES or _BAD_CHARACTERS.search(name) or any(map(_bad_part, name.split("/"))):
        raise InvalidNameError(f"Not a valid name: {name!r}")
    return name


def check_prefix(prefix: str) -> str:
    """Return *prefix* if it could be the start of a valid name. It may be empty."""
    if prefix:
        check_name(prefix + "x")
    return prefix


def check_bucket(bucket: str) -> str:
    """Return *bucket* if it is a plain name, not a path or a URL."""
    if not _BUCKET_NAME.fullmatch(bucket) or _bad_part(bucket):
        raise InvalidNameError(
            f"A bucket is lowercase letters, digits, '.', '_' and '-': {bucket!r}"
        )
    return bucket


def check_secret_name(name: str) -> str:
    """Return *name* if it is up to 127 lowercase letters, digits and hyphens."""
    if not _SECRET_NAME.fullmatch(name):
        # The name is left out: with the arguments swapped, it would be the secret itself.
        raise InvalidNameError("A secret name is up to 127 lowercase letters, digits and hyphens")
    return name


def check_secret_value(value: str) -> str:
    """Return *value* if every secrets backend can hold it."""
    if not isinstance(value, str):
        raise TypeError(f"value must be str, not {type(value).__name__}")
    try:
        length = len(value.encode())
    except UnicodeEncodeError:
        raise InvalidValueError("A secret value must be valid Unicode") from None
    if not 0 < length <= _SECRET_VALUE_BYTES:
        raise InvalidValueError(f"A secret value is 1 to {_SECRET_VALUE_BYTES} bytes")
    if "{{" in value:
        raise InvalidValueError("A secret value cannot contain '{{', which AWS reserves")
    return value
