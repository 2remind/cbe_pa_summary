import urllib.error

import pytest

from cbe_pa.updater import UpdateInfo, check_update, parse_version


def test_newer_version():
    data = b'{"version": "3.1.0", "download_url": "https://x", "notes": "n"}'
    assert check_update("3.0.0", fetch=lambda: data) == UpdateInfo("3.1.0", "https://x", "n")
    assert check_update("3.1.0", fetch=lambda: data) is None


@pytest.mark.parametrize("fetch", [lambda: (_ for _ in ()).throw(urllib.error.URLError("x")),
                                   lambda: (_ for _ in ()).throw(TimeoutError()),
                                   lambda: b"not json", lambda: b"{}"])
def test_silent_on_failure(fetch):
    assert check_update("3.0.0", fetch=fetch) is None


def test_parse_version():
    assert parse_version("3.0.10") > parse_version("3.0.9")
