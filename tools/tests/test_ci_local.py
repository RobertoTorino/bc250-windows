# SPDX-License-Identifier: GPL-3.0-or-later
"""tools/ci_local.py: the jobs it reads from the CI workflow (a matrix job once per entry), the ${{ }} expressions it
fills in, which jobs a name selects, the shells its steps run in, the Python and requirement files that key a job's
venv, the caches it keeps between runs, a job that compiles running alone, and one run at a time."""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

import pytest
import yaml

pytest.importorskip("yaml")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import ci_local  # noqa: E402

SUITE = Path(__file__).resolve().parents[2]
CI = SUITE / ".github" / "workflows" / "ci.yml"


def test_every_job_of_ci_yml_and_every_matrix_entry():
    jobs = {j.name: j for j in ci_local.load_jobs(CI)}
    assert {"versions", "rules", "installers", "portal-zip", "docs"} <= set(jobs)
    assert "pytest/dev/nrt" in jobs and "pytest" not in jobs
    assert jobs["pytest/dev/nrt"].matrix == {"dir": "dev/nrt"} and jobs["pytest/dev/nrt"].python == "3.12"
    assert all(job.runs_here for name, job in jobs.items() if name != "docs")
    assert not jobs["docs"].runs_here                                     # the wiki is built on Ubuntu, not here


def test_the_free_memory_limits_the_jobs_at_a_time():
    """Half the cores, fewer when the memory is short, never under two; a system that names no memory gets half."""
    assert ci_local.default_workers(12, 32000) == 6
    assert ci_local.default_workers(12, 5000) == 3
    assert ci_local.default_workers(12, 900) == 2
    assert ci_local.default_workers(2, 32000) == 2
    assert ci_local.default_workers(12, 0) == 6
    assert ci_local.free_memory() > 0


def test_a_job_that_compiles_runs_alone():
    """The native job starts a compiler per core; beside five other jobs one of them crashed for lack of memory."""
    jobs = {j.name: j for j in ci_local.load_jobs(CI)}
    assert [name for name, job in jobs.items() if job.compiles] == ["native"]
    assert ci_local.Job("wheel", {"steps": [{"run": "pip install maturin\nmaturin build --release"}]}).compiles
    assert not ci_local.Job("docs", {"steps": [{"uses": "actions/checkout@v7"}, {"run": "mkdocs build"}]}).compiles


def test_the_installer_tests_run_in_a_copy_of_their_own(tmp_path, monkeypatch):
    """The installers copy an app's folder, which went wrong when the app's tests wrote in it beside them
    (28-11-2026). The jobs that run installer tests (installers, and portal-zip on the built zip) run in a copy no
    other job writes in, as on GitHub."""
    jobs = {j.name: j for j in ci_local.load_jobs(CI)}
    assert [name for name, job in jobs.items() if job.own_copy] == ["installers", "portal-zip"]
    work = tmp_path / "ci-local-work" / "suite"
    (work / "apps" / "xenia").mkdir(parents=True)
    monkeypatch.setattr(ci_local, "WORK", work)
    monkeypatch.setattr(ci_local, "CACHE", tmp_path / "cache")
    copy = ci_local.own_copy(jobs["installers"])
    assert copy == tmp_path / "ci-local-work" / "suite-own" / "installers" / "suite"
    assert (copy / "apps" / "xenia").is_dir()
    monkeypatch.setattr(ci_local, "venv_for", lambda job, steps, base: tmp_path / "venv")
    spec = {"runs-on": "windows-latest", "defaults": {"run": {"shell": "bash"}},
            "steps": [{"run": "pwd -W > where && touch apps/xenia/.pytest_cache"}]}
    assert ci_local.run_job(ci_local.Job("pytest/apps/xenia", spec), "").ok             # another job, in WORK
    assert ci_local.run_job(ci_local.Job("installers", spec), "", copy).ok
    assert Path((work / "where").read_text(encoding="utf-8").strip()) == work
    assert Path((copy / "where").read_text(encoding="utf-8").strip()) == copy
    assert (work / "apps" / "xenia" / ".pytest_cache").exists()
    assert not (copy / "where").samefile(work / "where")


