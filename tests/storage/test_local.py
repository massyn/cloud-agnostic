"""Behaviour only local disk can show."""

import threading

import pytest

import silverlining


@pytest.fixture
def local(tmp_path):
    return silverlining.connect(storage=f"file://{(tmp_path / 'main').as_posix()}").storage


def test_reader_never_sees_part_of_a_write(local):
    old, new = b"a" * 1_000_000, b"b" * 1_000_000
    local.write("big", old)
    stop = threading.Event()

    def rewrite():
        while not stop.is_set():
            local.write("big", new)
            local.write("big", old)

    writer = threading.Thread(target=rewrite)
    writer.start()
    try:
        for _ in range(200):
            assert local.read("big") in (old, new)
    finally:
        stop.set()
        writer.join()
    assert local.list() == ["big"]


def test_file_and_folder_clash_is_a_silverlining_error(local):
    local.write("file", b"")
    local.write("folder/x", b"")
    for name in ("file/x", "folder"):
        with pytest.raises(silverlining.SilverliningError):
            local.write(name, b"")
    with pytest.raises(silverlining.NotFoundError):
        local.read("file/x")
