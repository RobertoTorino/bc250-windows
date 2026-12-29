# SPDX-License-Identifier: GPL-3.0-or-later
"""The window opens offscreen with Nexus's header, a row per portal app, and the pills in their states."""

from __future__ import annotations

import datetime
from pathlib import Path

from bc250_core.theme import ORANGE
from nexus_website import article
from nexus_website.main_window import WEBSITE_REPO, MainWindow, export_folder


def checkout(folder, repo=WEBSITE_REPO):
    """A folder that looks like a git checkout of *repo* on GitHub."""
    (folder / ".git").mkdir(parents=True)
    (folder / ".git" / "config").write_text(f'[remote "origin"]\n\turl = https://github.com/{repo}.git\n')
    return folder


def test_a_row_for_every_app():
    window = MainWindow(stills=lambda: True)
    assert window.table.rowCount() == len(article.apps())
    assert window.apps_box.value.text() == f"{len(article.apps())} of {len(article.apps())}"
    window.close()


def test_current_stills_cannot_be_taken_again():
    window = MainWindow(stills=lambda: True)
    assert not window.shots_pill.isEnabled()
    assert window.shots_box.value.text() == "Current"
    window.close()
    window = MainWindow(stills=lambda: False)
    assert window.shots_pill.isEnabled()
    assert window.shots_box.value.text() == "Out of date"
    assert ORANGE in window.shots_pill.styleSheet()              # work waits: orange (owner, 15-12-2026)
    window.close()


def test_export_never_takes_a_folder_that_is_there(tmp_path):
    now = datetime.datetime(2026, 11, 25, 21, 30, 5)
    first = export_folder(tmp_path, now)
    assert first.name == "bc250-windows-suite-article-2026-11-25-213005"
    first.mkdir()
    assert export_folder(tmp_path, now).name == "bc250-windows-suite-article-2026-11-25-213005-2"


def test_export_writes_into_a_git_checkout_itself(tmp_path):
    """A git checkout, as the website's (owner, 26-11-2026): the article goes straight in, no dated folder."""
    (tmp_path / ".git").mkdir()
    assert export_folder(tmp_path) == tmp_path


def test_publish_says_when_the_website_is_behind(tmp_path):
    window = MainWindow(stills=lambda: True)
    assert window.publish_pill.caption.text() == "Choose the folder"
    site = checkout(tmp_path / "site")
    window.settings.setValue(window.key("website_folder"), str(site))
    window.refresh()
    assert window.publish_pill.caption.text().endswith("changes") and window.publish_pill.isEnabled()
    assert ORANGE in window.publish_pill.styleSheet()           # a change waits (owner, 15-12-2026)
    article.publish(article.build(), site)
    window.refresh()
    assert window.publish_pill.caption.text() == "Up to date"
    assert ORANGE not in window.publish_pill.styleSheet()
    assert not window.publish_pill.isEnabled()                  # what is published cannot be published again
    window.close()


def test_website_url_from_the_remote_or_the_cname(tmp_path):
    from nexus_website.main_window import website_url
    site = tmp_path / "site"
    (site / ".git").mkdir(parents=True)
    assert website_url(None) is None and website_url(site) is None
    for remote in ("https://github.com/RobertoTorino/bc250-windows-suite.git",
                   "git@github.com:RobertoTorino/bc250-windows-suite.git"):
        (site / ".git" / "config").write_text(f'[remote "origin"]\n\turl = {remote}\n')
        assert website_url(site) == "https://robertotorino.github.io/bc250-windows-suite/"
    (site / "CNAME").write_text("bc250suite.com\n")
    assert website_url(site) == "https://bc250suite.com/"


def test_the_globe_is_on_with_a_website(tmp_path):
    window = MainWindow(stills=lambda: True)
    assert not window.globe_button.isEnabled()
    site = checkout(tmp_path / "site")
    window.settings.setValue(window.key("website_folder"), str(site))
    window.refresh()
    assert window.globe_button.isEnabled()
    assert "robertotorino.github.io/bc250-windows-suite/" in window.globe_button.toolTip()
    window.close()


def test_only_this_suites_website_and_its_own_settings(tmp_path, monkeypatch):
    """The twin publishes only to its own suite's website, and keeps its folders under its own name in the settings
    file both twins share (owner, 26-11-2026: the PS5 article was pushed to the BC-250 website)."""
    from nexus_website import main_window
    assert WEBSITE_REPO == "RobertoTorino/bc250-windows-suite"
    window = MainWindow(stills=lambda: True)
    assert window.key("website_folder") == f"{main_window.suite_slug()}/website_folder"
    other = checkout(tmp_path / "other", "RobertoTorino/console-suite")
    window.settings.setValue(window.key("website_folder"), str(other))
    window.settings.setValue("website_folder", str(other))          # the shared key of before is not read
    window.refresh()
    assert window.website() is None and window.publish_pill.caption.text() == "Choose the folder"
    monkeypatch.setattr(main_window.QFileDialog, "getExistingDirectory", lambda *args: str(other))
    assert not window.choose_website()
    own = checkout(tmp_path / "own")
    monkeypatch.setattr(main_window.QFileDialog, "getExistingDirectory", lambda *args: str(own))
    assert window.choose_website() and window.website() == own
    window.close()


def test_the_preview_is_the_whole_website(monkeypatch, tmp_path):
    """Every tab of the menu bar opens in it (owner, 29-12-2026), and nothing of an older preview stays."""
    from nexus_website import main_window
    folder, opened = tmp_path / "preview", []
    folder.mkdir()
    (folder / "old.html").write_text("old", encoding="utf-8")
    monkeypatch.setattr(main_window, "PREVIEW", folder)
    monkeypatch.setattr(main_window.QDesktopServices, "openUrl", lambda url: opened.append(Path(url.toLocalFile())))
    window = MainWindow(stills=lambda: True)
    window.on_preview()
    assert opened == [folder / "index.html"]
    assert all((folder / name).is_file() for name in ("index.html", "scores.html", "trend.html", "article.css"))
    assert not (folder / "old.html").exists()
    window.close()


def test_the_pencil_opens_copy_md(monkeypatch):
    """The pencil beside the line that names copy.md opens the file in the default editor (owner, 26-11-2026)."""
    from nexus_website import main_window
    opened = []
    monkeypatch.setattr(main_window.QDesktopServices, "openUrl", lambda url: opened.append(url.toLocalFile()))
    window = MainWindow(stills=lambda: True)
    window.edit_button.click()
    assert [Path(path) for path in opened] == [article.COPY]          # as paths: Qt's URL gives C:/ on Windows
    window.close()


def test_check_says_why_the_website_is_behind(tmp_path, monkeypatch, capsys):
    """python -m nexus_website --check, for Nexus Release Tool's banner: a line per reason and exit 1, or exit 0."""
    from bc250_core.settings import open_settings
    from nexus_website import INFO, __main__ as entry, main_window
    monkeypatch.setattr(main_window.article, "missing", lambda: [])
    assert main_window.behind(None, lambda: True) == []
    assert main_window.behind(None, lambda: False) == ["The portal changed after the last screenshots."]
    site = checkout(tmp_path / "site")
    open_settings(INFO).setValue(main_window.setting_key("website_folder"), str(site))
    monkeypatch.setattr(main_window, "to_publish", lambda folder: ["index.html", "article.css"])
    assert main_window.behind(site, lambda: True) == ["2 files to publish."]
    monkeypatch.setattr("sys.argv", ["nexus_website", "--check"])
    assert entry.main() == 1 and "2 files to publish." in capsys.readouterr().out