def test_a_matrix_from_a_plan_job_is_read_by_running_it(tmp_path):
    """ci.yml's pytest matrix is the plan job's output (tools/ci_matrix.py, fromJSON): the plan job's steps run
    here and their $GITHUB_OUTPUT lines give the entries; the plan job itself is a job too."""
    workflows = tmp_path / ".github" / "workflows"
    workflows.mkdir(parents=True)
    (workflows / "ci.yml").write_text('''jobs:
  plan:
    runs-on: windows-latest
    defaults:
      run:
        shell: bash
    outputs:
      dirs: ${{ steps.plan.outputs.dirs }}
    steps:
      - uses: actions/checkout@v7
      - id: plan
        run: echo 'dirs=["a/one", "a/two"]' | tee -a "$GITHUB_OUTPUT"
      - run: echo 'word=plain' >> "$GITHUB_OUTPUT"
  pytest:
    needs: plan
    runs-on: windows-latest
    defaults:
      run:
        shell: bash
    strategy:
      matrix:
        dir: ${{ fromJSON(needs.plan.outputs.dirs) }}
    steps:
      - run: echo ${{ matrix.dir }}
''', encoding="utf-8")
    jobs = {j.name: j for j in ci_local.load_jobs(workflows / "ci.yml")}
    assert set(jobs) == {"plan", "pytest/a/one", "pytest/a/two"}
    assert jobs["pytest/a/two"].matrix == {"dir": "a/two"}
    assert ci_local.job_outputs(yaml.safe_load((workflows / "ci.yml").read_text())["jobs"], "plan", tmp_path) == {
        "dirs": ["a/one", "a/two"], "word": "plain"}
    assert not list(tmp_path.glob(".ci-local*"))                   # nothing written into the checkout


def test_a_job_the_plan_leaves_out_is_not_run_and_its_outputs_reach_the_steps(tmp_path):
    """ci.yml's plan job names what a push runs (tools/ci_matrix.py plan): a job whose if compares one of its
    outputs is skipped when it is false, as on GitHub, and a step reads an output as its text."""
    workflows = tmp_path / ".github" / "workflows"
    workflows.mkdir(parents=True)
    (workflows / "ci.yml").write_text('''jobs:
  plan:
    runs-on: windows-latest
    defaults:
      run:
        shell: bash
    steps:
      - env:
          BASE: ${{ github.event.pull_request.base.sha || github.event.before }}
        run: |
          echo "docs=false" >> "$GITHUB_OUTPUT"
          echo "native=true" >> "$GITHUB_OUTPUT"
          echo "installers=$BASE.sh fan.sh" >> "$GITHUB_OUTPUT"
  docs:
    needs: plan
    if: needs.plan.outputs.docs == 'true'
    runs-on: windows-latest
    defaults:
      run:
        shell: bash
  native:
    needs: plan
    if: needs.plan.outputs.native == 'true'
    runs-on: windows-latest
    defaults:
      run:
        shell: bash
  installers:
    needs: plan
    if: needs.plan.outputs.installers != ''
    runs-on: windows-latest
    defaults:
      run:
        shell: bash
    steps:
      - env:
          TESTS: ${{ needs.plan.outputs.installers }}
        run: echo $TESTS
''', encoding="utf-8")
    jobs = {j.name: j for j in ci_local.load_jobs(workflows / "ci.yml", base="abc")}
    assert set(jobs) == {"plan", "native", "installers"}
    step = jobs["installers"].spec["steps"][0]
    assert ci_local.expand(step["env"]["TESTS"], jobs["installers"], "abc") == "abc.sh fan.sh"


def test_expressions_and_selection():
    jobs = ci_local.all_jobs(SUITE)
    nrt = next(j for j in jobs if j.name == "pytest/dev/nrt")
    assert ci_local.expand("cd ${{ matrix.dir }}", nrt, "abc") == "cd dev/nrt"
    assert ci_local.expand("${{ github.event.pull_request.base.sha || github.event.before }}", nrt, "abc") == "abc"
    assert [j.name for j in ci_local.selected(jobs, ["pytest/tools"])] == ["pytest/tools"]
    assert [j.name for j in ci_local.selected(jobs, ["rules"])] == ["rules"]
    assert all(j.name.startswith("pytest/") for j in ci_local.selected(jobs, ["pytest"]))
    assert {"pytest/core", "pytest/tools", "pytest/dev/nrt", "pytest/portal"} <= {
        j.name for j in ci_local.selected(jobs, ["pytest"])}
    assert ci_local.selected(jobs, []) == jobs


def test_requirement_files_follow_includes(tmp_path):
    (tmp_path / "app").mkdir()
    (tmp_path / "requirements.txt").write_text("PyQt6\n")
    (tmp_path / "app" / "requirements-dev.txt").write_text("-r ../requirements.txt\npytest\n")
    found = ci_local.requirement_files("python -m pip install -q -r requirements-dev.txt", tmp_path / "app")
    assert [p.resolve() for p in found] == [(tmp_path / "app" / "requirements-dev.txt").resolve(),
                                            (tmp_path / "requirements.txt").resolve()]


