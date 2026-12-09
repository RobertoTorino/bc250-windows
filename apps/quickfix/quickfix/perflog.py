# SPDX-License-Identifier: GPL-3.0-or-later
"""Performance Log Users: Windows' local group whose members may start event traces. PresentMon records a game's
frames with such a trace, so without an administrator it needs its user in this group (its own message: "PresentMon
requires either administrative privileges or to be run by a user in the "Performance Log Users" user group").

The group is found by its fixed SID, S-1-5-32-559, so its translated name does not matter. Its members are read as
your own user (NetLocalGroupGetMembers). A change runs PowerShell's Add-LocalGroupMember or Remove-LocalGroupMember as
administrator, after one Windows prompt. The member is given by its SID, read in this unelevated process: an
administrator who approves the prompt for a standard user would otherwise be the one added. Windows reads a user's
groups at sign-in, so a change counts from the next sign-in.

Turn off only removes a membership this quickfix added: it keeps a marker with the SID it added in its data folder
(never the registry)."""

from __future__ import annotations

import ctypes
import os
import re
import subprocess
from collections.abc import Callable
from ctypes import wintypes as w
from dataclasses import dataclass
from pathlib import Path

from bc250_core.platform import app_data

from . import APP_ID

GROUP_SID = "S-1-5-32-559"
MARKER = "perflog-added.txt"
_USER_SID = r"S-1-5-21(-\d+)+"
SEE_MASK_NOCLOSEPROCESS = 0x00000040
INFINITE = 0xFFFFFFFF
ERROR_CANCELLED = 1223              # the prompt was declined
TOKEN_QUERY = 0x0008
TOKEN_USER = 1                      # TOKEN_INFORMATION_CLASS
MAX_PREFERRED_LENGTH = 0xFFFFFFFF


@dataclass(frozen=True)
class Access:
    user: str               # your SID, "" when it could not be read
    member: bool            # your account is in the group
    active: bool            # this sign-in has the group: PresentMon can trace now
    ours: bool              # this quickfix added you


# --- Reading, as your own user ------------------------------------------------------------------------------------

def _sid_text(sid) -> str:
    advapi = ctypes.WinDLL("advapi32", use_last_error=True)
    advapi.ConvertSidToStringSidW.argtypes = [ctypes.c_void_p, ctypes.POINTER(w.LPWSTR)]
    text = w.LPWSTR()
    if not advapi.ConvertSidToStringSidW(sid, ctypes.byref(text)):
        return ""
    try:
        return text.value or ""
    finally:
        ctypes.windll.kernel32.LocalFree(text)


def user_sid() -> str:
    """The SID of the user this process runs as, from its token."""
    advapi = ctypes.WinDLL("advapi32", use_last_error=True)
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.GetCurrentProcess.restype = w.HANDLE
    advapi.OpenProcessToken.argtypes = [w.HANDLE, w.DWORD, ctypes.POINTER(w.HANDLE)]
    advapi.GetTokenInformation.argtypes = [w.HANDLE, ctypes.c_int, ctypes.c_void_p, w.DWORD, ctypes.POINTER(w.DWORD)]
    token = w.HANDLE()
    if not advapi.OpenProcessToken(kernel.GetCurrentProcess(), TOKEN_QUERY, ctypes.byref(token)):
        return ""
    try:
        size = w.DWORD()
        advapi.GetTokenInformation(token, TOKEN_USER, None, 0, ctypes.byref(size))
        buffer = ctypes.create_string_buffer(size.value)
        if not advapi.GetTokenInformation(token, TOKEN_USER, buffer, size, ctypes.byref(size)):
            return ""
        return _sid_text(ctypes.c_void_p.from_buffer(buffer).value)    # TOKEN_USER starts with the SID's pointer
    finally:
        kernel.CloseHandle(token)


def _group_sid():
    advapi = ctypes.WinDLL("advapi32", use_last_error=True)
    advapi.ConvertStringSidToSidW.argtypes = [w.LPCWSTR, ctypes.POINTER(ctypes.c_void_p)]
    sid = ctypes.c_void_p()
    return sid if advapi.ConvertStringSidToSidW(GROUP_SID, ctypes.byref(sid)) else None


def group_name() -> str:
    """The group's name in this Windows' language."""
    sid = _group_sid()
    if sid is None:
        return ""
    advapi = ctypes.WinDLL("advapi32", use_last_error=True)
    advapi.LookupAccountSidW.argtypes = [w.LPCWSTR, ctypes.c_void_p, w.LPWSTR, ctypes.POINTER(w.DWORD), w.LPWSTR,
                                         ctypes.POINTER(w.DWORD), ctypes.POINTER(ctypes.c_int)]
    try:
        name, domain = ctypes.create_unicode_buffer(256), ctypes.create_unicode_buffer(256)
        n, d, use = w.DWORD(256), w.DWORD(256), ctypes.c_int()
        found = advapi.LookupAccountSidW(None, sid, name, ctypes.byref(n), domain, ctypes.byref(d), ctypes.byref(use))
        return name.value if found else ""
    finally:
        ctypes.windll.kernel32.LocalFree(sid)


