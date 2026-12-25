"""Behaviour only S3 has."""

import boto3
import pytest
from botocore.exceptions import ClientError, NoCredentialsError, NoRegionError

import silverlining


@pytest.fixture
def s3(aws):
    client = boto3.client("s3")
    client.create_bucket(Bucket="main")
    return client


def test_folder_in_the_setting(s3):
    storage = silverlining.connect(storage="s3://main/folder").storage
    storage.write("a", b"1")
    s3.put_object(Bucket="main", Key="folder/", Body=b"")
    assert s3.get_object(Bucket="main", Key="folder/a")["Body"].read() == b"1"
    assert storage.list() == ["a"]


def test_listing_past_one_page(s3):
    for number in range(1005):
        s3.put_object(Bucket="main", Key=f"{number:04}", Body=b"")
    assert len(silverlining.connect(storage="s3://main").storage.list()) == 1005


@pytest.mark.parametrize(
    ("raised", "expected"),
    [
        (NoCredentialsError(), silverlining.AccessDeniedError),
        (ClientError({"Error": {"Code": "ExpiredToken"}}, "GetObject"), silverlining.AccessDeniedError),
        (NoRegionError(), silverlining.ConfigError),
    ],
)  # fmt: skip
def test_vendor_errors_are_translated(s3, monkeypatch, raised, expected):
    # moto does not check credentials, so the errors are raised in the client's place.
    storage = silverlining.connect(storage="s3://main").storage

    def fail(**kwargs):
        raise raised

    monkeypatch.setattr(storage._client, "get_object", fail)
    with pytest.raises(expected) as error:
        storage.read("a")
    assert error.value.__cause__ is raised


def test_bad_endpoint(monkeypatch):
    monkeypatch.setenv("AWS_ENDPOINT_URL", "not a url")
    with pytest.raises(silverlining.ConfigError):
        silverlining.connect(storage="s3://main")
