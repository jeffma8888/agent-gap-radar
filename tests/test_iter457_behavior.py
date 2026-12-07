"""Iteration 457 behaviors: a scan ignores the CALLER's repo-local git environment.

`pm.md` (row 178): `radar scan` lists a git target's files with `git ls-files`, and git
honours repo-local environment variables (`GIT_DIR`, `GIT_INDEX_FILE`, ...) over
`git -C <target>`. A pre-commit hook run by `git commit -a`, or a CI step that exports
`GIT_DIR`, therefore made the listing answer with the CALLER's repository: none of its
files exist in the target, every check read NOT_APPLICABLE and `--exit-code` passed.
The fix strips exactly the names `git rev-parse --local-env-vars` prints, published as
`checks.GIT_LOCAL_ENV_VARS`, before the one listing subprocess.

BLACK-BOX, AND THE ISOLATION CONTRACT IS HONORED. Every expectation comes from `pm.md`
and is measured by RUNNING the product across a real process boundary (an explicit
`env=`, never `uv run`, so uv never sees the exported git variables), by calling the
public helper `checks.tracked_files()` under a `subprocess.run` spy (the convention of
`tests/test_iter205_behavior.py`), or by reading published prose. Nothing was read
from `src/`, from the engineer's or reviewer's notes, or from any diff.

STRUCTURAL CHOICES:

* **Every fixture is armed and the arming is proven.** A test that asserts "the
  exported variable changed nothing" passes vacuously over a variable git ignores, so
  the redirecting cases run a raw `git -C T ls-files` under the same environment and
  require it to answer with X's file (the fail-open the fix removes).
* **The plain environment is the caller's environment minus the names git prints**, so
  a suite that itself runs inside a hook or CI step still has a true control.
* Every repo lives under `tmp_path`; identity is passed per command with `-c`; no
  global git configuration is read or written; no wall-clock bound is asserted.
"""

from __future__ import annotations

import io
import json
import os
import pathlib
import re
import shlex
import shutil
import subprocess
import sys
import tarfile

import pytest

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
SRC = REPO_ROOT / "src"
REGISTER = REPO_ROOT / "gaps"
CONTRACT = REPO_ROOT / "docs" / "CONSUMER_CONTRACT.md"
README = REPO_ROOT / "README.md"

#: The product's own entry point, with a guard that the copy under PYTHONPATH loaded.
BOOT = (
    "import os, sys; from agent_gap_radar import cli; "
    "src = os.environ['RADAR_EXPECT_SRC']; "
    "assert os.path.realpath(cli.__file__).startswith(os.path.realpath(src)), cli.__file__; "
    "sys.exit(cli.main())"
)

IDENTITY = (
    "-c", "user.name=t",
    "-c", "user.email=t@example.invalid",
    "-c", "commit.gpgsign=false",
)

GAP = "GAP-009"
TARGET_FILE = "t_loop.py"
CALLER_FILE = "caller_only.txt"

ERROR_PREFIX = "Error: cannot list the tracked files of git target ("

pytestmark = pytest.mark.skipif(shutil.which("git") is None, reason="git not available")


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------

def _git_local_env_vars() -> list[str]:
    out = subprocess.run(["git", "rev-parse", "--local-env-vars"], capture_output=True,
                         text=True, timeout=60, cwd=str(REPO_ROOT.anchor))
    assert out.returncode == 0, out.stderr
    return [line for line in out.stdout.splitlines() if line]


LOCAL_VARS = _git_local_env_vars() if shutil.which("git") else []


def _plain_env(**extra: str) -> dict[str, str]:
    """The caller's environment minus git's repo-local names, plus `extra`."""
    env = {k: v for k, v in os.environ.items()
           if k not in LOCAL_VARS and not k.startswith("GIT_CONFIG_")}
    env.update(extra)
    return env


def _git(root: pathlib.Path, *args: str, env: dict[str, str] | None = None
         ) -> subprocess.CompletedProcess[str]:
    return subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True,
                          timeout=120, env=env if env is not None else _plain_env())


