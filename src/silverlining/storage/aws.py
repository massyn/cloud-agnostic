"""Storage on AWS S3. Credentials and region come from the usual AWS settings."""

from collections.abc import Iterator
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
from ..names import check_bucket, check_name
from .base import Storage

_DENIED = {
    "403",
    "AccessDenied",
    "AllAccessDisabled",
    "ExpiredToken",
    "InvalidAccessKeyId",
    "InvalidToken",
    "KMS.AccessDeniedException",
    "SignatureDoesNotMatch",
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
        if code in ("NoSuchKey", "NoSuchBucket", "404"):
            raise NotFoundError(f"Not found: {what}") from err
        if code in _DENIED:
            raise AccessDeniedError(f"Access denied: {what}") from err
        raise SilverliningError(f"S3 error on {what}: {err}") from err
    except _NO_CREDENTIALS as err:
        raise AccessDeniedError(f"No usable AWS credentials for {what}: {err}") from err
    except NoRegionError as err:
        raise ConfigError("No AWS region is set, for example in AWS_REGION") from err
    except BotoCoreError as err:
        raise SilverliningError(f"S3 error on {what}: {err}") from err
    except ValueError as err:  # botocore raises this for a malformed AWS_ENDPOINT_URL.
        raise ConfigError(f"Bad AWS setting while on {what}: {err}") from err


class S3Storage(Storage):
    def __init__(self, rest: str) -> None:
        bucket, _, prefix = rest.partition("/")
        if not bucket:
            raise ConfigError("s3:// needs a bucket, for example s3://my-bucket")
        prefix = prefix.strip("/")
        try:
            check_bucket(bucket)
            if prefix:
                check_name(prefix)
        except InvalidNameError as err:
            raise ConfigError(f"Bad s3:// setting: {err}") from err
        self._default = (bucket, f"{prefix}/" if prefix else "")
        with _errors("creating the S3 client"):
            self._client = boto3.client("s3")

    def _location(self, bucket: str | None) -> tuple[str, str]:
        """Return the bucket and key prefix. The default's prefix does not apply elsewhere."""
        return self._default if bucket is None else (bucket, "")

    def _read(self, location: tuple[str, str], name: str) -> bytes:
        bucket, prefix = location
        with _errors(f"s3://{bucket}/{prefix}{name}"):
            return self._client.get_object(Bucket=bucket, Key=prefix + name)["Body"].read()

    def _write(self, location: tuple[str, str], name: str, data: bytes) -> None:
        bucket, prefix = location
        with _errors(f"s3://{bucket}/{prefix}{name}"):
            self._client.put_object(Bucket=bucket, Key=prefix + name, Body=data)

    def _delete(self, location: tuple[str, str], name: str) -> None:
        bucket, prefix = location
        with _errors(f"s3://{bucket}/{prefix}{name}"):
            self._client.delete_object(Bucket=bucket, Key=prefix + name)

    def _list(self, location: tuple[str, str], prefix: str) -> list[str]:
        bucket, base = location
        with _errors(f"s3://{bucket}/{base}{prefix}"):
            pages = self._client.get_paginator("list_objects_v2").paginate(
                Bucket=bucket, Prefix=base + prefix
            )
            # Keys ending in "/" are the empty "folders" the S3 console creates.
            return [
                item["Key"][len(base) :]
                for page in pages
                for item in page.get("Contents", [])
                if not item["Key"].endswith("/")
            ]
