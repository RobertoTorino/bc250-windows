# SPDX-License-Identifier: GPL-3.0-or-later
"""The engine's integrity check: a release refuses an engine without its recorded SHA-256, a checkout runs it and
says so."""

from __future__ import annotations

import hashlib

from board_test import integrity
from board_test.integrity import BLOCKED, DEVELOPMENT, blocked_message, check_engine, warning


def _engine(tmp_path, text: bytes = b"Write-Output 'test'\n"):
    path = tmp_path / "board-test.ps1"
    path.write_bytes(text)
    return path, hashlib.sha256(text).hexdigest()


def test_a_release_runs_its_own_engine(tmp_path):
    path, digest = _engine(tmp_path)
    verdict = check_engine(path, digest)
    assert verdict.release and verdict.ok and not verdict.blocked


def test_a_release_refuses_a_changed_engine(tmp_path):
    path, digest = _engine(tmp_path)
    path.write_bytes(b"Write-Output 'changed'\n")
    verdict = check_engine(path, digest)
    assert verdict.blocked and "does not match this release" in verdict.problems[0]


def test_a_release_without_a_checksum_is_blocked(tmp_path):
    path, _digest = _engine(tmp_path)
    verdict = check_engine(path, "", release=True)
    assert verdict.blocked and "No checksum" in verdict.problems[0]


def test_a_missing_or_odd_engine_is_refused(tmp_path):
    path, digest = _engine(tmp_path)
    assert check_engine(tmp_path / "gone.ps1", digest).blocked
    assert "not a regular file" in check_engine(tmp_path, digest).problems[0]
    path.write_bytes(b"\0" * (integrity.MAX_ENGINE_BYTES + 1))
    assert "unexpectedly large" in check_engine(path, digest).problems[0]


def test_the_checkout_runs_its_engine(tmp_path, monkeypatch):
    monkeypatch.setattr(integrity, "ENGINE_SHA256", {})
    path, _digest = _engine(tmp_path)
    verdict = check_engine(path)
    assert not verdict.release and not verdict.ok and not verdict.blocked


def test_the_recorded_checksum_is_the_engines_own(tmp_path, monkeypatch):
    path, digest = _engine(tmp_path)
    monkeypatch.setattr(integrity, "ENGINE_SHA256", {"other.ps1": "0" * 64, path.name: digest.upper()})
    assert check_engine(path).ok


def test_the_checkout_has_no_recorded_checksum():
    """tools/stage_app.py writes _build_info.py into the release tree only, never into the checkout."""
    assert integrity.ENGINE_SHA256 == {}


def test_no_user_folder_in_the_problems(tmp_path, monkeypatch):
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    verdict = check_engine(tmp_path / "board-test.ps1", "0" * 64)
    assert str(tmp_path) not in verdict.problems[0] and "%LOCALAPPDATA%" in verdict.problems[0]


def test_the_line_of_the_verdict(tmp_path):
    path, digest = _engine(tmp_path)
    assert warning(check_engine(path, "")) == DEVELOPMENT
    path.write_bytes(b"changed\n")
    verdict = check_engine(path, digest)
    assert warning(verdict) == BLOCKED and blocked_message(verdict).endswith("Reinstall the app to restore it.")
    assert warning(check_engine(path, hashlib.sha256(b"changed\n").hexdigest())) == ""