def _bad_fixture() -> str:
    """GAP-009's committed `bad` fixture content, read from the record itself."""
    path = next(REGISTER.glob(f"{GAP}-*.json"))
    record = json.loads(path.read_text(encoding="utf-8"))
    files = record["check"]["fixtures"]["bad"]
    assert len(files) == 1, files
    return next(iter(files.values()))


def _repo(root: pathlib.Path, files: dict[str, str]) -> pathlib.Path:
    root.mkdir(parents=True)
    for name, text in files.items():
        (root / name).write_text(text, encoding="utf-8")
    subprocess.run(["git", "init", "-q", str(root)], check=True, capture_output=True,
                   env=_plain_env())
    _git(root, "add", "-A")
    done = _git(root, *IDENTITY, "commit", "-q", "-m", "fixture")
    assert done.returncode == 0, done.stderr
    return root


@pytest.fixture
def world(tmp_path: pathlib.Path) -> tuple[pathlib.Path, pathlib.Path]:
    """T: a git target tracking only GAP-009's bad fixture. X: an unrelated repo."""
    target = _repo(tmp_path / "T", {TARGET_FILE: _bad_fixture()})
    caller = _repo(tmp_path / "X", {CALLER_FILE: "caller\n"})
    assert not (target / CALLER_FILE).exists()
    return target, caller


def _scan(target: pathlib.Path, *flags: str, env: dict[str, str] | None = None,
          src: pathlib.Path = SRC, all_gaps: bool = False
          ) -> subprocess.CompletedProcess[bytes]:
    env = dict(env if env is not None else _plain_env())
    env["PYTHONPATH"] = str(src)
    env["RADAR_EXPECT_SRC"] = str(src)
    argv = [sys.executable, "-c", BOOT, "scan", str(target), "--gaps", str(REGISTER)]
    if not all_gaps:
        argv += ["--gap", GAP]
    return subprocess.run(argv + list(flags), capture_output=True, timeout=300,
                          env=env, cwd=str(target.parent))


def _verdict(stdout: bytes) -> str:
    doc = json.loads(stdout.decode("utf-8"))
    found = [f for f in doc["findings"] if f["gap_id"] == GAP]
    assert len(found) == 1, doc["findings"]
    return found[0]["verdict"]


def _redirect_value(name: str, caller: pathlib.Path, tmp: pathlib.Path) -> dict[str, str]:
    """A value for `name` that would redirect or break the listing (behavior 5)."""
    gitdir = caller / ".git"
    bogus = str(tmp / "bogus-nonexistent")
    table = {
        "GIT_DIR": str(gitdir),
        "GIT_INDEX_FILE": str(gitdir / "index"),
        "GIT_WORK_TREE": str(caller),
        "GIT_COMMON_DIR": str(gitdir),
        "GIT_OBJECT_DIRECTORY": str(gitdir / "objects"),
    }
    if name == "GIT_CONFIG_COUNT":
        return {"GIT_CONFIG_COUNT": "1", "GIT_CONFIG_KEY_0": "core.worktree",
                "GIT_CONFIG_VALUE_0": str(caller)}
    if name == "GIT_CONFIG_PARAMETERS":
        return {"GIT_CONFIG_PARAMETERS": "'x.y'='z'"}
    return {name: table.get(name, bogus)}


# ---------------------------------------------------------------------------
# Behavior 1 -- control
# ---------------------------------------------------------------------------

def test_b1_control_plain_scan_reports_present_and_exits_1(world):
    target, _ = world
    plain = _scan(target, "--exit-code")
    assert plain.returncode == 1, plain.stderr
    as_json = _scan(target, "--exit-code", "--json")
    assert as_json.returncode == 1, as_json.stderr
    assert _verdict(as_json.stdout) == "PRESENT"


