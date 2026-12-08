# SPDX-License-Identifier: GPL-3.0-or-later
"""The runner (each script in its own process, in order, with its output) and the window (the suite's tests with
their results). Ported from BC-250 Installer Tests on 02-11-2026."""

from __future__ import annotations

from pathlib import Path

import pytest
from PyQt6.QtCore import QEventLoop, QTimer

from installer_tests import APP_NAME, CHECKOUT, ROOT
from installer_tests.main_window import MainWindow
from installer_tests.runner import InstallerTestRunner, command_for, discover_tests
from installer_tests.runner import tests_dir as suite_tests_dir     # not tests_dir: pytest would collect it

SUITE = CHECKOUT


def run(test_runner: InstallerTestRunner, scripts: list[Path], seconds: int = 30) -> None:
    """Runs *scripts* and waits until the run ends."""
    loop = QEventLoop()
    test_runner.run_finished.connect(loop.quit)
    QTimer.singleShot(seconds * 1000, loop.quit)
    test_runner.start(scripts)
    loop.exec()


def test_discovery_takes_the_powershell_scripts(tmp_path: Path) -> None:
    for name in ("zeta.ps1", "shims.sh", "alpha.ps1", "notes.txt"):
        (tmp_path / name).write_text("exit 0\n", encoding="utf-8")

    assert [path.name for path in discover_tests(tmp_path)] == ["alpha.ps1", "zeta.ps1"]


def test_a_script_runs_with_windows_powershell(tmp_path: Path) -> None:
    assert command_for(tmp_path / "a.ps1") == ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
                                               str(tmp_path / "a.ps1")]


def test_the_suites_tests_are_in_its_tools() -> None:
    assert suite_tests_dir(SUITE) == SUITE / "tools" / "installer-tests"


def test_runner_executes_selected_tests_in_order_and_continues_after_failure(tmp_path: Path) -> None:
    scripts = [tmp_path / "first.ps1", tmp_path / "second.ps1"]
    scripts[0].write_text("Write-Host 'first output'\nexit 0\n", encoding="utf-8")
    scripts[1].write_text("Write-Host 'second output'\nexit 7\n", encoding="utf-8")
    test_runner = InstallerTestRunner(tmp_path, tmp_path)
    statuses: list[tuple[str, int, bool]] = []
    output: list[str] = []
    test_runner.test_finished.connect(lambda *result: statuses.append(result))
    test_runner.output.connect(output.append)

    run(test_runner, scripts)

    assert statuses == [("first.ps1", 0, False), ("second.ps1", 7, False)]
    assert "first output" in "".join(output)
    assert "second output" in "".join(output)
    assert not test_runner.busy


def test_runner_rejects_other_scripts_and_scripts_outside_the_tests_folder(tmp_path: Path) -> None:
    scripts_dir = tmp_path / "tests"
    scripts_dir.mkdir()
    bash = scripts_dir / "shims.sh"
    bash.write_text("#!/usr/bin/env bash\n", encoding="utf-8")
    outside = tmp_path / "outside.ps1"
    outside.write_text("exit 0\n", encoding="utf-8")
    other = scripts_dir / "notes.txt"
    other.write_text("", encoding="utf-8")
    test_runner = InstallerTestRunner(scripts_dir, tmp_path)

    for script in (bash, outside, other):
        with pytest.raises(ValueError):
            test_runner.start([script])


@pytest.fixture
def checkout(tmp_path: Path) -> Path:
    """A suite with installer tests, and a file beside them that is none."""
    root = tmp_path / "suite"
    folder = root / "tools" / "installer-tests"
    folder.mkdir(parents=True)
    (root / "portal").mkdir()
    (root / "portal" / "apps.toml").write_text("", encoding="utf-8")
    for name in ("fan.ps1", "check.ps1", "shims.sh"):
        (folder / name).write_text("exit 0\n", encoding="utf-8")
    return root


def test_window_lists_the_suites_tests(checkout: Path) -> None:
    window = MainWindow(checkout)

    assert window.windowTitle() == APP_NAME
    assert list(window._items) == ["check.ps1", "fan.ps1"]
    assert all(
        window.test_list.item(index).text() == ""
        and window._items[window.test_list.item(index).toolTip()][2].text()
        for index in range(window.test_list.count())
    )
    assert window.runner is not None and window.runner.tests_directory == suite_tests_dir(checkout)
    window.close()


