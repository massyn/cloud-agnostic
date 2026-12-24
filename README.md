# silverlining

One set of calls for the cloud services a running app talks to, so it can move between platforms.

Version 0.0.1 is an early release. It reads and writes files on local disk only. Cloud storage,
secrets and messaging are planned.

```python
import silverlining

silverlining.write("data/hello.txt", b"hello")
print(silverlining.read("data/hello.txt"))
```

## Install

```bash
pip install silverlining
```

## Releasing

Every push to `main` publishes to PyPI with the next patch number. For a minor or major release,
raise `version` in `pyproject.toml` above the published one. The workflow sets `__version__` to match
when it builds.
