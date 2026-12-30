# SPDX-License-Identifier: GPL-3.0-or-later
"""Turning the service on and off. The window reads its state as the user. A change goes through a second copy of the app,
which Windows' prompt starts as administrator with --set (elevated.py) and which does that one thing. What it changes,
and the way back:

* on: the program is copied to %ProgramFiles%\\bc250-windows-suite\\Logwatch Service, where only an administrator can change
  it, the folder %ProgramData%\\bc250-windows-suite\\logwatch is made for the lines, and Windows gets the service
  LogwatchService, which starts with Windows and again after a failure. Windows' Task Scheduler gets the task BC250 Logwatch
  Service. It starts the app with --failed, as the user and with the user's own rights, when Windows logs that the service
  failed, and a minute after the user signs in. off takes the service, the task and the copy away, and keeps the lines.
* purge: the lines are deleted while the service is off. While it runs, it does that itself.
* uninstall: off, for the app's uninstall. remove: that and the lines, for its --purge."""

from __future__ import annotations

import ctypes
import json
import os
import re
import shutil
import subprocess
import sys
import time
from ctypes import wintypes as w
from pathlib import Path
from xml.sax.saxutils import escape

from bc250_core import applog
from bc250_core.platform import NO_WINDOW, SUITE, local_data, roaming_config

from . import APP_ID, EXE_NAME, __version__, places
from .records import SERVICE
from .service import CHANGED, NAME, PURGE, RUNNING
from .store import Store

TASK = "BC250 Logwatch Service"
# Service Control Manager's events: did not start, ended with an error, ended by itself
FAILURES = (7000, 7023, 7024, 7031, 7034)
ACTIONS = ("on", "off", "purge", "uninstall", "remove")
DONE, FAILED, BAD, NOT_BUILT = 0, 1, 2, 3
WHY = {FAILED: "Windows did not allow it. The log has the details.", BAD: "The app asked for something unknown.",
       NOT_BUILT: "The service needs the installed app, not a checkout."}
WAIT = 40                               # s for the service to start or stop
_SID = re.compile(r"S-1-[0-9-]{5,180}")
QUERY_CONFIG, QUERY_STATUS, USER_CONTROL = 0x1, 0x4, 0x100


# --- The window's side: no administrator ----------------------------------------------------------------------------

def _with_service(access: int, use):
    """What use(advapi, handle) gives for the service; None when there is none."""
    if sys.platform != "win32":
        return None
    advapi = ctypes.WinDLL("advapi32", use_last_error=True)
    advapi.OpenSCManagerW.restype = advapi.OpenServiceW.restype = ctypes.c_void_p
    advapi.OpenSCManagerW.argtypes = [w.LPCWSTR, w.LPCWSTR, w.DWORD]
    advapi.OpenServiceW.argtypes = [ctypes.c_void_p, w.LPCWSTR, w.DWORD]
    advapi.QueryServiceStatus.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
    advapi.ControlService.argtypes = [ctypes.c_void_p, w.DWORD, ctypes.c_void_p]
    advapi.CloseServiceHandle.argtypes = [ctypes.c_void_p]
    manager = advapi.OpenSCManagerW(None, None, 1)                      # connect
    if not manager:
        return None
    try:
        service = advapi.OpenServiceW(manager, NAME, access)
        if not service:
            return None
        try:
            return use(advapi, service)
        finally:
            advapi.CloseServiceHandle(service)
    finally:
        advapi.CloseServiceHandle(manager)


def state() -> int | None:
    """The service's state as Windows numbers it, RUNNING for one that records; None when it is not there."""
    def ask(advapi, service) -> int | None:
        status = (w.DWORD * 7)()
        return status[1] if advapi.QueryServiceStatus(service, status) else None
    return _with_service(QUERY_STATUS, ask)


def process() -> int:
    """The id of the service's process, 0 while it does not run. After a crash Windows starts it as another one."""
    def ask(advapi, service) -> int:
        status, size = (w.DWORD * 9)(), w.DWORD()
        advapi.QueryServiceStatusEx.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p, w.DWORD, ctypes.c_void_p]
        return status[7] if advapi.QueryServiceStatusEx(service, 0, status, ctypes.sizeof(status), ctypes.byref(size)) else 0
    return _with_service(QUERY_STATUS, ask) or 0