def test_window_on_the_real_checkout_lists_the_suites_installer_tests() -> None:
    window = MainWindow()
    assert "portal.ps1" in window._items and all(name.endswith(".ps1") for name in window._items)
    window.close()


def test_a_checkout_without_tests_says_so(tmp_path: Path) -> None:
    window = MainWindow(tmp_path)
    assert window.runner is None
    assert "No installer tests in" in window.statusBar().currentMessage()
    assert "(.ps1 scripts)" in window.statusBar().currentMessage()
    assert not window.run_all_button.isEnabled()
    window.close()


def test_window_shows_green_check_and_red_cross_at_row_end(checkout: Path) -> None:
    window = MainWindow(checkout)
    passed_name, failed_name = list(window._items)[:2]
    _passed_item, _passed_title, _passed_checkbox, passed_status = window._items[passed_name]
    _failed_item, _failed_title, _failed_checkbox, failed_status = window._items[failed_name]

    window._test_finished(passed_name, 0, False)
    window._test_finished(failed_name, 1, False)

    assert failed_status.text() == "✗"
    assert "color: #c62828" in failed_status.styleSheet()
    assert failed_status.toolTip().endswith("exit code 1)")
    assert passed_status.text() == "✓"
    assert "color: #2e7d32" in passed_status.styleSheet()
    assert passed_status.toolTip().endswith("passed")
    window.close()


def test_window_keeps_previous_results_when_another_test_starts(checkout: Path, monkeypatch) -> None:
    window = MainWindow(checkout)
    passed_name, running_name = list(window._items)[:2]
    _item1, _title1, _checkbox1, passed_status = window._items[passed_name]

    window._test_finished(passed_name, 0, False)
    previous = (passed_status.text(), passed_status.styleSheet(), passed_status.toolTip())
    monkeypatch.setattr(window.runner, "start", lambda _scripts: None)

    window._run([window.tests_dir / running_name])
    window._test_started(running_name)

    assert (passed_status.text(), passed_status.styleSheet(), passed_status.toolTip()) == previous
    assert not window.run_all_button.isEnabled()        # no second run while one is on
    window._run_finished(False)
    assert window.run_all_button.isEnabled()
    window.close()


def test_cancel_stops_the_current_test_and_skips_queued_tests(tmp_path: Path) -> None:
    first = tmp_path / "first.ps1"
    second = tmp_path / "second.ps1"
    marker = tmp_path / "second-ran"
    first.write_text("Start-Sleep -Seconds 30\n", encoding="utf-8")
    second.write_text("New-Item -ItemType File second-ran | Out-Null\n", encoding="utf-8")
    test_runner = InstallerTestRunner(tmp_path, tmp_path)
    statuses: list[tuple[str, int, bool]] = []
    cancelled_runs: list[bool] = []
    test_runner.test_finished.connect(lambda *result: statuses.append(result))
    test_runner.run_finished.connect(cancelled_runs.append)
    test_runner.test_started.connect(lambda _name: QTimer.singleShot(500, test_runner.cancel))

    run(test_runner, [first, second], seconds=20)

    assert len(statuses) == 1
    assert statuses[0][0] == "first.ps1" and statuses[0][2]
    assert cancelled_runs == [True]
    assert not marker.exists()


def test_the_app_starts_from_its_run_ps1() -> None:
    assert (ROOT / "run.ps1").is_file()
    assert "-m installer_tests" in (ROOT / "run.ps1").read_text(encoding="utf-8")
    assert (ROOT / "installer_tests" / "__main__.py").is_file()


def test_a_second_launch_opens_no_window(qapp, monkeypatch):
    """A double-click on the Desktop icon starts the app twice: the second launch hands over to the first."""
    import installer_tests.__main__ as entry
    asked = []
    monkeypatch.setattr(entry, "create_app", lambda *a, **k: qapp)
    monkeypatch.setattr(entry.instance, "already_running", lambda app_id: asked.append(app_id) or True)
    monkeypatch.setattr("sys.argv", ["installer_tests"])
    assert entry.main() == 0 and asked == [entry.INFO.app_id]
