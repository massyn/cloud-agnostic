"""Settings."""

from pathlib import Path

import pytest

import silverlining


@pytest.mark.parametrize(
    "url", ["", "raw", "arn:aws:s3:::raw", "gs://raw", "s3://", "s3://Bad Name", "file://"]
)
def test_bad_storage_setting(url):
    with pytest.raises(silverlining.ConfigError):
        silverlining.connect(storage=url)


@pytest.mark.parametrize("url", ["ssm://app", "ssm:///my app", "gsm://project"])
def test_bad_secrets_setting(url):
    with pytest.raises(silverlining.ConfigError):
        silverlining.connect(secrets=url)


def test_setting_must_be_a_string():
    with pytest.raises(silverlining.ConfigError):
        silverlining.connect(storage=Path("data"))


def test_empty_argument_does_not_fall_back_to_the_environment(monkeypatch):
    monkeypatch.setenv("SILVERLINING_STORAGE", "file://./data")
    with pytest.raises(silverlining.ConfigError):
        silverlining.connect(storage="")


def test_unset_service_raises_when_used():
    cloud = silverlining.connect()
    with pytest.raises(silverlining.ConfigError):
        _ = cloud.storage
    with pytest.raises(silverlining.ConfigError):
        _ = cloud.secrets
