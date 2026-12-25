"""Give this build a version that PyPI does not have yet.

The version in pyproject.toml is a floor: if it is above the published one it is used as it is
(how a minor or major release is made), otherwise the published patch number is raised by one.
The result is written into pyproject.toml and the package, in the build only.
"""

import json
import re
import urllib.request
from pathlib import Path

PYPROJECT = Path("pyproject.toml")
INIT = Path("src/silverlining/__init__.py")
PYPI_URL = "https://pypi.org/pypi/silverlining/json"


def parse(version: str) -> tuple[int, int, int]:
    match = re.fullmatch(r"(\d+)\.(\d+)\.(\d+)", version)
    if not match:
        raise ValueError(f"Expected a version like 1.2.3, got {version!r}")
    major, minor, patch = (int(part) for part in match.groups())
    return major, minor, patch


def next_version(local: str, published: str) -> str:
    if parse(local) > parse(published):
        return local
    major, minor, patch = parse(published)
    return f"{major}.{minor}.{patch + 1}"


def replace_version(path: Path, key: str, version: str) -> None:
    text, count = re.subn(
        rf'^{key} = "[^"]+"', f'{key} = "{version}"', path.read_text(), flags=re.MULTILINE
    )
    if count != 1:
        raise ValueError(f"Expected one {key} line in {path}, found {count}")
    path.write_text(text, newline="\n")


def main() -> None:
    local = re.search(r'^version = "([^"]+)"', PYPROJECT.read_text(), flags=re.MULTILINE)
    if not local:
        raise ValueError(f"No version line in {PYPROJECT}")
    with urllib.request.urlopen(PYPI_URL, timeout=30) as response:
        published = json.load(response)["info"]["version"]
    version = next_version(local.group(1), published)
    replace_version(PYPROJECT, "version", version)
    replace_version(INIT, "__version__", version)
    print(f"Building {version} (published: {published})")


if __name__ == "__main__":
    main()
