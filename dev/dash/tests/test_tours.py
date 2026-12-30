# SPDX-License-Identifier: GPL-3.0-or-later
"""The tour dialogs: the apps of the checkout, the commands for tools/record-tour.sh and tools/record-app-tour.sh,
and the runs in Git Bash, with stand-in scripts that write the video they name."""

import os
import time
from pathlib import Path

import pytest

from nexus_dashboard import tours
from nexus_dashboard.tours import AppsTourDialog, PortalTourDialog, TourApp

MANIFEST = '''
[apps.emu]
name = "Win Emu Manager"

[apps.pair]
name = "Win Pair"

[apps.gone]
name = "No program"

[checkout.installer-tests]
name = "Win Installer Tests"
folder = "tools/gui"
'''

# Stands in for tools/record-app-tour.sh and tools/record-tour.sh: says what it got and writes the video it names.
FAKE_SCRIPT = '#!/usr/bin/env bash\necho "args: $*"\n{body}\n'
BASH = tours.find_bash()
needs_bash = pytest.mark.skipif(BASH is None, reason="Git Bash runs the tour scripts")


def checkout(tmp_path: Path, body: str = 'touch "$2"') -> Path:
    root = tmp_path / "suite"
    (root / "portal").mkdir(parents=True)
    (root / "portal" / "apps.toml").write_text(MANIFEST, encoding="utf-8")
    (root / "portal" / "VERSION").write_text("6.4.0\n", encoding="utf-8")
    (root / "TAG_PREFIX").write_text("win-\n", encoding="utf-8")
    for folder, packages, version in (("apps/emu", ["emu_manager"], "0.5.1"),
                                      ("apps/pair", ["pair_one", "pair_two"], "0.3.0"),
                                      ("apps/gone", [], "1.0.0"),
                                      ("tools/gui", ["installer_tests"], "")):
        for package in packages:
            (root / folder / package).mkdir(parents=True)
            (root / folder / package / "__main__.py").touch()
        (root / folder).mkdir(parents=True, exist_ok=True)
        if version:
            (root / folder / "VERSION").write_text(version + "\n", encoding="utf-8")
    (root / "tools").mkdir(exist_ok=True)
    for name, script in (("record-app-tour.sh", body), ("record-tour.sh", 'touch "$1"')):
        (root / "tools" / name).write_text(FAKE_SCRIPT.format(body=script), encoding="utf-8", newline="\n")
    return root


def wait(dialog, seconds: float = 20) -> None:
    from PyQt6.QtWidgets import QApplication
    end = time.monotonic() + seconds
    while dialog.running() and time.monotonic() < end:
        QApplication.processEvents()
        time.sleep(0.01)
    assert not dialog.running()


@pytest.fixture
def videos(tmp_path, monkeypatch):
    folder = tmp_path / "Videos"
    monkeypatch.setattr(tours, "videos_dir", lambda: folder)
    return folder


def test_every_program_of_the_manifest_once_in_its_order(tmp_path):
    apps = tours.tour_apps(checkout(tmp_path))

    assert [app.label for app in apps] == ["Win Emu Manager", "Win Pair (pair_one)", "Win Pair (pair_two)",
                                           "Win Installer Tests"]
    assert [app.file_name for app in apps] == ["win-emu-tour-v0.5.1.mp4", "win-pair-pair_one-tour-v0.3.0.mp4",
                                               "win-pair-pair_two-tour-v0.3.0.mp4", "win-installer-tests-tour.mp4"]


def test_an_app_the_manifest_does_not_list_comes_after_with_its_own_name(tmp_path):
    """tools/app_tour.py also takes an app's folder under apps/: an app not pinned yet has a tour too."""
    root = checkout(tmp_path)
    (root / "apps" / "new" / "new_app").mkdir(parents=True)
    (root / "apps" / "new" / "new_app" / "__main__.py").touch()
    (root / "apps" / "new" / "new_app" / "__init__.py").write_text('APP_NAME = "Win New"\n', encoding="utf-8")

    apps = tours.tour_apps(root)

    assert (apps[-1].key, apps[-1].label) == ("new", "Win New")
    assert [app.key for app in apps].count("emu") == 1


def test_the_commands_carry_the_options(tmp_path):
    root = tmp_path / "suite"
    out = tmp_path / "out.mp4"

    assert tours.portal_command(root, out, music=True, wiki=False) == [(root / "tools/record-tour.sh").as_posix(),
                                                                       out.as_posix()]
    assert tours.portal_command(root, out, music=False, wiki=True)[-2:] == ["--no-music", "--wiki"]
    assert tours.portal_command(root, out, music=True, wiki=False, voice=False)[-1] == "--no-voice"
    assert tours.app_command(root, TourApp("pair", "Pair", "pair_one"), out, 30, music=False) == [
        (root / "tools/record-app-tour.sh").as_posix(), "pair", out.as_posix(), "--package", "pair_one",
        "--seconds", "30", "--no-music"]
    assert "\\" not in "".join(tours.portal_command(root, out, music=True, wiki=False))     # as Git Bash takes them


