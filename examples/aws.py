"""Check silverlining against real AWS: S3, SSM Parameter Store and Secrets Manager.

    pip install -e ".[test]"
    python examples/aws.py

Settings come from the environment or a .env file (see .env.example). etc/aws-test-stack.yaml makes
the bucket and the role the release workflow uses. Run by hand, it uses your own AWS sign-in. It only touches names under silverlining-test/, and cleans up after
itself. The release workflow runs it.
"""

import os
import time
import uuid

from dotenv import load_dotenv

import silverlining

AREA = "silverlining-test"


def check(condition: bool, message: str) -> None:
    if not condition:
        raise SystemExit(f"FAILED: {message}")


def check_missing(call, message: str) -> None:
    def is_missing() -> bool:
        try:
            call()
        except silverlining.NotFoundError:
            return True
        return False

    check_soon(is_missing, message)


def check_soon(condition, message: str) -> None:
    """AWS can take a few seconds to show a change everywhere."""
    for _ in range(20):
        if condition():
            return
        time.sleep(1)
    check(False, message)


def storage_check(bucket: str, run: str) -> None:
    print("--- S3 ---")
    storage = silverlining.connect(storage=f"s3://{bucket}/{AREA}/{run}").storage
    # With bucket= the folder in the setting does not apply, so the full key is given.
    elsewhere = f"{AREA}/{run}/by-bucket.txt"
    try:
        storage.write("reports/june.txt", b"June report")
        check(storage.read("reports/june.txt") == b"June report", "read back differs")
        check(storage.list() == ["reports/june.txt"], "list did not show the file")
        storage.write(elsewhere, b"override", bucket=bucket)
        check(storage.read("by-bucket.txt") == b"override", "bucket= wrote somewhere else")
    finally:
        storage.delete("reports/june.txt")
        storage.delete("by-bucket.txt")
    check(storage.list() == [], "delete left a file behind")
    check_missing(lambda: storage.read("reports/june.txt"), "a deleted file was still readable")
    print("Passed")


def secrets_check(url: str, name: str) -> None:
    print(f"--- {url} ---")
    secrets = silverlining.connect(secrets=url).secrets
    try:
        secrets.set(name, "one")
        secrets.set(name, "two")
        check_soon(lambda: secrets.get(name) == "two", "get did not return the latest value")
    finally:
        secrets.delete(name)
    secrets.delete(name)
    check_missing(lambda: secrets.get(name), "a deleted secret was still readable")
    print("Passed")


def main() -> None:
    load_dotenv()
    bucket = os.environ.get("SILVERLINING_TEST_BUCKET")
    if not bucket:
        raise SystemExit("Set SILVERLINING_TEST_BUCKET, see .env.example")
    run = uuid.uuid4().hex[:12]

    storage_check(bucket, run)
    # SSM asks for a pause before a deleted name is used again, so each run has its own.
    secrets_check(f"ssm:///{AREA}/", f"check-{run}")
    # Secrets Manager keeps one name. After the first run this also proves that setting a deleted
    # secret restores it.
    url = f"secretsmanager:///{AREA}/"
    secrets_check(url, "check")
    secrets_check(url, "check")

    print(f"All AWS checks passed (silverlining {silverlining.__version__})")


if __name__ == "__main__":
    main()
