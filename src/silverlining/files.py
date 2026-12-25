"""Safe file handling for the local backends: whole-file writes and a lock between writers."""

import os
import time
import uuid
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import TypeVar

from .names import TEMPORARY_SUFFIX

T = TypeVar("T")
_BUSY_SECONDS = 5.0
_LOCK_SECONDS = 30.0


def when_free(action: Callable[[], T]) -> T:
    """Run *action*, waiting briefly if Windows says the file is in use.

    Windows refuses to replace a file that is being read, and to read one being replaced.
    """
    deadline = time.monotonic() + _BUSY_SECONDS
    while True:
        try:
            return action()
        except PermissionError:
            if os.name != "nt" or time.monotonic() > deadline:
                raise
            time.sleep(0.005)


def atomic_write(path: Path, data: bytes, mode: int = 0o666) -> None:
    """Write *data* so that a reader sees the old file or the new one, never part of one.

    Parent folders are created. *mode* is narrowed by the umask, as for any new file.
    """
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_BINARY", 0)
    temporary = path.parent / f"{uuid.uuid4().hex}{TEMPORARY_SUFFIX}"
    while True:
        path.parent.mkdir(parents=True, exist_ok=True)
        try:
            handle = os.open(temporary, flags, mode)
            break
        except FileNotFoundError:
            continue  # A delete removed the empty folder just made.
    try:
        with os.fdopen(handle, "wb") as file:
            file.write(data)
        when_free(lambda: os.replace(temporary, path))
    finally:
        temporary.unlink(missing_ok=True)


@contextmanager
def locked(path: Path) -> Iterator[None]:
    """Hold a lock on *path*, shared by threads and processes that use this function."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path.with_name(f"{path.name}.lock"), "a+b") as file:
        if os.name == "nt":
            import msvcrt

            deadline = time.monotonic() + _LOCK_SECONDS
            while True:
                file.seek(0)
                try:
                    msvcrt.locking(file.fileno(), msvcrt.LK_NBLCK, 1)
                    break
                except OSError:
                    if time.monotonic() > deadline:
                        raise
                    time.sleep(0.005)
            try:
                yield
            finally:
                file.seek(0)
                msvcrt.locking(file.fileno(), msvcrt.LK_UNLCK, 1)
        else:
            import fcntl

            fcntl.flock(file, fcntl.LOCK_EX)  # Released when the file closes.
            yield
