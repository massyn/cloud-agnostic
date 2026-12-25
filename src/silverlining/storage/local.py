"""Storage on local disk. A bucket is a folder beside the default one.

The default folder is made on the first write. Other buckets must already exist, as on a cloud. Unlike
a cloud, a name cannot be both a file and a folder, and some systems ignore case.
"""

from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from ..errors import AccessDeniedError, NotFoundError, SilverliningError
from ..files import atomic_write, when_free
from ..names import TEMPORARY_SUFFIX
from ..urls import local_path
from .base import Storage


@contextmanager
def _errors(path: Path) -> Iterator[None]:
    try:
        yield
    except (FileNotFoundError, NotADirectoryError) as err:
        raise NotFoundError(f"Not found: {path}") from err
    except PermissionError as err:
        raise AccessDeniedError(f"Access denied: {path}") from err
    except (OSError, ValueError) as err:
        raise SilverliningError(f"Local disk error on {path}: {err}") from err


class LocalStorage(Storage):
    def __init__(self, rest: str) -> None:
        self._root = local_path(rest)

    def _location(self, bucket: str | None) -> Path:
        if bucket is None:
            return self._root
        folder = self._root.parent / bucket
        with _errors(folder):
            if not folder.is_dir():
                raise NotFoundError(f"No such bucket: {folder}")
        return folder

    def _read(self, location: Path, name: str) -> bytes:
        path = location / name
        with _errors(path):
            # A folder is not a file. Windows would otherwise report it as access denied.
            if path.is_dir():
                raise NotFoundError(f"Not found: {path}")
            return when_free(path.read_bytes)

    def _write(self, location: Path, name: str, data: bytes) -> None:
        path = location / name
        with _errors(path):
            if path.is_dir():
                raise SilverliningError(f"Cannot write {path}: it is a folder on local disk")
            try:
                atomic_write(path, data)
            except (FileExistsError, FileNotFoundError, NotADirectoryError) as err:
                raise SilverliningError(
                    f"Cannot write {path}: part of the name is a file on local disk"
                ) from err

    def _delete(self, location: Path, name: str) -> None:
        path = location / name
        with _errors(path):
            if not path.is_file():
                return
            when_free(lambda: path.unlink(missing_ok=True))
        # Clear emptied folders, so that their names can be used for files again.
        for folder in path.parents:
            if folder == location:
                break
            try:
                folder.rmdir()
            except OSError:
                break  # Not empty, or already gone.

    def _list(self, location: Path, prefix: str) -> list[str]:
        with _errors(location):
            names = (
                p.relative_to(location).as_posix()
                for p in location.rglob("*")
                if p.is_file() and not p.name.endswith(TEMPORARY_SUFFIX)
            )
            return [name for name in names if name.startswith(prefix)]
