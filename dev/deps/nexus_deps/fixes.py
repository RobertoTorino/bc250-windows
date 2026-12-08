# SPDX-License-Identifier: GPL-3.0-or-later
"""What Fix does about a check (owner, 07-11-2026: a tool to fix missing dependencies).

plan() turns a CheckResult into steps, each one command the window shows before it runs anything:
  * pip: a Python package that is missing, at a version an app does not accept, or that must be updated (an app
    wants a newer one, or a newer release fixes a known vulnerability), installed into the app's own venv with the
    specifiers of the apps that run in it. One step per venv. A vulnerability's fix that an app does not accept
    (paramiko 5.0.0 for an app that wants <5) is no step: the window says the app must be updated first. An
    installed app's program carries its packages (dependencies.is_program()): no pip reaches them, so it is no
    step either; a release of the app brings them.
A step with packages lists each one with a checkbox in the question: only the checked ones are installed or updated
(owner, 19-11-2026: "no checkmark, no update/install"); chosen() makes the plan of what stays checked.
  * winget: a missing tool an installed app needs, when the catalog names its winget package; else the app's manual
    says how.
Optional tools are not part of Fix: the apps work without them. The machine's own updates (system.py: winget, Rust,
the development venv) bring a step each; the window adds them to this plan.

reminder() is the hourly check's text (core's hourly.py, --hourly): what the window would count, a line each."""

from __future__ import annotations

import sys
from collections.abc import Callable
from dataclasses import dataclass, replace
from pathlib import Path

from . import CHECKOUT
from .dependencies import (CheckResult, DependencyStatus, EnvironmentVersion, is_program, refused_fix, tool_need,
                           venv_python)

MOVE_REQUIREMENT = Path("tools") / "move_requirement.py"   # in the checkout: raises the apps' cap on a package


@dataclass(frozen=True)
class Step:
    kind: str                            # "pip", "winget", "rustup", "pin" (an emulator card's Move pin) or
    #                                      "cap" (a package card's Move cap)
    title: str                           # what it does, for the confirmation and the log
    command: tuple[str, ...]
    packages: tuple[str, ...] = ()       # the last words of command: a checkbox each in the question

    def choose(self, names: tuple[str, ...]) -> Step | None:
        """This step for *names* alone (the checked packages, in this step's order); None when none is left."""
        kept = tuple(name for name in self.packages if name in names)
        if not kept:
            return None
        if kept == self.packages:
            return self
        command = self.command[:len(self.command) - len(self.packages)] + kept
        return replace(self, command=command, packages=kept)


def cap_step(status: DependencyStatus, names: Callable[[str], str] = str, checkout: Path = CHECKOUT) -> Step | None:
    """Move cap for a package's card (owner, 04-12-2026): the checkout's tools/move_requirement.py for that package,
    which raises the apps' caps so they take PyPI's latest release. None when no cap leaves it out, or when the
    checkout has no such tool."""
    tool = checkout / MOVE_REQUIREMENT
    owners = status.capped
    if not owners or not tool.is_file():
        return None
    apps = ", ".join(names(owner) for owner in owners)
    return Step("cap", f"The cap of {apps} on {status.dependency.name}, to take {status.latest}, in this checkout",
                (sys.executable, str(tool), status.dependency.name))


@dataclass(frozen=True)
class Plan:
    steps: tuple[Step, ...] = ()
    manual: tuple[str, ...] = ()         # missing tools Fix cannot install: the app's manual says how

    def chosen(self, names: dict[int, tuple[str, ...]]) -> Plan:
        """The plan with the checked packages alone: *names* maps a step's index to its checked packages; a step
        without packages stays as it is, one with none checked goes."""
        steps = (step.choose(names.get(index, ())) if step.packages else step for index, step in enumerate(self.steps))
        return Plan(tuple(step for step in steps if step is not None), self.manual)

    def __bool__(self) -> bool:
        return bool(self.steps)


