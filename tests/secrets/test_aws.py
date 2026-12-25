"""Behaviour only AWS has."""

import boto3
import pytest
from botocore.exceptions import ClientError

import silverlining


def test_ssm_stores_an_encrypted_parameter(aws):
    silverlining.connect(secrets="ssm:///app/").secrets.set("a", "1")
    parameter = boto3.client("ssm").get_parameter(Name="/app/a")["Parameter"]
    assert parameter["Type"] == "SecureString"


def test_secrets_manager_keeps_a_deleted_secret(aws):
    secrets = silverlining.connect(secrets="secretsmanager:///app/").secrets
    secrets.set("a", "1")
    secrets.delete("a")
    assert "DeletedDate" in boto3.client("secretsmanager").describe_secret(SecretId="app/a")


def test_failed_write_after_delete_leaves_it_deleted(aws, monkeypatch):
    secrets = silverlining.connect(secrets="secretsmanager:///app/").secrets
    secrets.set("a", "old")
    secrets.delete("a")
    real_put = secrets._put
    calls = []

    def put_then_throttle(secret, value):
        calls.append(secret)
        if len(calls) > 1:  # The write that follows the restore.
            raise ClientError({"Error": {"Code": "ThrottlingException"}}, "PutSecretValue")
        real_put(secret, value)

    monkeypatch.setattr(secrets, "_put", put_then_throttle)
    with pytest.raises(silverlining.SilverliningError):
        secrets.set("a", "new")
    with pytest.raises(silverlining.NotFoundError):
        secrets.get("a")


def test_binary_secret(aws):
    boto3.client("secretsmanager").create_secret(Name="app/blob", SecretBinary=b"x")
    with pytest.raises(silverlining.SilverliningError):
        silverlining.connect(secrets="secretsmanager:///app/").secrets.get("blob")


def test_no_region(monkeypatch):
    monkeypatch.delenv("AWS_DEFAULT_REGION")
    monkeypatch.delenv("AWS_REGION", raising=False)
    with pytest.raises(silverlining.ConfigError):
        silverlining.connect(secrets="ssm:///app/")


def _stale_reads(secrets, monkeypatch, count):
    """Make reads refuse *count* times, as AWS does while a restore is still spreading."""
    real_get = secrets._client.get_secret_value
    left = [count]

    def stale(**kwargs):
        if left[0]:
            left[0] -= 1
            raise ClientError({"Error": {"Code": "InvalidRequestException"}}, "GetSecretValue")
        return real_get(**kwargs)

    monkeypatch.setattr(secrets._client, "get_secret_value", stale)
    monkeypatch.setattr("silverlining.secrets.aws.time.sleep", lambda seconds: None)


def test_read_waits_out_a_stale_restore(aws, monkeypatch):
    secrets = silverlining.connect(secrets="secretsmanager:///app/").secrets
    secrets.set("a", "1")
    _stale_reads(secrets, monkeypatch, 3)
    assert secrets.get("a") == "1"


def test_read_gives_up_eventually(aws, monkeypatch):
    secrets = silverlining.connect(secrets="secretsmanager:///app/").secrets
    secrets.set("a", "1")
    _stale_reads(secrets, monkeypatch, 1_000_000)
    monkeypatch.setattr("silverlining.secrets.aws._SETTLE_SECONDS", 0.05)
    with pytest.raises(silverlining.SilverliningError):
        secrets.get("a")
