"""The encrypted file."""

import json
import threading

import pytest

import silverlining


@pytest.fixture
def url(tmp_path):
    return f"file://{(tmp_path / 'secrets.enc').as_posix()}"


def test_file_is_encrypted_and_versioned(url, tmp_path):
    silverlining.connect(secrets=url).secrets.set("a", "value-to-hide")
    text = (tmp_path / "secrets.enc").read_text()
    assert "value-to-hide" not in text
    assert json.loads(text)["version"] == 1


def test_wrong_passphrase(url, monkeypatch):
    silverlining.connect(secrets=url).secrets.set("a", "1")
    monkeypatch.setenv("SILVERLINING_SECRETS_KEY", "wrong")
    with pytest.raises(silverlining.AccessDeniedError):
        silverlining.connect(secrets=url).secrets.set("b", "2")


@pytest.mark.parametrize(
    "content", ["junk", "{}", '{"version": 2}', '{"version": 1, "salt": "AAAA", "data": 1}']
)
def test_damaged_or_unknown_file(url, tmp_path, content):
    (tmp_path / "secrets.enc").write_text(content)
    with pytest.raises(silverlining.SilverliningError):
        silverlining.connect(secrets=url).secrets.get("a")


def test_writers_do_not_lose_each_others_secrets(url):
    secrets = silverlining.connect(secrets=url).secrets
    threads = [
        threading.Thread(target=secrets.set, args=(f"name-{number}", "value"))
        for number in range(10)
    ]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert all(secrets.get(f"name-{number}") == "value" for number in range(10))