def tell(code: int) -> bool:
    """One of the two numbers the service listens to: CHANGED or PURGE."""
    return bool(_with_service(USER_CONTROL, lambda advapi, service: advapi.ControlService(service, code, (w.DWORD * 7)())))


def installed_version() -> str:
    """The version of the service's own copy: older than the app when Windows' question at an update was declined."""
    try:
        return str(json.loads(places.install().read_text(encoding="utf-8")).get("version", ""))
    except (OSError, ValueError):
        return ""


def arguments(action: str) -> list[str]:
    """What the elevated copy gets: the user's own folders go along, since the administrator can be somebody else."""
    return ["--set", action, "--home", str(local_data()), "--config", str(roaming_config()), "--user", user_sid()]


def user_sid(run=subprocess.run) -> str:
    try:
        out = run(["whoami.exe", "/user", "/fo", "csv", "/nh"], capture_output=True, text=True, errors="replace", timeout=10,
                  creationflags=NO_WINDOW).stdout or ""
    except (OSError, subprocess.SubprocessError):
        return ""
    found = _SID.search(out)
    return found[0] if found else ""


# --- The elevated copy ----------------------------------------------------------------------------------------------

def elevated_main(given: list[str]) -> int:
    """--set <action> --home <folder> --config <folder> --user <SID>. The exit code is the answer."""
    applog.setup(APP_ID, private=True)
    log = applog.logger(APP_ID)
    values = dict(zip(given[1::2], given[2::2], strict=False))
    home, config, user = (values.get(key, "") for key in ("--home", "--config", "--user"))
    if not given or given[0] not in ACTIONS or not _SID.fullmatch(user) or not all(
            os.path.isabs(folder) and os.path.isdir(folder) for folder in (home, config)):
        return BAD
    try:
        code = perform(given[0], home, config, user)
    except (OSError, subprocess.SubprocessError) as error:
        log.error("%s: %s failed: %s", SERVICE, given[0], error)
        return FAILED
    if code == DONE:
        log.info("%s: %s done", SERVICE, given[0], extra={"kind": applog.CHANGE})
    else:
        log.error("%s: %s not done: %s", SERVICE, given[0], WHY[code])
    return code


def perform(action: str, home: str, config: str, user: str) -> int:
    if action == "on":
        return _on(home, config, user)
    if action == "off":
        return _off()
    if action == "purge":
        Store(places.days()).purge()
        return DONE
    code = _off()
    if action == "remove" and code == DONE:
        shutil.rmtree(places.data(), ignore_errors=True)
    return code


def _run(*command: str, fine: tuple[int, ...] = (0,)) -> int:
    done = subprocess.run(command, capture_output=True, text=True, errors="replace", timeout=120, creationflags=NO_WINDOW)
    if done.returncode not in fine:
        raise OSError(done.returncode, f"{command[0]} {command[1]}: {' '.join((done.stdout + done.stderr).split())[:300]}")
    return done.returncode


def _wait(wanted) -> bool:
    end = time.monotonic() + WAIT
    while time.monotonic() < end:
        if wanted(state()):
            return True
        time.sleep(0.25)
    return False


def _folder(user: str) -> None:
    """The service's folder: the service and an administrator change it, the user reads it, nobody else sees it."""
    folder = places.data()
    folder.mkdir(parents=True, exist_ok=True)
    if os.path.realpath(folder) != str(folder):
        raise OSError(f"{folder} is a link to somewhere else")
    # Somebody could have made the folder before us, and would own it
    _run("icacls.exe", str(folder), "/setowner", "*S-1-5-32-544", "/T", "/C", "/Q")
    _run("icacls.exe", str(folder), "/inheritance:r", "/grant:r", "*S-1-5-18:(OI)(CI)F", "*S-1-5-32-544:(OI)(CI)F",
         f"*{user}:(OI)(CI)RX", "/Q")
    places.days().mkdir(exist_ok=True)