def test_ci_runs_for_every_branch_push_and_no_tag():
    """A push to a branch runs CI, a tag does not (tag-release.sh tags only a commit CI passed). GitHub reads a push
    filter with only tags or tags-ignore as "no branch at all", which ran CI for no push."""
    import yaml
    for workflow in (CI,):
        spec = yaml.safe_load(workflow.read_text(encoding="utf-8"))
        push = spec.get("on", spec.get(True))["push"]                     # PyYAML reads the key on as True
        assert push.get("branches") == ["**"] and not {"branches-ignore", "tags", "tags-ignore"} & set(push)
        assert all("timeout-minutes" in job for job in spec["jobs"].values()), workflow.name


def test_only_the_workflows_a_push_starts():
    """Without job names, the workflows GitHub starts for the push: ci.yml has no paths filter, so every push."""
    names = lambda changed: [name for name, _ in ci_local.workflows(SUITE, changed)]   # noqa: E731
    assert names(None) == [name for name, _ in ci_local.WORKFLOWS] == ["ci.yml"]
    assert names(["portal/apps.toml"]) == names(["core/bc250_core/app.py"]) == names([]) == ["ci.yml"]
    assert ci_local.glob_match("apps/**", "apps/a/b.py")
    assert not ci_local.glob_match("apps/**", "apps-x/a.py")
    assert ci_local.glob_match("test.sh", "test.sh") and not ci_local.glob_match("test.sh", "tools/test.sh")


def test_each_step_runs_in_the_shell_it_names(tmp_path, monkeypatch):
    """As on GitHub's Windows runner: bash is Git's bash (not WSL's bash.exe on PATH), powershell is Windows
    PowerShell with errors that stop the step, and a step without a shell gets the job's default."""
    monkeypatch.setattr(ci_local, "WORK", tmp_path)
    monkeypatch.setattr(ci_local, "CACHE", tmp_path / "cache")
    monkeypatch.setattr(ci_local, "venv_for", lambda job, steps, base: tmp_path / "venv")
    bash = ci_local.command("bash", "true")
    assert Path(bash[0]).name == "bash.exe" and "WindowsApps" not in bash[0] and bash[-2:] == ["-c", "true"]
    assert ci_local.command("powershell", "exit 3")[0] == "powershell"
    spec = {"runs-on": "windows-latest", "defaults": {"run": {"shell": "bash"}}, "steps": [
        {"run": "echo $BASH_VERSION > shells"},
        {"shell": "powershell", "run": "Add-Content -Path shells -Value $PSVersionTable.PSVersion.Major"}]}
    assert ci_local.run_job(ci_local.Job("both", spec), "").ok
    bash_version, ps_version = (tmp_path / "shells").read_text(encoding="utf-8").split()
    assert bash_version[0].isdigit() and ps_version == "5"
    failing = {"runs-on": "windows-latest", "steps": [{"shell": "powershell", "run": "cmd /c exit 4"},
                                                      {"shell": "powershell", "run": "New-Item ran"}]}
    result = ci_local.run_job(ci_local.Job("failing", failing), "")
    assert not result.ok and result.failed_step == "cmd /c exit 4" and not (tmp_path / "ran").exists()


@pytest.mark.skipif(sys.platform != "win32", reason="Windows PowerShell and the registry")
def test_a_job_gets_the_module_path_of_a_new_session(tmp_path, monkeypatch):
    """Started from the Microsoft Store's pwsh, ci_local.py had that pwsh's modules in PSModulePath, and Windows
    PowerShell loaded PowerShell 7's Utility: Get-FileHash was missing. A job gets the path Windows gives."""
    monkeypatch.setattr(ci_local, "WORK", tmp_path)
    monkeypatch.setattr(ci_local, "CACHE", tmp_path / "cache")
    monkeypatch.setattr(ci_local, "venv_for", lambda job, steps, base: tmp_path / "venv")
    store = r"C:\Program Files\WindowsApps\Microsoft.PowerShell_7.7.1.0_x64__8wekyb3d8bbwe\Modules"
    monkeypatch.setenv("PSModulePath", store)
    assert store not in ci_local.machine_env().get("PSModulePath", "")
    spec = {"runs-on": "windows-latest", "steps": [{"shell": "powershell", "run": (
        "Set-Content -Path paths -Value $env:PSModulePath\n"
        "Add-Content -Path paths -Value (Get-FileHash -LiteralPath paths -Algorithm SHA256).Hash")}]}
    assert ci_local.run_job(ci_local.Job("modules", spec), "").ok
    paths, digest = (tmp_path / "paths").read_text(encoding="utf-8").splitlines()
    assert "WindowsApps" not in paths and len(digest) == 64