def _broken(status: DependencyStatus, env: EnvironmentVersion) -> bool:
    """Fix has something to install here. Not when all that is wrong is a vulnerability whose fix is a release
    the app does not accept: pip cannot meet both, and the app must move to that release first."""
    if not env.version or env.unmet or env.outdated:
        return True
    return bool(env.fixes) and not refused_fix(status.dependency, env)[1]


def requirement(status: DependencyStatus, env: EnvironmentVersion) -> str:
    """The pip requirement for one venv: the specifiers of the apps that run in it, and the release that fixes a
    known vulnerability of the installed version, when the apps accept that release."""
    wanted = {source.owner: source.specifier for source in status.dependency.sources}
    specifiers = list(dict.fromkeys(wanted[owner] for owner in env.owners if wanted.get(owner)))
    fixed, refusing = refused_fix(status.dependency, env)
    if fixed and not refusing:
        specifiers.append(">=" + fixed)
    return status.dependency.name + ",".join(specifiers)


# winget installs the package for this user where it can; Windows asks for an administrator where it cannot
WINGET_INSTALL = ("--exact", "--accept-source-agreements", "--accept-package-agreements", "--disable-interactivity")

def plan(result: CheckResult) -> Plan:
    per_venv: dict[str, list[str]] = {}
    names: dict[str, list[str]] = {}
    for status in result.packages:
        for env in status.environments:
            if _broken(status, env) and not is_program(env.environment):
                per_venv.setdefault(env.environment, []).append(requirement(status, env))
                names.setdefault(env.environment, []).append(status.dependency.name)
    steps = [Step("pip", f"{', '.join(names[venv])} into {venv}",
                  (str(venv_python(venv)), "-m", "pip", "install", "--disable-pip-version-check", "--upgrade", *reqs))
             for venv, reqs in per_venv.items()]

    needed = [item.tool for item in result.tools
              if not item.path and not item.note and tool_need(item.tool, result.installed) == "required"]
    steps += [Step("winget", f"{tool.name} with winget", ("winget", "install", "--id", tool.winget, *WINGET_INSTALL))
              for tool in needed if tool.winget]
    manual = [tool.name for tool in needed if not tool.winget]
    return Plan(tuple(steps), tuple(manual))


# --- The hourly check ---------------------------------------------------------------------------------------------

def problems(result: CheckResult) -> list[str]:
    """What the window counts as missing or to update, in a line each."""
    lines = []
    missing = sorted({status.dependency.name for status in result.packages
                      if any(not env.version or env.unmet for env in status.environments)})
    update = sorted({status.dependency.name for status in result.packages if status.needs_update} - set(missing))
    tools = [item.tool.name for item in result.tools
             if not item.path and not item.note and tool_need(item.tool, result.installed) == "required"]
    if missing:
        lines.append(f"Python packages missing or at a wrong version: {', '.join(missing)}.")
    if update:
        lines.append(f"Python packages to update: {', '.join(update)}.")
    if tools:
        lines.append(f"Tools an installed app needs: {', '.join(tools)}.")
    return lines


def system_lines(sources: tuple) -> list[str]:
    """The machine's updates, the emulators' and the pins' news: which sources have them, how many, and what to know
    beside."""
    outdated = ", ".join(f"{source.name} ({len(source.updates)})" for source in sources if source.outdated)
    lines = [f"Updates: {outdated}."] if outdated else []
    lines.extend(source.note for source in sources if source.note and source.outdated)
    return lines


def reminder(result: CheckResult | None, sources: tuple = ()):
    """The hourly check's note: "" when nothing needs the user; it offers Fix when Fix can do something about it."""
    from bc250_core.hourly import Note
    lines = system_lines(sources)
    fixable = any(source.outdated and source.step for source in sources)
    if result is not None:
        lines.extend(problems(result))
        fixable = fixable or bool(plan(result).steps)
    if not lines:
        return Note()
    return Note(" ".join(lines) + (" Click to fix it." if fixable else " Click to open Nexus Dependencies."), fixable)
