"""The errors every backend raises, so an app never has to catch a vendor SDK's exceptions.

Where a vendor error is the cause it stays attached (``__cause__``) for debugging.
"""


class SilverliningError(Exception):
    """Base class. Raised as it is for failures with no more specific class."""


class ConfigError(SilverliningError):
    """A setting is missing, wrong, or names something that is not supported."""


class InvalidNameError(SilverliningError, ValueError):
    """A file, secret or bucket name that is not allowed."""


class InvalidValueError(SilverliningError, ValueError):
    """A secret value that not every backend could hold."""


class NotFoundError(SilverliningError):
    """The file, bucket or secret does not exist."""


class AccessDeniedError(SilverliningError):
    """The credentials or key in use are missing, wrong, expired or do not allow the call."""