# ---------------------------------------------------------------------------
# Behaviors 2 and 3 -- exported GIT_DIR / GIT_INDEX_FILE no longer pick the repo
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("name,rel", [("GIT_DIR", ".git"), ("GIT_INDEX_FILE", ".git/index")])
@pytest.mark.parametrize("fmt", [(), ("--json",)], ids=["md", "json"])
def test_b2_b3_exported_caller_variable_leaves_the_verdict_and_bytes_alone(world, name, rel, fmt):
    target, caller = world
    value = str(caller / rel)
    redirected = _plain_env(**{name: value})
    # ARMED: raw git under the same environment answers with the CALLER's file.
    raw = _git(target, "ls-files", env=redirected)
    assert CALLER_FILE in raw.stdout and TARGET_FILE not in raw.stdout, raw

    plain = _scan(target, "--exit-code", *fmt)
    got = _scan(target, "--exit-code", *fmt, env=redirected)
    assert plain.returncode == 1, plain.stderr
    assert got.returncode == 1, (name, got.stdout[-400:], got.stderr)
    assert got.stdout == plain.stdout
    assert got.stderr == plain.stderr
    if fmt:
        assert _verdict(got.stdout) == "PRESENT"


# ---------------------------------------------------------------------------
# Behavior 4 -- a real pre-commit hook under `git commit -a`
# ---------------------------------------------------------------------------

def test_b4_a_real_pre_commit_hook_under_commit_a_sees_the_gap(world, tmp_path):
    target, caller = world
    rc_file = tmp_path / "hook_rc.txt"
    out_file = tmp_path / "hook_out.json"
    env_file = tmp_path / "hook_env.txt"
    raw_file = tmp_path / "hook_raw_ls.txt"
    scan_argv = [sys.executable, "-c", BOOT, "scan", str(target), "--gaps", str(REGISTER),
                 "--gap", GAP, "--exit-code", "--json"]
    hook = caller / ".git" / "hooks" / "pre-commit"
    hook.parent.mkdir(parents=True, exist_ok=True)
    hook.write_text(
        "#!/bin/sh\n"
        f"env | grep '^GIT_' > {shlex.quote(str(env_file))}\n"
        f"git -C {shlex.quote(str(target))} ls-files > {shlex.quote(str(raw_file))} 2>&1\n"
        f"{shlex.join(scan_argv)} > {shlex.quote(str(out_file))}\n"
        f"echo $? > {shlex.quote(str(rc_file))}\n"
        "exit 0\n",
        encoding="utf-8",
    )
    hook.chmod(0o755)
    (caller / CALLER_FILE).write_text("caller changed\n", encoding="utf-8")
    env = _plain_env(PYTHONPATH=str(SRC), RADAR_EXPECT_SRC=str(SRC))
    done = subprocess.run(["git", "-C", str(caller), *IDENTITY, "commit", "-a", "-q", "-m", "m"],
                          capture_output=True, text=True, timeout=300, env=env)
    assert done.returncode == 0, done.stderr
    # ARMED: git exported an index into the hook, and raw git there lists X, not T.
    hook_env = env_file.read_text(encoding="utf-8")
    assert re.search(r"^GIT_INDEX_FILE=", hook_env, re.M), hook_env
    assert CALLER_FILE in raw_file.read_text(encoding="utf-8")

    assert rc_file.read_text(encoding="utf-8").strip() == "1", out_file.read_text()
    assert _verdict(out_file.read_bytes()) == "PRESENT"


# ---------------------------------------------------------------------------
# Behavior 5 -- every name git prints is stripped
# ---------------------------------------------------------------------------

def test_b5_host_git_prints_fifteen_names():
    assert len(LOCAL_VARS) == 15, LOCAL_VARS


@pytest.mark.parametrize("name", LOCAL_VARS)
def test_b5_each_local_variable_is_stripped(world, tmp_path, name):
    target, caller = world
    plain = _scan(target, "--json")
    got = _scan(target, "--json",
                env=_plain_env(**_redirect_value(name, caller, tmp_path)))
    assert plain.returncode == 0, plain.stderr
    assert (got.returncode, got.stdout, got.stderr) == (plain.returncode, plain.stdout,
                                                        plain.stderr), name
    assert json.loads(got.stdout)["findings"] == json.loads(plain.stdout)["findings"]
    assert _verdict(got.stdout) == "PRESENT"


def test_b5_all_fifteen_at_once_change_nothing(world, tmp_path):
    target, caller = world
    extra: dict[str, str] = {}
    for name in LOCAL_VARS:
        extra.update(_redirect_value(name, caller, tmp_path))
    plain = _scan(target, "--exit-code", "--json")
    got = _scan(target, "--exit-code", "--json", env=_plain_env(**extra))
    assert (got.returncode, got.stdout, got.stderr) == (plain.returncode, plain.stdout,
                                                        plain.stderr)
    assert got.returncode == 1