def test_jobs_that_share_a_venv_run_pip_in_it_one_at_a_time(tmp_path, monkeypatch):
    """Two jobs with the same requirements share a venv. Their pip steps ran at once and broke on each other's
    files (WinError 32): pip runs in it one job at a time, the other steps side by side."""
    import threading
    import time
    monkeypatch.setattr(ci_local, "WORK", tmp_path)
    monkeypatch.setattr(ci_local, "CACHE", tmp_path / "cache")
    monkeypatch.setattr(ci_local, "venv_for", lambda job, steps, base: tmp_path / "venv")
    busy, most = {"pip": 0, "test": 0}, {"pip": 0, "test": 0}
    both = threading.Barrier(2)

    class Done:
        returncode, stdout = 0, ""

    def run(argv, **kwargs):
        kind = "pip" if "pip install" in argv[-1] else "test"
        if kind == "test":
            both.wait(timeout=10)                       # the test steps meet: they run side by side
        busy[kind] += 1
        most[kind] = max(most[kind], busy[kind])
        time.sleep(0.2)
        busy[kind] -= 1
        return Done()

    monkeypatch.setattr(ci_local.subprocess, "run", run)
    spec = {"runs-on": "windows-latest", "defaults": {"run": {"shell": "bash"}},
            "steps": [{"run": "python -m pip install -q -r requirements-dev.txt"}, {"run": "python -m pytest"}]}
    threads = [threading.Thread(target=ci_local.run_job, args=(ci_local.Job(name, spec), ""))
               for name in ("pytest/apps/one", "pytest/apps/two")]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert most == {"pip": 1, "test": 2}


def test_a_jobs_venv_is_made_from_the_python_its_setup_names():
    """CI's jobs run on Python 3.12: the job's venv is made from that version, found by the py launcher, and a
    missing one says how to install it."""
    class Done:
        def __init__(self, code, out):
            self.returncode, self.stdout = code, out

    found = ci_local.base_python("3.12", run=lambda argv, **kw: Done(0, "C:\\Python312\\python.exe\n"))
    assert found == "C:\\Python312\\python.exe"
    try:
        ci_local.base_python("3.99", run=lambda argv, **kw: Done(103, ""))
    except SystemExit as stop:
        assert "winget install --id Python.Python.3.99" in str(stop)
    else:
        raise AssertionError("a missing Python was not refused")
    assert ci_local.base_python("") == sys.executable


def test_one_run_at_a_time(tmp_path, monkeypatch):
    """A second run waits while the first holds the lock (owner, 15-11-2026: two runs broke each other)."""
    import subprocess
    import threading
    monkeypatch.setattr(ci_local, "CACHE", tmp_path)
    code = ("import sys, time; sys.path.insert(0, sys.argv[1]); import ci_local; from pathlib import Path; "
            "ci_local.CACHE = Path(sys.argv[2]); t = time.monotonic()\n"
            "with ci_local.one_run_at_a_time(): print(round(time.monotonic() - t))")
    with ci_local.one_run_at_a_time():
        second = subprocess.Popen([sys.executable, "-c", code, str(Path(ci_local.__file__).parent), str(tmp_path)],
                                  stdout=subprocess.PIPE, text=True)
        threading.Event().wait(3)
    out, _ = second.communicate(timeout=30)
    assert "waiting until it ends" in out and int(out.split()[-1]) >= 2


