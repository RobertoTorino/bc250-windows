# SPDX-License-Identifier: GPL-3.0-or-later
"""Performance Log Users: the state as the boxes show it, Turn on and Turn off only where they apply, the command
names the group and the user by their SIDs, a declined prompt changes nothing, and Turn off only removes what this
quickfix added. No test changes the real group: the elevated run is a stand-in."""

from __future__ import annotations

import pytest

from quickfix import perflog
from quickfix.windows import PerfLogWindow

USER = "S-1-5-21-1111111111-2222222222-3333333333-1001"


class Group:
    """The group as a stand-in: run() applies the command's change to it."""

    def __init__(self, members=(), in_token=False, code=0):
        self.members, self.in_token, self.code = list(members), in_token, code
        self.commands: list[list[str]] = []

    def read(self, folder):
        return perflog.read(folder, user=lambda: USER, listed=lambda: self.members, in_token=lambda: self.in_token)

    def run(self, command):
        self.commands.append(command)
        if self.code == 0:
            script = command[-1]
            if script.startswith("$ErrorActionPreference = 'Stop'; Add-"):
                self.members.append(USER)
            elif USER in self.members:
                self.members.remove(USER)
        return self.code


def _window(tmp_path, group, answer=True):
    return PerfLogWindow(folder=tmp_path, read=group.read, run=group.run, ask=lambda title, text: answer)


def _shown(window):
    return {caption: box.value.text() for caption, box in window.boxes.items()}


def test_the_command_names_the_group_and_the_user_by_sid():
    command = perflog.change_command(True, USER)
    assert command[0].lower().endswith(r"system32\windowspowershell\v1.0\powershell.exe")
    assert command[-1] == f"$ErrorActionPreference = 'Stop'; Add-LocalGroupMember -SID 'S-1-5-32-559' -Member '{USER}'; exit 0"
    assert "Remove-LocalGroupMember" in perflog.change_command(False, USER)[-1]
    for wrong in ("", "S-1-5-32-544", f"{USER}'; Remove-Item C:\\", "Administrator"):
        with pytest.raises(ValueError):
            perflog.change_command(True, wrong)


def test_not_a_member_offers_turn_on_only(qapp, tmp_path):
    window = _window(tmp_path, Group())
    assert _shown(window) == {"Group": "Not a member", "This sign-in": "—", "Added by": "—"}
    assert window.on_button.isEnabled() and not window.off_button.isEnabled()
    window.close()


def test_turn_on_adds_the_user_and_asks_for_a_new_sign_in(qapp, tmp_path):
    group = Group()
    window = _window(tmp_path, group)
    assert window.turn(True) == ""
    assert group.members == [USER] and perflog.marker(tmp_path).read_text(encoding="utf-8").strip() == USER
    assert _shown(window) == {"Group": "Member", "This sign-in": "Next sign-in", "Added by": "This quickfix"}
    assert not window.on_button.isEnabled() and window.off_button.isEnabled()
    assert "Sign out and in again" in window.note.text()
    window.close()


def test_turn_off_removes_only_what_this_quickfix_added(qapp, tmp_path):
    group = Group(members=[USER], in_token=True)
    window = _window(tmp_path, group)
    assert _shown(window)["Added by"] == "Someone else" and not window.off_button.isEnabled()
    perflog.marker(tmp_path).write_text(USER + "\n", encoding="utf-8")
    window.refresh()
    assert _shown(window) == {"Group": "Member", "This sign-in": "Active", "Added by": "This quickfix"}
    assert window.turn(False) == ""
    assert group.members == [] and not perflog.marker(tmp_path).exists()
    window.close()


def test_a_declined_question_or_prompt_changes_nothing(qapp, tmp_path, monkeypatch):
    group = Group()
    assert _window(tmp_path, group, answer=False).turn(True) == "asked" and group.commands == []
    monkeypatch.setattr("quickfix.windows.QMessageBox.warning", lambda *args: None)
    group = Group(code=perflog.ERROR_CANCELLED)
    window = _window(tmp_path, group)
    assert window.turn(True) == "Windows' prompt was declined. Nothing changed."
    assert group.members == [] and not perflog.marker(tmp_path).exists()
    group.code = 1
    assert "code 1" in window.turn(True)
    window.close()


def test_the_real_reading_needs_no_administrator():
    access = perflog.read()
    assert access.user.startswith("S-1-5-21-") and perflog.group_name()
    assert access.member == (access.user in perflog.members())