def _on(home: str, config: str, user: str) -> int:
    if not getattr(sys, "frozen", False):
        return NOT_BUILT                    # a checkout's Python is the user's: the service would run what anyone changes
    if state() is not None:
        _off()
    _folder(user)
    target, new = places.program(), places.program().with_name("Logwatch Service.new")
    shutil.rmtree(new, ignore_errors=True)
    shutil.copytree(Path(sys.executable).parent, new)
    shutil.rmtree(target, ignore_errors=True)
    new.rename(target)
    places.install().write_text(json.dumps({"home": home, "config": config, "version": __version__}), encoding="utf-8")
    _run("sc.exe", "create", NAME, "binPath=", f'"{target / (EXE_NAME + ".exe")}" --service', "start=", "auto",
         "DisplayName=", SERVICE)
    _run("sc.exe", "description", NAME, "Keeps the logs of the GPU driver, Windows, the BC250 suite's apps and the games.")
    _run("sc.exe", "failure", NAME, "reset=", "86400", "actions=", "restart/5000/restart/30000/restart/60000")
    _run("sc.exe", "failureflag", NAME, "1")                             # also when it ends itself with an error
    _add_task(home, user)
    _run("sc.exe", "start", NAME)
    return DONE if _wait(lambda now: now == RUNNING) else FAILED


def task(home: str, user: str) -> str:
    """The task as Task Scheduler reads it. It runs the user's own app, never with more rights than the user has."""
    events = " or ".join(f"EventID={number}" for number in FAILURES)
    query = (f"<QueryList><Query Id=\"0\" Path=\"System\"><Select Path=\"System\">*[System[Provider[@Name='Service Control Manager'] "
             f"and ({events})]] and *[EventData[Data[@Name='param1']='{SERVICE}']]</Select></Query></QueryList>")
    program = os.path.join(home, SUITE, APP_ID, "app", f"{EXE_NAME}.exe")
    return f"""<?xml version="1.0" encoding="UTF-16"?>
<Task version="1.2" xmlns="http://schemas.microsoft.com/windows/2004/02/mit/task">
  <RegistrationInfo><Description>Tells you when {SERVICE} failed.</Description></RegistrationInfo>
  <Triggers>
    <EventTrigger><Subscription>{escape(query)}</Subscription>
      <ValueQueries><Value name="id">Event/System/EventID</Value></ValueQueries></EventTrigger>
    <LogonTrigger><UserId>{user}</UserId><Delay>PT1M</Delay></LogonTrigger>
  </Triggers>
  <Principals><Principal id="Author"><UserId>{user}</UserId><LogonType>InteractiveToken</LogonType>
    <RunLevel>LeastPrivilege</RunLevel></Principal></Principals>
  <Settings><MultipleInstancesPolicy>IgnoreNew</MultipleInstancesPolicy>
    <DisallowStartIfOnBatteries>false</DisallowStartIfOnBatteries><StopIfGoingOnBatteries>false</StopIfGoingOnBatteries>
    <ExecutionTimeLimit>PT12H</ExecutionTimeLimit></Settings>
  <Actions Context="Author"><Exec><Command>{escape(program)}</Command><Arguments>--failed $(id)</Arguments></Exec></Actions>
</Task>
"""


def _add_task(home: str, user: str) -> None:
    path = places.data() / "task.xml"
    path.write_text(task(home, user), encoding="utf-16")
    try:
        _run("schtasks.exe", "/create", "/f", "/tn", TASK, "/xml", str(path))
    finally:
        path.unlink(missing_ok=True)


def _off() -> int:
    _run("schtasks.exe", "/end", "/tn", TASK, fine=(0, 1))                # a message can still wait for a game
    _run("schtasks.exe", "/delete", "/f", "/tn", TASK, fine=(0, 1))       # 1: there is none
    if state() is not None:
        _run("sc.exe", "stop", NAME, fine=(0, 1062))                    # 1062: it did not run
        if not _wait(lambda now: now in (None, 1)):
            return FAILED
        _run("sc.exe", "delete", NAME, fine=(0, 1072))                  # 1072: it goes when its last user closes it
        _wait(lambda now: now is None)
    for _try in range(20):                                              # its program can take a moment to end
        shutil.rmtree(places.program(), ignore_errors=True)
        if not places.program().exists():
            return DONE
        time.sleep(0.5)
    return FAILED


__all__ = ["ACTIONS", "CHANGED", "DONE", "PURGE", "RUNNING", "WHY", "arguments", "elevated_main", "installed_version", "perform", "process", "state", "tell", "user_sid"]
