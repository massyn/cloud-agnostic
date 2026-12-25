"""Secrets on AWS, in SSM Parameter Store or Secrets Manager.

Credentials and region come from the usual AWS settings.
"""

import time
from collections.abc import Callable, Iterator
from contextlib import contextmanager

import boto3
from botocore.exceptions import (
    BotoCoreError,
    ClientError,
    CredentialRetrievalError,
    NoCredentialsError,
    NoRegionError,
    PartialCredentialsError,
    SSOError,
    TokenRetrievalError,
)

from ..errors import (
    AccessDeniedError,
    ConfigError,
    InvalidNameError,
    NotFoundError,
    SilverliningError,
)
from ..names import check_name
from .base import Secrets

# How long to wait for Secrets Manager to show a restore. Its reads lag behind its writes.
_SETTLE_SECONDS = 20.0

_DENIED = {
    "AccessDeniedException",
    "ExpiredTokenException",
    "IncompleteSignature",
    "InvalidSignatureException",
    "KMSAccessDeniedException",
    "UnrecognizedClientException",
}
_NO_CREDENTIALS = (
    CredentialRetrievalError,
    NoCredentialsError,
    PartialCredentialsError,
    SSOError,
    TokenRetrievalError,
)


@contextmanager
def _errors(what: str) -> Iterator[None]:
    try:
        yield
    except ClientError as err:
        code = err.response.get("Error", {}).get("Code")
        if code in ("ParameterNotFound", "ResourceNotFoundException"):
            raise NotFoundError(f"Not found: {what}") from err
        if code in _DENIED:
            raise AccessDeniedError(f"Access denied: {what}") from err
        raise SilverliningError(f"AWS error on {what}: {err}") from err
    except _NO_CREDENTIALS as err:
        raise AccessDeniedError(f"No usable AWS credentials for {what}: {err}") from err
    except NoRegionError as err:
        raise ConfigError("No AWS region is set, for example in AWS_REGION") from err
    except BotoCoreError as err:
        raise SilverliningError(f"AWS error on {what}: {err}") from err
    except ValueError as err:  # botocore raises this for a malformed AWS_ENDPOINT_URL.
        raise ConfigError(f"Bad AWS setting while on {what}: {err}") from err


def _path(scheme: str, rest: str) -> str:
    """Return the path of a secrets URL without its outer slashes. It may be empty."""
    if not rest.startswith("/"):
        raise ConfigError(f"{scheme} needs three slashes and a path, for example {scheme}:///app/")
    path = rest.strip("/")
    if path:
        try:
            check_name(path)
        except InvalidNameError as err:
            raise ConfigError(f"Bad {scheme}:// path: {err}") from err
        if " " in path:
            raise ConfigError(f"A {scheme}:// path cannot contain spaces: {path!r}")
    return path


class SsmSecrets(Secrets):
    def __init__(self, rest: str) -> None:
        path = _path("ssm", rest)
        self._prefix = f"/{path}/" if path else "/"
        with _errors("creating the Parameter Store client"):
            self._client = boto3.client("ssm")

    def _get(self, name: str) -> str:
        parameter = self._prefix + name
        with _errors(parameter):
            response = self._client.get_parameter(Name=parameter, WithDecryption=True)
            return response["Parameter"]["Value"]

    def _set(self, name: str, value: str) -> None:
        parameter = self._prefix + name
        with _errors(parameter):
            self._client.put_parameter(
                Name=parameter, Value=value, Type="SecureString", Overwrite=True
            )

    def _delete(self, name: str) -> None:
        parameter = self._prefix + name
        try:
            with _errors(parameter):
                self._client.delete_parameter(Name=parameter)
        except NotFoundError:
            return  # Already gone, which is what was asked for.