def members() -> list[str]:
    """The SIDs in the group (NetLocalGroupGetMembers, level 0); [] when they could not be read."""
    name = group_name()
    if not name:
        return []
    netapi = ctypes.WinDLL("netapi32")
    netapi.NetLocalGroupGetMembers.argtypes = [w.LPCWSTR, w.LPCWSTR, w.DWORD, ctypes.POINTER(ctypes.c_void_p),
                                               w.DWORD, ctypes.POINTER(w.DWORD), ctypes.POINTER(w.DWORD),
                                               ctypes.c_void_p]
    buffer, read, total = ctypes.c_void_p(), w.DWORD(), w.DWORD()
    if netapi.NetLocalGroupGetMembers(None, name, 0, ctypes.byref(buffer), MAX_PREFERRED_LENGTH, ctypes.byref(read),
                                      ctypes.byref(total), None) != 0:
        return []
    try:
        sids = (ctypes.c_void_p * read.value).from_address(buffer.value) if read.value else []
        return [text for sid in sids if (text := _sid_text(sid))]
    finally:
        netapi.NetApiBufferFree(buffer)


def active() -> bool:
    """Whether this sign-in's token has the group (CheckTokenMembership)."""
    sid = _group_sid()
    if sid is None:
        return False
    advapi = ctypes.WinDLL("advapi32", use_last_error=True)
    advapi.CheckTokenMembership.argtypes = [w.HANDLE, ctypes.c_void_p, ctypes.POINTER(w.BOOL)]
    try:
        found = w.BOOL()
        return bool(advapi.CheckTokenMembership(None, sid, ctypes.byref(found)) and found.value)
    finally:
        ctypes.windll.kernel32.LocalFree(sid)


def marker(folder: Path | None = None) -> Path:
    return (folder or app_data(APP_ID)) / MARKER


def read(folder: Path | None = None, user: Callable[[], str] = user_sid, listed: Callable[[], list[str]] = members,
         in_token: Callable[[], bool] = active) -> Access:
    sid = user()
    mark = marker(folder)
    ours = mark.is_file() and mark.read_text(encoding="utf-8").strip() == sid != ""
    return Access(sid, bool(sid) and sid in listed(), in_token(), ours)


# --- The change, as administrator ---------------------------------------------------------------------------------

def change_command(on: bool, sid: str) -> list[str]:
    """PowerShell that adds *sid* to the group or removes it. *sid* is a user's SID and nothing else."""
    if not re.fullmatch(_USER_SID, sid):
        raise ValueError(f"not a user's SID: {sid!r}")
    verb = "Add" if on else "Remove"
    script = (f"$ErrorActionPreference = 'Stop'; {verb}-LocalGroupMember -SID '{GROUP_SID}' -Member '{sid}'; exit 0")
    return [_powershell(), "-NoLogo", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass",
            "-WindowStyle", "Hidden", "-Command", script]


def _powershell() -> str:
    return str(Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32" / "WindowsPowerShell" / "v1.0"
               / "powershell.exe")


class _ShellExecuteInfo(ctypes.Structure):
    _fields_ = [("cbSize", w.DWORD), ("fMask", w.ULONG), ("hwnd", w.HWND), ("lpVerb", w.LPCWSTR),
                ("lpFile", w.LPCWSTR), ("lpParameters", w.LPCWSTR), ("lpDirectory", w.LPCWSTR), ("nShow", ctypes.c_int),
                ("hInstApp", w.HINSTANCE), ("lpIDList", ctypes.c_void_p), ("lpClass", w.LPCWSTR),
                ("hkeyClass", w.HKEY), ("dwHotKey", w.DWORD), ("hIcon", w.HANDLE), ("hProcess", w.HANDLE)]


def run_elevated(command: list[str]) -> int:
    """Windows' prompt, then *command* as administrator, waited for: its exit code, or ERROR_CANCELLED when the
    prompt was declined (Win Webcam Manager's way)."""
    shell = ctypes.WinDLL("shell32", use_last_error=True)
    shell.ShellExecuteExW.argtypes = [ctypes.POINTER(_ShellExecuteInfo)]
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.WaitForSingleObject.argtypes = [w.HANDLE, w.DWORD]
    kernel.GetExitCodeProcess.argtypes = [w.HANDLE, ctypes.POINTER(w.DWORD)]
    kernel.CloseHandle.argtypes = [w.HANDLE]
    run = _ShellExecuteInfo(cbSize=ctypes.sizeof(_ShellExecuteInfo), fMask=SEE_MASK_NOCLOSEPROCESS, lpVerb="runas",
                            lpFile=command[0], lpParameters=subprocess.list2cmdline(command[1:]), nShow=0)
    if not shell.ShellExecuteExW(ctypes.byref(run)):
        return ctypes.get_last_error() or ERROR_CANCELLED
    try:
        kernel.WaitForSingleObject(run.hProcess, INFINITE)
        code = w.DWORD()
        kernel.GetExitCodeProcess(run.hProcess, ctypes.byref(code))
        return code.value
    finally:
        kernel.CloseHandle(run.hProcess)


def change(on: bool, sid: str, folder: Path | None = None, run: Callable[[list[str]], int] = run_elevated) -> str:
    """Add or remove *sid*; "" when it worked, else what to tell the user. The marker follows the change."""
    code = run(change_command(on, sid))
    if code == ERROR_CANCELLED:
        return "Windows' prompt was declined. Nothing changed."
    if code != 0:
        return f"The change did not go through. PowerShell ended with code {code}."
    mark = marker(folder)
    if on:
        mark.parent.mkdir(parents=True, exist_ok=True)
        mark.write_text(sid + "\n", encoding="utf-8")
    else:
        mark.unlink(missing_ok=True)
    return ""