# ---------------------------------------------------------------------------
# Behavior 6 -- the published constant and the env handed to the one subprocess
# ---------------------------------------------------------------------------

def test_b6_constant_is_a_tuple_of_exactly_the_names_git_prints():
    from agent_gap_radar import checks

    got = checks.GIT_LOCAL_ENV_VARS
    assert isinstance(got, tuple), type(got)
    assert all(isinstance(n, str) and n for n in got), got
    assert len(set(got)) == len(got), got
    assert set(got) == set(LOCAL_VARS), (sorted(set(got) ^ set(LOCAL_VARS)))
    assert len(got) == 15


def test_b6_listing_env_drops_only_the_named_variables(world, monkeypatch):
    from agent_gap_radar import checks

    target, caller = world
    for name in LOCAL_VARS:
        monkeypatch.setenv(name, str(caller / ".git"))
    monkeypatch.setenv("GIT_INDEX_FILE", str(caller / ".git" / "index"))
    monkeypatch.setenv("GIT_CEILING_DIRECTORIES", str(target.parent.parent))
    monkeypatch.setenv("RADAR_ITER457_UNRELATED", "kept")
    monkeypatch.setenv("HOME", os.environ.get("HOME", str(target.parent)))

    seen: list[tuple[list[str], dict]] = []
    real = subprocess.run

    def spy(argv, *args, **kwargs):
        seen.append(([str(t) for t in argv], kwargs))
        return real(argv, *args, **kwargs)

    monkeypatch.setattr(checks.subprocess, "run", spy)
    checks._TRACKED_CACHE.clear()
    try:
        files = checks.tracked_files(target)
    finally:
        checks._TRACKED_CACHE.clear()

    assert files is not None
    assert sorted(pathlib.Path(p).name for p in files) == [TARGET_FILE], files
    assert len(seen) == 1, seen  # stripping by name costs no extra subprocess
    argv, kwargs = seen[0]
    assert "ls-files" in argv, argv
    env = kwargs.get("env")
    assert env is not None, "the listing inherited the caller's environment wholesale"
    expected = {k: v for k, v in os.environ.items() if k not in LOCAL_VARS}
    assert dict(env) == expected
    for kept in ("PATH", "HOME", "GIT_CEILING_DIRECTORIES", "RADAR_ITER457_UNRELATED"):
        assert env.get(kept) == os.environ[kept], kept
    assert not set(env) & set(LOCAL_VARS)


# ---------------------------------------------------------------------------
# Behavior 7 -- the published list in the consumer contract reads back the constant
# ---------------------------------------------------------------------------

SENTENCE = "The environment variables stripped are exactly these: "


def _untrusted_section() -> str:
    text = CONTRACT.read_text(encoding="utf-8")
    start = text.index("**The target's git configuration is not trusted.**")
    end = text.index("\n**", start + 1)
    return text[start:end]


def test_b7_contract_sentence_reads_back_the_constant_both_ways():
    from agent_gap_radar import checks

    lines = [ln for ln in _untrusted_section().splitlines() if ln.startswith(SENTENCE)]
    assert len(lines) == 1, lines
    named = re.findall(r"`([^`\n]+)`", lines[0][len(SENTENCE):])
    assert len(named) == len(set(named)), named
    assert set(named) == set(checks.GIT_LOCAL_ENV_VARS)
    assert set(checks.GIT_LOCAL_ENV_VARS) == set(named)
    body = lines[0][len(SENTENCE):].rstrip().rstrip(".")
    assert body == ", ".join(f"`{n}`" for n in named), body


def test_b7_contract_says_a_hook_or_ci_scan_lists_the_targets_own_files():
    flat = " ".join(_untrusted_section().split())
    assert "git hook" in flat and "CI step" in flat, flat
    assert "the target's own tracked files" in flat, flat
    assert "checks.GIT_LOCAL_ENV_VARS" in flat
    assert "git rev-parse --local-env-vars" in flat


