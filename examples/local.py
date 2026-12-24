"""How to use silverlining on local disk, with no cloud account.

    pip install silverlining
    python examples/local.py

It writes, prints and deletes through every service, in a temporary folder that is removed at the
end. The release workflow runs it, and a failure stops the publish to PyPI.
"""

import os
import tempfile
from pathlib import Path

import silverlining


def check(condition: bool, message: str) -> None:
    if not condition:
        raise SystemExit(f"FAILED: {message}")


def storage_example(cloud: silverlining.Cloud) -> None:
    print("--- Storage ---")

    cloud.storage.write("reports/june.txt", b"June report")
    data = cloud.storage.read("reports/june.txt")
    print("Read:", data)
    check(data == b"June report", "read did not return what was written")

    names = cloud.storage.list("reports/")
    print("List:", names)
    check(names == ["reports/june.txt"], "list did not show the file")

    # Another bucket, same connection. On local disk it is a folder beside the default one, and
    # like a cloud bucket it must exist before it is used (see main).
    cloud.storage.write("june.txt", b"Archived copy", bucket="archive")
    archived = cloud.storage.read("june.txt", bucket="archive")
    print("Read from the archive bucket:", archived)
    check(archived == b"Archived copy", "the other bucket did not return what was written")
    check("june.txt" not in cloud.storage.list(), "the buckets are not separate")

    cloud.storage.delete("reports/june.txt")
    cloud.storage.delete("june.txt", bucket="archive")
    check(cloud.storage.list() == [], "delete left a file behind")
    check(cloud.storage.list(bucket="archive") == [], "delete left an archived file behind")

    try:
        cloud.storage.read("reports/june.txt")
    except silverlining.NotFoundError as err:
        print("Deleted:", err)
    else:
        check(False, "reading a deleted file did not raise NotFoundError")


def secrets_example(cloud: silverlining.Cloud) -> None:
    print("--- Secrets ---")

    cloud.secrets.set("db-password", "not-a-real-password")
    value = cloud.secrets.get("db-password")
    # Printed only because this value is made up. Never print a real secret.
    print("Get:", value)
    check(value == "not-a-real-password", "get did not return what was set")

    cloud.secrets.delete("db-password")
    try:
        cloud.secrets.get("db-password")
    except silverlining.NotFoundError as err:
        print("Deleted:", err)
    else:
        check(False, "getting a deleted secret did not raise NotFoundError")


def main() -> None:
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder).as_posix()
        Path(folder, "archive").mkdir()

        # An app would normally set these outside the code and call connect() with no arguments.
        os.environ["SILVERLINING_STORAGE"] = f"file://{root}/data"
        os.environ["SILVERLINING_SECRETS"] = f"file://{root}/secrets.enc"
        os.environ["SILVERLINING_SECRETS_KEY"] = "demo-passphrase-for-this-example"

        cloud = silverlining.connect()
        storage_example(cloud)
        secrets_example(cloud)

    print(f"All checks passed (silverlining {silverlining.__version__})")


if __name__ == "__main__":
    main()
