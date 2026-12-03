"""Iteration 448 behaviors: every published ``tools/`` command runs as typed under uv.

Radar's docs and tool docstrings publish their ``tools/`` commands as
``uv run python tools/<name>.py ...``. A bare-interpreter spelling (``python3 tools/...`` or
``python tools/...``) crashes outside the venv because pydantic is missing, so a grep brake
over every git-tracked file (minus the generated ``DIRECTIONS.md`` and ``tests/``) keeps the
count at zero. The brake's matcher is pinned two-sided, and each documented tool's ``--help``
runs green under the suite's own (uv-managed) interpreter.

Black-box: reads tracked prose, the tools' published module docstrings via ``ast``, and spawns
the tools with ``--help``. Nothing here reads the roadmap, pins a sha or a line number, or
times anything. Offline: ``git ls-files`` and argparse ``--help`` touch no network.
"""

from __future__ import annotations

import ast
import pathlib
import re
import subprocess
import sys

import pytest

REPO = pathlib.Path(__file__).resolve().parent.parent

BARE = re.compile(r"(?<!uv run )\bpython3? tools/")

DOCUMENTED_TOOLS = ("check_locators", "verify_quotes", "scan_cost", "promote", "check_offline")
DOCSTRING_TOOLS = (
    "check_locators",
    "check_offline",
    "check_public_safety",
    "roadmap_integrity",
    "scan_cost",
    "verify_quotes",
)


def _violations(text: str, path: str) -> list[str]:
    return [f"{path}:{n}" for n, line in enumerate(text.splitlines(), 1) if BARE.search(line)]


def _tracked() -> list[str]:
    out = subprocess.run(
        ["git", "ls-files", "-z"], cwd=REPO, capture_output=True, check=True
    ).stdout.decode("utf-8")
    files = [p for p in out.split("\0") if p]
    return [p for p in files if p != "DIRECTIONS.md" and not p.startswith("tests/")]


def _git_available() -> bool:
    try:
        return (
            subprocess.run(
                ["git", "rev-parse", "--is-inside-work-tree"],
                cwd=REPO,
                capture_output=True,
            ).returncode
            == 0
        )
    except FileNotFoundError:
        return False


# -- behavior 7: the matcher is two-sided --------------------------------------------------


@pytest.mark.parametrize(
    "line",
    [
        "python3 tools/x.py",
        "python tools/x.py",
        "run `python3 tools/x.py --gaps gaps` now",
        "    python tools/x.py --json",
    ],
)
def test_matcher_flags_bare_invocations(line: str) -> None:
    assert BARE.search(line), line
    assert _violations(f"ok\n{line}\n", "doc.md") == ["doc.md:2"]


@pytest.mark.parametrize(
    "line",
    [
        "uv run python tools/x.py",
        "uv run python3 tools/x.py",
        "mytools/x.py",
        "see tools/x.py",
        "cpython3 tools/x.py",
    ],
)
def test_matcher_spares_uv_and_lookalikes(line: str) -> None:
    assert BARE.search(line) is None, line
    assert _violations(line, "doc.md") == []


def test_violation_message_names_each_path_line() -> None:
    text = "a\npython3 tools/a.py\nuv run python tools/b.py\npython tools/c.py\n"
    assert _violations(text, "README.md") == ["README.md:2", "README.md:4"]


# -- behavior 1: zero bare invocations in tracked prose --------------------------------------


@pytest.mark.skipif(not _git_available(), reason="needs a git checkout to enumerate tracked files")
def test_no_bare_tool_invocation_in_tracked_files() -> None:
    files = _tracked()
    assert "README.md" in files and "research/CANDIDATE_CONTRACT.md" in files
    hits: list[str] = []
    for rel in files:
        path = REPO / rel
        if not path.is_file():
            continue
        text = path.read_bytes().decode("utf-8", errors="replace")
        hits.extend(_violations(text, rel))
    assert hits == [], "bare-interpreter tools/ invocation(s): " + ", ".join(hits)


def test_excluded_paths_are_really_excluded() -> None:
    if not _git_available():
        pytest.skip("needs a git checkout")
    files = _tracked()
    assert "DIRECTIONS.md" not in files
    assert not any(p.startswith("tests/") for p in files)
    assert any(p.startswith("tools/") for p in files)


# -- behaviors 2-4: the respelled README and contract lines ---------------------------------


def _readme_paragraph(anchor: str) -> str:
    text = (REPO / "README.md").read_text(encoding="utf-8")
    paras = [p for p in text.split("\n\n") if anchor in p]
    assert paras, f"no README paragraph mentions {anchor}"
    return "\n\n".join(paras)


def test_readme_locator_paragraph_spells_uv_run() -> None:
    para = _readme_paragraph("check_locators.py")
    assert "uv run python tools/check_locators.py gaps" in para
    assert "uv run python tools/verify_quotes.py --gaps gaps" in para
    assert "verify_quotes.py" in para


def test_readme_cost_paragraph_spells_uv_run() -> None:
    para = _readme_paragraph("scan_cost.py")
    assert "uv run python tools/scan_cost.py --json" in para


def test_contract_self_verify_fence_is_uv_run() -> None:
    text = (REPO / "research" / "CANDIDATE_CONTRACT.md").read_text(encoding="utf-8")
    head = "## Self-verify before you finish"
    assert head in text
    section = text.split(head, 1)[1]
    nxt = re.search(r"^## ", section, flags=re.M)
    if nxt:
        section = section[: nxt.start()]
    fences = re.findall(r"^```[^\n]*\n(.*?)^```", section, flags=re.M | re.S)
    assert fences, "self-verify section has no fenced block"
    want = "cd <repo> && uv run python tools/promote.py --inbox <inbox> --gaps gaps"
    assert any(want in block.splitlines() for block in fences), fences


# -- behavior 5: tool docstrings publish uv-run usage lines ---------------------------------


def _docstrings(name: str) -> list[str]:
    tree = ast.parse((REPO / "tools" / f"{name}.py").read_text(encoding="utf-8"))
    docs = [ast.get_docstring(tree) or ""]
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            docs.append(ast.get_docstring(node) or "")
    return docs


@pytest.mark.parametrize("name", DOCSTRING_TOOLS)
def test_tool_docstring_usage_lines_are_uv_run(name: str) -> None:
    module_doc = _docstrings(name)[0]
    own = f"tools/{name}.py"
    usage = [ln for ln in module_doc.splitlines() if own in ln and "python" in ln]
    assert usage, f"{name}: module docstring publishes no usage line naming {own}"
    for ln in usage:
        assert f"uv run python {own}" in ln, ln
    bad = [ln for doc in _docstrings(name) for ln in doc.splitlines() if BARE.search(ln)]
    assert bad == [], bad


# -- behavior 6: every documented tool runs as typed -----------------------------------------


@pytest.mark.parametrize("name", DOCUMENTED_TOOLS)
def test_documented_tool_help_runs(name: str) -> None:
    proc = subprocess.run(
        [sys.executable, f"tools/{name}.py", "--help"],
        cwd=REPO,
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip(), f"{name} --help printed nothing"