def test_b7_readme_what_a_scan_reads_gains_the_hook_clause():
    para = next(p for p in README.read_text(encoding="utf-8").split("\n\n")
                if p.startswith("**What a scan reads.**"))
    assert "git hook or CI step" in para, para[-400:]
    assert "target's own tracked files" in para


# ---------------------------------------------------------------------------
# Behavior 8 -- no-change pins
# ---------------------------------------------------------------------------

@pytest.fixture(scope="module")
def head_src(tmp_path_factory) -> pathlib.Path:
    """A `git archive HEAD src` copy (the pre-change tree until the ship commits)."""
    if not (REPO_ROOT / ".git").exists():
        pytest.skip("not a git checkout, no HEAD to compare against")
    out = subprocess.run(["git", "-C", str(REPO_ROOT), "archive", "--format=tar", "HEAD", "src"],
                         capture_output=True, timeout=120, env=_plain_env())
    if out.returncode != 0:
        pytest.skip(f"git archive HEAD failed: {out.stderr!r}")
    dest = tmp_path_factory.mktemp("head")
    with tarfile.open(fileobj=io.BytesIO(out.stdout)) as tar:
        tar.extractall(dest, filter="data")
    return dest / "src"


@pytest.mark.parametrize("flags", [(), ("--json",), ("--exit-code",)],
                         ids=["md", "json", "exit-code"])
def test_b8_clean_caller_output_is_byte_identical_to_head(world, head_src, flags):
    target, _ = world
    now = _scan(target, *flags, all_gaps=True)
    before = _scan(target, *flags, all_gaps=True, src=head_src)
    assert before.returncode in (0, 1), before.stderr
    assert (now.returncode, now.stdout, now.stderr) == (before.returncode, before.stdout,
                                                        before.stderr)
    assert now.stdout.endswith(b"\n") and not now.stdout.endswith(b"\n\n")


def test_b8_a_plain_directory_is_still_walked(tmp_path):
    plain = tmp_path / "P"
    plain.mkdir()
    (plain / TARGET_FILE).write_text(_bad_fixture(), encoding="utf-8")
    got = _scan(plain, "--exit-code", "--json")
    assert got.returncode == 1, got.stderr
    assert _verdict(got.stdout) == "PRESENT"


@pytest.mark.parametrize("exported", [False, True], ids=["plain", "caller-GIT_DIR"])
def test_b8_a_broken_git_target_is_still_refused(world, tmp_path, exported):
    _, caller = world
    broken = tmp_path / "B"
    broken.mkdir()
    (broken / TARGET_FILE).write_text(_bad_fixture(), encoding="utf-8")
    (broken / ".git").write_text(f"gitdir: {tmp_path / 'nowhere'}\n", encoding="utf-8")
    env = _plain_env(GIT_DIR=str(caller / ".git")) if exported else _plain_env()
    got = _scan(broken, "--exit-code", env=env)
    assert got.returncode == 2, (got.stdout, got.stderr)
    assert got.stdout == b""
    err = got.stderr.decode("utf-8").splitlines()
    assert len(err) == 1 and err[0].startswith(ERROR_PREFIX), err


# ---------------------------------------------------------------------------
# Behavior 9 -- the UNTRUSTED_GIT_SETTINGS pins still ride the same call
# ---------------------------------------------------------------------------

def test_b9_untrusted_settings_overrides_are_still_passed(world, monkeypatch):
    from agent_gap_radar import checks

    target, caller = world
    monkeypatch.setenv("GIT_DIR", str(caller / ".git"))
    seen: list[list[str]] = []
    real = subprocess.run

    def spy(argv, *args, **kwargs):
        seen.append([str(t) for t in argv])
        return real(argv, *args, **kwargs)

    monkeypatch.setattr(checks.subprocess, "run", spy)
    checks._TRACKED_CACHE.clear()
    try:
        checks.tracked_files(target)
    finally:
        checks._TRACKED_CACHE.clear()
    assert len(seen) == 1, seen
    argv = seen[0]
    verb = argv.index("ls-files")
    settings = checks.UNTRUSTED_GIT_SETTINGS
    assert "core.fsmonitor" in settings
    for setting in settings:
        i = argv.index(f"{setting}=")
        assert argv[i - 1] == "-c" and i < verb, argv