class SecretsManagerSecrets(Secrets):
    """Secrets Manager, made to behave like the other backends.

    Delete keeps the AWS recovery window (30 days). Until it ends the secret reads as not found,
    and setting it again restores it first.

    AWS is eventually consistent here: a change can take a few seconds to show everywhere. A restore
    is waited for, because until it shows, the secret reads as deleted.
    """

    def __init__(self, rest: str) -> None:
        path = _path("secretsmanager", rest)
        self._prefix = f"{path}/" if path else ""
        with _errors("creating the Secrets Manager client"):
            self._client = boto3.client("secretsmanager")

    def _scheduled_for_deletion(self, secret: str, err: ClientError) -> bool:
        """Say whether *err* happened because the secret is waiting to be deleted."""
        if err.response.get("Error", {}).get("Code") != "InvalidRequestException":
            return False
        return "DeletedDate" in self._client.describe_secret(SecretId=secret)

    def _get(self, name: str) -> str:
        secret = self._prefix + name
        with _errors(secret):
            try:
                response = self._current(
                    secret, lambda: self._client.get_secret_value(SecretId=secret)
                )
            except ClientError as err:
                if self._scheduled_for_deletion(secret, err):
                    raise NotFoundError(f"Not found: {secret} is scheduled for deletion") from err
                raise
        if "SecretString" not in response:
            raise SilverliningError(f"{secret} holds binary data, not a string")
        return response["SecretString"]

    def _current(self, secret: str, call: Callable[[], dict]) -> dict:
        """Run *call*, repeating it while AWS refuses a secret that is not marked for deletion.

        That happens just after a restore, on a server which has not seen it yet.
        """
        deadline = time.monotonic() + _SETTLE_SECONDS
        pause = 0.2
        while True:
            try:
                return call()
            except ClientError as err:
                if err.response.get("Error", {}).get("Code") != "InvalidRequestException":
                    raise
                if self._scheduled_for_deletion(secret, err) or time.monotonic() > deadline:
                    raise
            time.sleep(pause)
            pause = min(pause * 2, 2.0)

    def _wait_until_readable(self, secret: str) -> None:
        """After a restore, wait so that a get straight after this set finds the secret."""
        deadline = time.monotonic() + _SETTLE_SECONDS
        pause = 0.2
        while time.monotonic() < deadline:
            try:
                self._client.get_secret_value(SecretId=secret)
                return
            except ClientError as err:
                if err.response.get("Error", {}).get("Code") != "InvalidRequestException":
                    raise
            time.sleep(pause)
            pause = min(pause * 2, 2.0)

    def _set(self, name: str, value: str) -> None:
        secret = self._prefix + name
        with _errors(secret):
            try:
                self._current(secret, lambda: self._put(secret, value))
            except ClientError as err:
                if err.response.get("Error", {}).get("Code") == "ResourceNotFoundException":
                    self._create(secret, value)
                elif self._scheduled_for_deletion(secret, err):
                    self._restore_and_put(secret, value)
                else:
                    raise

    def _put(self, secret: str, value: str) -> None:
        self._client.put_secret_value(SecretId=secret, SecretString=value)

    def _create(self, secret: str, value: str) -> None:
        try:
            self._client.create_secret(Name=secret, SecretString=value)
        except ClientError as err:
            if err.response.get("Error", {}).get("Code") != "ResourceExistsException":
                raise
            self._put(secret, value)  # Another writer created it first.

    def _restore_and_put(self, secret: str, value: str) -> None:
        self._client.restore_secret(SecretId=secret)
        try:
            self._put(secret, value)
        except (BotoCoreError, ClientError):
            # Delete it again, or the old value would be readable.
            self._client.delete_secret(SecretId=secret)
            raise
        self._wait_until_readable(secret)

    def _delete(self, name: str) -> None:
        secret = self._prefix + name
        try:
            with _errors(secret):
                try:
                    self._current(secret, lambda: self._client.delete_secret(SecretId=secret))
                except ClientError as err:
                    if not self._scheduled_for_deletion(secret, err):
                        raise
        except NotFoundError:
            return  # Already gone, which is what was asked for.
