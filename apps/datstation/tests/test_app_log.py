# SPDX-License-Identifier: GPL-3.0-or-later
"""What the app writes in its log (owner, 27-12-2026): the news, a link that opens, and why something failed."""

from __future__ import annotations

import pytest

from bc250_core import applog
from datstation import APP_ID, INFO, versions
from datstation.main_window import NEWS
from test_main_window import opened, wait, window  # noqa: F401 (fixtures)


@pytest.fixture
def log(tmp_path, monkeypatch):
    """The lines of the app's log, without the time and the tag."""
    path = tmp_path / "app.log"
    monkeypatch.setattr(applog, "_app", "")
    monkeypatch.setattr(applog, "_told", set())
    monkeypatch.setattr(applog, "_shown", ("", 0.0))
    monkeypatch.setattr(applog, "_hook", lambda _log: None)
    applog.setup(APP_ID, path, private=True)
    yield lambda: [line.split(" | ", 1)[1] for line in path.read_text(encoding="utf-8").splitlines()]
    logger = applog.logger(APP_ID)
    for handler in list(logger.handlers):
        logger.removeHandler(handler)
        handler.close()


def line(kind: str, text: str, level: str = "INFO") -> str:
    return f"{level} | {INFO.name} | {kind} | {text}"


def test_the_news_and_what_fails(log, window, qapp, tmp_path):  # noqa: F811
    window.open_page(NEWS)
    wait(qapp, window.news_worker)
    window.feed_url = (tmp_path / "no-feed.xml").as_uri()
    window.load_news()
    wait(qapp, window.news_worker)
    window.open_link("https://example.com/")
    window.opener = lambda url: False
    window.open_url("https://blog.playstation.com/")
    window.confirm = lambda *_: True
    window.launcher = tmp_path / "missing.exe"
    window.add_to_steam()
    wait(qapp, window.steam_worker)
    qapp.processEvents()
    lines = log()
    assert any("| RESULT | Announcements loaded: " in one for one in lines)
    errors = [one for one in lines if one.startswith(("ERROR", "WARNING"))]
    assert "Could not load announcements." in errors[0] and len(errors) == 4
    assert errors[1:3] == [line("RESULT", "Blocked unexpected link.", "WARNING"),
                           line("RESULT", "No browser could be started.", "ERROR")]


def test_a_damaged_file(log, tmp_path):
    path = tmp_path / "ps5.json"
    path.write_text("{", encoding="utf-8")
    assert versions.load_series(path) == [] and versions.load_series(tmp_path / "none.json") == []
    assert len(log()) == 1 and "ps5.json could not be read" in log()[0]