def test_a_size_other_than_1080p_is_passed_on_and_names_the_video(tmp_path):
    """--size goes to the scripts only for 1440p and 2160p, so an older checkout's scripts still run at 1080p; the
    video is then named as the scripts name it, -2160p before .mp4."""
    root = checkout(tmp_path)
    out = tmp_path / "out.mp4"

    assert tours.portal_command(root, out, music=True, wiki=False, size="1080p")[-1] == out.as_posix()
    assert tours.portal_command(root, out, music=True, wiki=True, size="2160p")[-3:] == ["--wiki", "--size", "2160p"]
    assert tours.app_command(root, TourApp("emu", "Emu"), out, 40, music=True, size="1440p")[-4:] == [
        "--seconds", "40", "--size", "1440p"]
    assert tours.portal_video(root).name == "win-portal-tour-v6.4.0.mp4"
    assert tours.portal_video(root, "2160p").name == "win-portal-tour-v6.4.0-2160p.mp4"
    (root / "TAG_PREFIX").unlink()                                      # the names follow the suite's prefix
    assert tours.portal_video(root).name == "portal-tour-v6.4.0.mp4"
    assert tours.tour_apps(root)[0].file_name == "emu-tour-v0.5.1.mp4"
    app = TourApp("emu", "Emu", None, "0.5.1", "win-")
    assert app.video() == app.file_name == "win-emu-tour-v0.5.1.mp4"
    assert app.video("2160p") == "win-emu-tour-v0.5.1-2160p.mp4"


def test_the_videos_go_to_the_folder_windows_knows(qapp):
    """Your Videos folder as Windows names it (a known folder, also when moved), never a path written in code."""
    from PyQt6.QtCore import QStandardPaths
    assert tours.videos_dir() == Path(QStandardPaths.writableLocation(QStandardPaths.StandardLocation.MoviesLocation))


def test_bash_is_git_bash_found_through_git(tmp_path):
    """Never the bash on PATH, which is often WSL's: git's exec path <Git>/mingw64/libexec/git-core gives
    <Git>/bin/bash.exe."""
    git = tmp_path / "Git"
    (git / "bin").mkdir(parents=True)
    (git / "bin" / "bash.exe").touch()
    exec_path = git / "mingw64" / "libexec" / "git-core"

    def run(args, **kwargs):
        assert args == ["git", "--exec-path"]
        return type("Done", (), {"stdout": f"{exec_path.as_posix()}\n"})()

    assert tours.find_bash(run) == str(git / "bin" / "bash.exe")

    def no_git(args, **kwargs):
        raise FileNotFoundError("git")

    assert tours.find_bash(no_git) is None


def test_without_git_bash_the_dialog_says_what_to_install(qapp, tmp_path, videos):
    dialog = PortalTourDialog(checkout(tmp_path), bash=lambda: None)

    dialog.record()

    assert not dialog.running() and "Git Bash is needed" in dialog.output.toPlainText()
    assert dialog.made == []
    dialog.close()


@needs_bash
def test_the_dialogs_record_at_the_chosen_size(qapp, tmp_path, videos):
    root = checkout(tmp_path)
    dialog = AppsTourDialog(root)
    assert dialog.size.currentText() == "1080p" and [dialog.size.itemText(i) for i in range(3)] == list(tours.SIZES)
    dialog.size.setCurrentText("2160p")
    assert dialog.apps.item(0).toolTip() == str(videos / "win-emu-tour-v0.5.1-2160p.mp4")
    dialog.apps.item(0).setCheckState(tours.Qt.CheckState.Checked)
    dialog.record()
    wait(dialog)
    assert dialog.made == [videos / "win-emu-tour-v0.5.1-2160p.mp4"]
    assert "--size 2160p" in dialog.output.toPlainText()
    dialog.close()

    dialog = PortalTourDialog(root)
    dialog.size.setCurrentText("1440p")
    dialog.record()
    wait(dialog)
    assert dialog.made == [videos / "win-portal-tour-v6.4.0-1440p.mp4"]
    assert "--size 1440p" in dialog.output.toPlainText()
    dialog.close()


@needs_bash
def test_the_apps_dialog_records_the_ticked_apps_one_after_another(qapp, tmp_path, videos):
    dialog = AppsTourDialog(checkout(tmp_path))
    assert not dialog.record_button.isEnabled()                 # nothing ticked yet
    dialog.apps.item(0).setCheckState(tours.Qt.CheckState.Checked)
    dialog.apps.item(2).setCheckState(tours.Qt.CheckState.Checked)
    dialog.seconds.setValue(30)
    assert dialog.record_button.isEnabled()

    dialog.record()
    assert dialog.stop_button.isEnabled() and not dialog.record_button.isEnabled()
    wait(dialog)

    assert dialog.made == [videos / "win-emu-tour-v0.5.1.mp4", videos / "win-pair-pair_two-tour-v0.3.0.mp4"]
    text = dialog.output.toPlainText()
    assert "args: emu " in text and "--seconds 30" in text and "--package pair_two" in text
    assert "Done: 2 video(s)" in text
    assert dialog.record_button.isEnabled()
    dialog.close()


