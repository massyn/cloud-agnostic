"""Run each service's tests against every backend. AWS is faked by moto, never real."""

from collections.abc import Iterator
from pathlib import Path

import boto3
import pytest
from moto import mock_aws
from moto.secretsmanager.exceptions import InvalidRequestException
from moto.secretsmanager.models import SecretsManagerBackend

import silverlining

_moto_put = SecretsManagerBackend.put_secret_value


def _strict_put(self, secret_id, *args, **kwargs):
    """moto lets a deleted secret be written to. AWS refuses with InvalidRequestException."""
    if self._is_valid_identifier(secret_id) and self.secrets[secret_id].is_deleted():
        raise InvalidRequestException("The secret is scheduled for deletion.")
    return _moto_put(self, secret_id, *args, **kwargs)


@pytest.fixture(autouse=True)
def environment(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """Keep real AWS settings and silverlining settings out of every test."""
    for name in ("AWS_PROFILE", "AWS_SESSION_TOKEN", "AWS_ENDPOINT_URL"):
        monkeypatch.delenv(name, raising=False)
    for name in ("SILVERLINING_STORAGE", "SILVERLINING_SECRETS"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("AWS_ACCESS_KEY_ID", "test")
    monkeypatch.setenv("AWS_SECRET_ACCESS_KEY", "test")
    monkeypatch.setenv("AWS_DEFAULT_REGION", "us-east-1")
    monkeypatch.setenv("AWS_SHARED_CREDENTIALS_FILE", str(tmp_path / "none"))
    monkeypatch.setenv("AWS_CONFIG_FILE", str(tmp_path / "none"))
    monkeypatch.setenv("SILVERLINING_SECRETS_KEY", "test-passphrase")


@pytest.fixture
def aws(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    monkeypatch.setattr(SecretsManagerBackend, "put_secret_value", _strict_put)
    with mock_aws():
        yield


@pytest.fixture(params=["file", "s3"])
def storage(request: pytest.FixtureRequest, tmp_path: Path) -> Iterator[silverlining.Storage]:
    """A storage backend with a default bucket, and a second bucket called ``other``."""
    if request.param == "file":
        (tmp_path / "other").mkdir()
        yield silverlining.connect(storage=f"file://{(tmp_path / 'main').as_posix()}").storage
        return
    request.getfixturevalue("aws")
    for bucket in ("main", "other"):
        boto3.client("s3").create_bucket(Bucket=bucket)
    yield silverlining.connect(storage="s3://main/folder").storage


@pytest.fixture(params=["file", "ssm", "secretsmanager"])
def secrets(request: pytest.FixtureRequest, tmp_path: Path) -> silverlining.Secrets:
    if request.param == "file":
        url = f"file://{(tmp_path / 'secrets.enc').as_posix()}"
    else:
        request.getfixturevalue("aws")
        url = f"{request.param}:///app/"
    return silverlining.connect(secrets=url).secrets
