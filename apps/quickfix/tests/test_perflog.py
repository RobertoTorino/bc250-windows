# SPDX-License-Identifier: GPL-3.0-or-later
"""Performance Log Users: the state as the boxes show it, Turn on and Turn off only where they apply, the command
names the group and the user by their SIDs, a declined prompt changes nothing, and Turn off only removes what this
quickfix added. No test changes the real group: the elevated run is a stand-in."""

from __future__ import annotations

import pytest

from quickfix import perflog
from quickfix.pages import FrameRatePage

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


def _page(tmp_path, group, answer=True):
    page = FrameRatePage(folder=tmp_path, read=group.read, run=group.run, ask=lambda question, facts, yes: answer)
    page.refresh()
    return page


def _shown(page):
    return {caption: box.value for caption, box in page.boxes.items()}


def test_the_command_names_the_group_and_the_user_by_sid():
    command = perflog.change_command(True, USER)
    assert command[0].lower().endswith(r"system32\windowspowershell\v1.0\powershell.exe")
    assert command[-1] == f"$ErrorActionPreference = 'Stop'; Add-LocalGroupMember -SID 'S-1-5-32-559' -Member '{USER}'; exit 0"
    assert "Remove-LocalGroupMember" in perflog.change_command(False, USER)[-1]
    for wrong in ("", "S-1-5-32-544", f"{USER}'; Remove-Item C:\\", "Administrator"):
        with pytest.raises(ValueError):
            perflog.change_command(True, wrong)


def test_not_a_member_offers_turn_on_only(qapp, tmp_path):
    page = _page(tmp_path, Group())
    assert _shown(page) == {"Performance Log Users": "Not a member", "This sign-in": "—", "Added by": "—"}
    assert page.on_button.isEnabled() and not page.off_button.isEnabled()
    assert page.on_button.colored and page.off_button.colored


def test_turn_on_adds_the_user_and_asks_for_a_new_sign_in(qapp, tmp_path):
    group = Group()
    page = _page(tmp_path, group)
    assert page.turn(True) == ""
    assert group.members == [USER] and perflog.marker(tmp_path).read_text(encoding="utf-8").strip() == USER
    assert _shown(page) == {"Performance Log Users": "Member", "This sign-in": "Next sign-in", "Added by": "This app"}
    assert not page.on_button.isEnabled() and page.off_button.isEnabled()
    assert "Sign out and in again" in page.hint


def test_turn_off_removes_only_what_this_quickfix_added(qapp, tmp_path):
    group = Group(members=[USER], in_token=True)
    page = _page(tmp_path, group)
    assert _shown(page)["Added by"] == "Someone else" and not page.off_button.isEnabled()
    perflog.marker(tmp_path).write_text(USER + "\n", encoding="utf-8")
    page.refresh()
    assert _shown(page) == {"Performance Log Users": "Member", "This sign-in": "Active", "Added by": "This app"}
    assert page.turn(False) == ""
    assert group.members == [] and not perflog.marker(tmp_path).exists()


def test_a_declined_question_or_prompt_changes_nothing(qapp, tmp_path):
    group = Group()
    assert _page(tmp_path, group, answer=False).turn(True) == "asked" and group.commands == []
    group = Group(code=perflog.ERROR_CANCELLED)
    page = _page(tmp_path, group)
    assert page.turn(True) == "Windows' prompt was declined. Nothing changed."
    assert group.members == [] and not perflog.marker(tmp_path).exists()
    group.code = 1
    assert "code 1" in page.turn(True)


def test_the_real_reading_needs_no_administrator():
    access = perflog.read()
    assert access.user.startswith("S-1-5-21-") and perflog.group_name()
    assert access.member == (access.user in perflog.members())