@needs_bash
def test_a_failed_run_is_named_and_the_next_one_still_runs(qapp, tmp_path, videos):
    dialog = AppsTourDialog(checkout(tmp_path, body='[ "$1" = emu ] && exit 3; touch "$2"'))
    dialog._tick(True)

    dialog.record()
    wait(dialog)

    assert [path.name for path in dialog.failed] == ["win-emu-tour-v0.5.1.mp4"]
    assert len(dialog.made) == 3
    assert "stopped with status 3" in dialog.output.toPlainText()
    dialog.close()


@needs_bash
def test_stop_ends_the_recording_and_what_it_started(qapp, tmp_path, videos):
    """Stop ends the script's job: also the program it started in the background, which taskkill /T does not
    find once its parent has ended."""
    marker = tmp_path / "still-running"
    dialog = AppsTourDialog(checkout(tmp_path, body=f'(sleep 3; touch "{marker.as_posix()}") & sleep 60'))
    dialog._tick(True)

    dialog.record()
    time.sleep(0.5)                                             # the script runs, and its sleep in the background
    start = time.monotonic()
    dialog.stop()
    wait(dialog, 10)

    assert time.monotonic() - start < 10
    assert dialog.made == [] and dialog.queue == []
    time.sleep(4)
    assert not marker.exists()                                  # the background job was ended with it
    dialog.close()


@needs_bash
def test_the_portal_dialog_records_into_videos_with_the_wiki_copy(qapp, tmp_path, videos):
    played = []
    dialog = PortalTourDialog(checkout(tmp_path), played.append)
    dialog.music.setChecked(False)
    assert dialog.voice.isChecked()                     # the tour has the voice unless you uncheck it
    dialog.voice.setChecked(False)
    assert dialog.wiki.isChecked()                      # else the wiki keeps its old video (owner, 27-12-2026)

    dialog.record()
    wait(dialog)

    assert dialog.made == [videos / "win-portal-tour-v6.4.0.mp4"]
    assert "--no-music --no-voice --wiki" in dialog.output.toPlainText()
    assert "wiki's copy changed in the checkout" in dialog.output.toPlainText()
    assert "old copy" not in dialog.output.toPlainText()
    dialog.play_button.click()
    assert played == [videos / "win-portal-tour-v6.4.0.mp4"]
    dialog.close()


def test_the_portal_dialog_says_that_the_wiki_keeps_its_old_copy(qapp, tmp_path, videos):
    dialog = PortalTourDialog(checkout(tmp_path))
    dialog.wiki.setChecked(False)
    dialog.record()
    wait(dialog)
    assert dialog.made and "--wiki" not in dialog.output.toPlainText()
    assert "The wiki still has its old copy" in dialog.output.toPlainText()
    dialog.close()


def test_the_portal_dialog_opens_the_newest_video_and_its_folder(qapp, tmp_path, videos, monkeypatch):
    """Play and Open folder work without a recording in this window (owner, 16-12-2026): Nexus Release Tool records
    only the wiki's copy, in the checkout, and the Videos folder stays empty."""
    opened, played = [], []
    monkeypatch.setattr(tours.QDesktopServices, "openUrl", lambda url: opened.append(Path(url.toLocalFile())))
    root = checkout(tmp_path)
    dialog = PortalTourDialog(root, played.append)
    assert not dialog.play_button.isEnabled()                   # no video yet
    dialog.folder_button.click()
    dialog.close()

    wiki = root / "docs" / "videos" / "portal-tour.mp4"
    wiki.parent.mkdir(parents=True)
    wiki.touch()
    dialog = PortalTourDialog(root, played.append)
    assert dialog.play_button.toolTip() == f"Open {Path('suite/docs/videos/portal-tour.mp4')}"
    dialog.play_button.click()
    dialog.folder_button.click()
    dialog.close()

    videos.mkdir()
    newer = videos / "win-portal-tour-v6.3.0-2160p.mp4"
    newer.touch()
    os.utime(wiki, (1, 1))
    dialog = PortalTourDialog(root, played.append)
    dialog.play_button.click()
    dialog.folder_button.click()
    dialog.close()
    assert played == [wiki, newer] and opened == [videos, wiki.parent, videos]


def test_a_checkout_without_the_tour_scripts_gets_the_dialog_grayed_out(qapp, tmp_path):
    """Without record-tour.sh the dialog says so and records nothing."""
    root = checkout(tmp_path)
    (root / "tools" / "record-tour.sh").unlink()

    dialog = PortalTourDialog(root)

    assert dialog.checkout is None
    assert "has no tools/record-tour.sh" in dialog.output.toPlainText()
    assert not dialog.record_button.isEnabled()
    assert dialog.checkout_label.text() == str(root)
    dialog.close()
