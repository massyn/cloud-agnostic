"""What every secrets backend must do the same way."""

import pytest

import silverlining


def test_set_get_delete_set_again(secrets):
    with pytest.raises(silverlining.NotFoundError):
        secrets.get("db-password")
    secrets.delete("db-password")
    secrets.set("db-password", "one")
    secrets.set("db-password", "two")
    assert secrets.get("db-password") == "two"
    secrets.delete("db-password")
    secrets.delete("db-password")
    with pytest.raises(silverlining.NotFoundError):
        secrets.get("db-password")
    secrets.set("db-password", "three")
    assert secrets.get("db-password") == "three"


def test_largest_value(secrets):
    secrets.set("big", "x" * 4096)
    assert secrets.get("big") == "x" * 4096


@pytest.mark.parametrize("value", ["", "x" * 4097, "é" * 2049, "a {{b}}", "\udcff"])
def test_values_refused_everywhere(secrets, value):
    with pytest.raises(silverlining.InvalidValueError):
        secrets.set("name", value)


@pytest.mark.parametrize("name", ["", "a_b", "a.b", "a/b", "ApiKey", "x" * 128])
def test_names_refused_everywhere(secrets, name):
    with pytest.raises(silverlining.InvalidNameError):
        secrets.get(name)


def test_swapped_arguments_do_not_reveal_the_secret(secrets):
    with pytest.raises(silverlining.InvalidNameError) as error:
        secrets.set("Hunter2!", "db-password")
    assert "Hunter2" not in str(error.value)
