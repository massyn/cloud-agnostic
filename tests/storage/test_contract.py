"""What every storage backend must do the same way."""

import pytest

import silverlining


def test_write_read_list_delete(storage):
    assert storage.list() == []
    storage.write("a/b.bin", b"one")
    storage.write("a/b.bin", b"two")
    storage.write("empty", b"")
    assert storage.read("a/b.bin") == b"two"
    assert storage.read("empty") == b""
    assert storage.list() == ["a/b.bin", "empty"]
    assert storage.list("a/") == ["a/b.bin"]
    storage.delete("a/b.bin")
    storage.delete("a/b.bin")
    with pytest.raises(silverlining.NotFoundError):
        storage.read("a/b.bin")


def test_a_folder_name_is_free_again_after_delete(storage):
    storage.write("g/h", b"1")
    storage.delete("g/h")
    storage.write("g", b"2")
    assert storage.read("g") == b"2"


def test_prefix_may_start_with_a_dot(storage):
    storage.write(".env-example", b"1")
    assert storage.list(".") == [".env-example"]


def test_buckets_are_separate(storage):
    storage.write("x", b"other", bucket="other")
    assert storage.list() == []
    assert storage.read("x", bucket="other") == b"other"


@pytest.mark.parametrize("call", ["read", "write", "delete", "list"])
def test_missing_bucket(storage, call):
    arguments = {"read": ["x"], "write": ["x", b""], "delete": ["x"], "list": []}[call]
    with pytest.raises(silverlining.NotFoundError):
        getattr(storage, call)(*arguments, bucket="missing")


@pytest.mark.parametrize(
    "name",
    ["", "/a", "a/", "../a", "a/../b", "a\\b", "a:b", "what?", "a<b", "line\n", "nul\0",
     "NUL", "con.txt", "dot.", "space ", "dir./a", "x" * 1025, "bad\udcff",
     "a.silverlining-tmp"],
)  # fmt: skip
def test_names_refused_everywhere(storage, name):
    with pytest.raises(silverlining.InvalidNameError):
        storage.write(name, b"")


@pytest.mark.parametrize("bucket", ["", "..", "a/b", "Upper", "has space", "s3://x"])
def test_buckets_refused_everywhere(storage, bucket):
    with pytest.raises(silverlining.InvalidNameError):
        storage.list(bucket=bucket)


def test_data_must_be_bytes(storage):
    with pytest.raises(TypeError):
        storage.write("x", "text")