def test_a_cache_is_a_hit_only_under_its_key(tmp_path, monkeypatch):
    """A step that fills a cache (if: cache-hit != 'true') is skipped only when the folder was filled under the
    same key: when a file its hashFiles names changes, the step runs again, as on GitHub (owner, 20-11-2026: the
    native job found the FFmpeg of the build.sh before its version changed, and failed)."""
    work, cache, folder = tmp_path / "work", tmp_path / "cache", tmp_path / "kept"
    work.mkdir()
    (work / "build.sh").write_text("one", encoding="utf-8")
    monkeypatch.setattr(ci_local, "WORK", work)
    monkeypatch.setattr(ci_local, "CACHE", cache)
    monkeypatch.setattr(ci_local, "venv_for", lambda job, steps, base: tmp_path / "venv")
    spec = {"runs-on": "windows-latest", "defaults": {"run": {"shell": "bash"}}, "steps": [
        {"id": "kept", "uses": "actions/cache@v6",
         "with": {"path": folder.as_posix(), "key": "kept-${{ runner.os }}-${{ hashFiles('build.sh') }}"}},
        {"if": "steps.kept.outputs.cache-hit != 'true'",
         "run": f"mkdir -p '{folder.as_posix()}' && echo run >> '{folder.as_posix()}/runs'"}]}

    def runs() -> int:
        assert ci_local.run_job(ci_local.Job("native", spec), "").ok
        return len((folder / "runs").read_text(encoding="utf-8").split())

    assert runs() == 1
    assert runs() == 1                                             # the same key: a hit
    (work / "build.sh").write_text("two", encoding="utf-8")
    assert runs() == 2                                             # another key: a miss
    assert runs() == 2
    (folder / ci_local.CACHE_KEY).unlink()
    assert runs() == 3                                             # a folder without a key: a miss

    spec["steps"][1]["run"] = "false"
    (work / "build.sh").write_text("three", encoding="utf-8")
    assert not ci_local.run_job(ci_local.Job("native", spec), "").ok
    assert not ci_local.cache_hit(*ci_local.cache_of("kept", spec["steps"], ci_local.Job("native", spec), ""))


def test_a_cached_folder_in_the_checkout_is_kept_between_runs(tmp_path, monkeypatch):
    """A folder in the checkout that an actions/cache step names (native/target) outlives the copy, which every run
    makes new, while the key stays the same; another key starts it empty, as on GitHub (owner, 28-11-2026: cargo
    built every crate again in every run). Removing the copy takes the junction, not what it holds."""
    work, cache = tmp_path / "work", tmp_path / "cache"
    work.mkdir()
    (work / "Cargo.lock").write_text("one", encoding="utf-8")
    monkeypatch.setattr(ci_local, "WORK", work)
    monkeypatch.setattr(ci_local, "CACHE", cache)
    monkeypatch.setattr(ci_local, "venv_for", lambda job, steps, base: tmp_path / "venv")
    spec = {"runs-on": "windows-latest", "defaults": {"run": {"shell": "bash"}}, "steps": [
        {"uses": "actions/cache@v6",
         "with": {"path": "~\\.cargo\\registry\nnative/target\n", "key": "cargo-${{ hashFiles('Cargo.lock') }}"}},
        {"run": "mkdir -p native/target && echo built >> native/target/builds"}]}

    def builds() -> int:
        ci_local.remove_tree(work / "native")                     # a new copy, as prepare_copy makes it
        assert ci_local.run_job(ci_local.Job("native", spec), "").ok
        return len((work / "native" / "target" / "builds").read_text(encoding="utf-8").split())

    assert builds() == 1
    assert builds() == 2                                           # the same key: what was built is there
    (tmp_path / "checkout").mkdir()
    ci_local.copy_tree(tmp_path / "checkout", work)                # the copy made new: what it linked stays
    assert (cache / "kept" / "native" / "native" / "target" / "builds").is_file()
    (work / "Cargo.lock").write_text("two", encoding="utf-8")
    assert builds() == 1                                           # another key: an empty folder
    assert not (cache / "kept" / "native" / "~").exists()          # the home folder's paths stay where they are


def test_each_job_is_named_as_it_ends(tmp_path, monkeypatch, capsys):
    """A job's line comes when the job ends, not after the jobs before it in the list (owner, 28-11-2026: a long
    job held back the lines of the jobs after it, and they came at once)."""
    import time

    lasts = {"slow": 0.6, "quick": 0.0, "middle": 0.3}
    jobs = [ci_local.Job(name, {"runs-on": "windows-latest", "steps": []}) for name in lasts]
    monkeypatch.setattr(ci_local, "CACHE", tmp_path)                    # its run.lock
    monkeypatch.setattr(ci_local, "prepare_copy", lambda: "")
    monkeypatch.setattr(ci_local, "all_jobs", lambda *args, **kwargs: jobs)

    def run_job(job, base, root=None):
        time.sleep(lasts[job.name])
        return ci_local.Result(job.name, True, lasts[job.name])

    monkeypatch.setattr(ci_local, "run_job", run_job)
    assert ci_local.main(["--workers", "3", *lasts]) == 0
    named = [line.split()[1] for line in capsys.readouterr().out.splitlines() if line.startswith("  ok")]
    assert named == ["quick", "middle", "slow"]
