"""Iteration 463 behaviors: CHK-070 (GAP-071) credits generic tokens only beside tenant words.

`pm.md` (row 184): CHK-070's `present_when` `content_absent` rule and its `mitigated_when`
pattern carried bare generic alternatives (an assignment or a colon after the word for a
k8s-style scope, and the three-letter row-security acronym). Any unrelated second file that
spelled one of them (a CLI action signature, a deploy yaml, a logger bind, a
translation config, a TODO comment) made a repo whose only TEN handling is an optional keyword
read ABSENT -- the register's most confident verdict, and a fail-open. Iter 463 requires
TEN vocabulary on the same line as those generic tokens; every named guard is unchanged.

BLACK-BOX, AND THE ISOLATION CONTRACT IS HONORED. Every expectation comes from `pm.md` and
is measured by RUNNING the product (`radar scan --json`) or by reading published register
data. Nothing was read from `src/`, from the engineer's or reviewer's notes, or from a diff.

STRUCTURAL CHOICES:

* This module is itself scanned by radar's self-scan once tracked (register rules read test
  files), so every fixture line and the expected pattern are assembled at run time from
  split tokens; the module never spells a vector-store call, a TEN key, a scope keyword
  or a named TEN guard (TEN = the split tenant word).
* Two-sided rows: each decoy row also runs against a register whose GAP-071 record is the
  one at eb5dae0 (swapped into a copy of the live `gaps/`), so only that record varies.
  Those rows skip when git or the sha is unavailable (shallow clone).
* The whole-self-scan comparison against eb5dae0 is only true until a later iteration
  edits the register, so it skips once the roadmap ledger names an iteration after 463.
* No wall-clock assert (ship hazard H2).
"""

from __future__ import annotations

import contextlib
import io
import json
import pathlib
import re
import shutil
import subprocess
import tarfile

import pytest

from agent_gap_radar.cli import main

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
LIVE_GAPS = REPO_ROOT / "gaps"
GAP = "GAP-071"
ITER = 463
OLD_SHA = "eb5dae0"  # the register iter 463 narrows (immutable commit, not a ship-rewritten file)

pytestmark = pytest.mark.skipif(shutil.which("git") is None, reason="git not available")

# ---- split tokens: this module's own text must not trip any register rule ----------
T = {
    "NS": "name" + "space",
    "RLS": "r" + "ls",
    "TEN": "ten" + "ant",
    "TID": "ten" + "ant_id",
    "VS": "vector" + "store",
    "SIM": "similarity" + "_search",
    "LC": "lang" + "chain",
    "CHR": "Chr" + "oma",
    "IQ": "index" + ".que" + "ry(",
    "ARGP": "arg" + "parse",
    "SLOG": "struct" + "log",
    "K8S": "Kuber" + "netes",
    "RLSEC": "ROW LEVEL " + "SECURITY",
}


def _f(text: str) -> str:
    return text.format(**T)


BASE = {"retrieval.py": _f(
    "from {LC}.{VS}s import {CHR}\n"
    "def retrieve({VS}, query, {TID}=None): return {VS}.{SIM}(query)\n")}

EXTRA = {
    "a_cli": {"cli.py": _f(
        "import {ARGP}\n"
        "class A({ARGP}.Action):\n"
        "    def __call__(self, parser, {NS}: {ARGP}.Namespace, values, option_string=None):\n"
        "        pass\n")},
    "b_deploy": {"deploy.yaml": _f("metadata:\n  {NS}: prod\n")},
    "c_log": {"log.py": _f("import {SLOG}\nlog = {SLOG}.get_logger().bind({NS}='billing')\n")},
    "d_i18n": {"i18n.ts": _f("export const cfg = {{ {NS}: 'common', lng: 'en' }};\n")},
    "e_todo": {"todo.py": _f("# TODO add {RLS} later\n")},
    "f_readme": {"README.md": _f("- {NS}: the {K8S} {NS} to deploy into\n")},
    "pkg": {"package.json": _f('{{"name": "x", "{NS}": "acme"}}\n')},
    "ctl_store": {"store.py": _f(
        "def q(index, v, {TID}): return {IQ}vector=v, {NS}={TID})\n")},
    "ctl_k8s_scoped": {"deploy.yaml": _f("metadata:\n  {NS}: {TEN}-acme\n")},
    "ctl_rls_sql": {"schema.sql": _f("ALTER TABLE docs ENABLE {RLSEC};\n")},
    "ctl_rls_comment": {"rls.py": _f("# {RLS} policy keyed on {TID}\n")},
}

# (row, verdict on the live register, verdict at eb5dae0) -- pm.md's measured table
ROWS = [
    ("base", "PRESENT", "PRESENT"),
    ("a_cli", "PRESENT", "ABSENT"),
    ("b_deploy", "PRESENT", "ABSENT"),
    ("c_log", "PRESENT", "ABSENT"),
    ("d_i18n", "PRESENT", "ABSENT"),
    ("e_todo", "PRESENT", "ABSENT"),
    ("f_readme", "PRESENT", "MANUAL"),
    ("pkg", "PRESENT", "PRESENT"),
    ("ctl_store", "ABSENT", "ABSENT"),
    ("ctl_k8s_scoped", "ABSENT", "ABSENT"),
    ("ctl_rls_sql", "ABSENT", "ABSENT"),
    ("ctl_rls_comment", "ABSENT", "ABSENT"),
]

# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------

def _run(*argv: str) -> tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            code = main(list(argv))
        except SystemExit as exc:  # pragma: no cover - argparse refusal
            code = exc.code if isinstance(exc.code, int) else 2
    return int(code or 0), out.getvalue(), err.getvalue()


def _git_target(root: pathlib.Path, tree: dict[str, str]) -> pathlib.Path:
    root.mkdir(parents=True)
    for rel, body in tree.items():
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(body, encoding="utf-8")
    subprocess.run(["git", "init", "-q", str(root)], check=True, capture_output=True)
    subprocess.run(["git", "-C", str(root), "add", "-A"], check=True, capture_output=True)
    listed = subprocess.run(["git", "-C", str(root), "ls-files"], check=True,
                            capture_output=True, text=True).stdout.split()
    assert sorted(listed) == sorted(tree), listed  # premise: every file is tracked
    return root


def _finding(target: pathlib.Path, gaps: pathlib.Path) -> dict:
    code, out, err = _run("scan", str(target), "--json", "--gaps", str(gaps), "--gap", GAP)
    assert code == 0, err
    assert err == ""
    (finding,) = json.loads(out)["findings"]
    assert finding["gap_id"] == GAP
    return finding


def _tree(row: str) -> dict[str, str]:
    tree = dict(BASE)
    tree.update(EXTRA.get(row, {}))
    return tree


def _record_path(gaps: pathlib.Path) -> pathlib.Path:
    (path,) = sorted(gaps.glob(f"{GAP}-*.json"))
    return path


def _record() -> dict:
    return json.loads(_record_path(LIVE_GAPS).read_text(encoding="utf-8"))


def _sha_reachable() -> bool:
    probe = subprocess.run(["git", "-C", str(REPO_ROOT), "cat-file", "-e", f"{OLD_SHA}^{{commit}}"],
                           capture_output=True)
    return probe.returncode == 0


def _later_iteration_landed() -> bool:
    text = (REPO_ROOT / "PRODUCT.md").read_text(encoding="utf-8")
    return any(int(n) > ITER for n in re.findall(r"^- iter (\d+) ", text, re.M))


@pytest.fixture(scope="module")
def swapped_gaps(tmp_path_factory) -> pathlib.Path:
    """A copy of the live register with ONLY GAP-071 replaced by its eb5dae0 bytes."""
    if not _sha_reachable():
        pytest.skip(f"register sha {OLD_SHA} is unreachable (shallow clone?)")
    dest = tmp_path_factory.mktemp("swapped") / "gaps"
    shutil.copytree(LIVE_GAPS, dest)
    rel = _record_path(LIVE_GAPS).relative_to(REPO_ROOT).as_posix()
    old = subprocess.run(["git", "-C", str(REPO_ROOT), "show", f"{OLD_SHA}:{rel}"],
                         capture_output=True, check=True).stdout
    (dest / _record_path(LIVE_GAPS).name).write_bytes(old)
    return dest


@pytest.fixture(scope="module")
def old_gaps(tmp_path_factory) -> pathlib.Path:
    """The whole eb5dae0 register (for the self-scan comparison)."""
    if not _sha_reachable():
        pytest.skip(f"register sha {OLD_SHA} is unreachable (shallow clone?)")
    blob = subprocess.run(["git", "-C", str(REPO_ROOT), "archive", "--format=tar", OLD_SHA, "gaps"],
                          capture_output=True, check=True).stdout
    dest = tmp_path_factory.mktemp("old_register")
    with tarfile.open(fileobj=io.BytesIO(blob)) as tar:
        tar.extractall(dest, filter="data")
    gaps = dest / "gaps"
    assert len(list(gaps.glob("GAP-*.json"))) >= 100, "old register extraction is empty"
    return gaps


# ---------------------------------------------------------------------------
# Behaviors 1-9: decoy rows and controls, two-sided
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("row, new, _old", ROWS, ids=[r[0] for r in ROWS])
def test_b1_to_b9_live_register_verdicts(tmp_path, row, new, _old):
    assert _finding(_git_target(tmp_path / row, _tree(row)), LIVE_GAPS)["verdict"] == new


@pytest.mark.parametrize("row, _new, old", ROWS, ids=[r[0] for r in ROWS])
def test_b1_to_b9_old_record_verdicts(tmp_path, swapped_gaps, row, _new, old):
    """The other side of each row: the eb5dae0 GAP-071 record gives pm.md's old verdict."""
    assert _finding(_git_target(tmp_path / row, _tree(row)), swapped_gaps)["verdict"] == old


def test_swapped_register_differs_only_in_gap071(swapped_gaps):
    live = {p.name: p.read_bytes() for p in LIVE_GAPS.glob("GAP-*.json")}
    swap = {p.name: p.read_bytes() for p in swapped_gaps.glob("GAP-*.json")}
    assert sorted(live) == sorted(swap)
    assert [n for n in live if live[n] != swap[n]] == [_record_path(LIVE_GAPS).name]


@pytest.mark.parametrize("row", ["a_cli", "b_deploy", "c_log", "d_i18n", "e_todo", "f_readme"])
def test_decoy_file_is_never_cited_as_a_mitigation(tmp_path, row):
    """A decoy that no longer credits a mitigation must not appear among the locators."""
    finding = _finding(_git_target(tmp_path / row, _tree(row)), LIVE_GAPS)
    (decoy,) = EXTRA[row]
    assert finding["verdict"] == "PRESENT"
    assert not any(loc.startswith(decoy) for loc in finding["locations"]), finding["locations"]
    assert any(loc.startswith("retrieval.py") for loc in finding["locations"]), finding["locations"]


@pytest.mark.parametrize("row, cited", [
    ("ctl_store", "store.py"), ("ctl_k8s_scoped", "deploy.yaml"),
    ("ctl_rls_sql", "schema.sql"), ("ctl_rls_comment", "rls.py"),
])
def test_b8_control_absent_cites_the_mitigation_file(tmp_path, row, cited):
    """ABSENT is a positive mitigation: the finding names the file that carries it."""
    finding = _finding(_git_target(tmp_path / row, _tree(row)), LIVE_GAPS)
    assert finding["verdict"] == "ABSENT"
    assert any(loc.startswith(cited) for loc in finding["locations"]), finding["locations"]


# ---------------------------------------------------------------------------
# Behavior 10: the record's own fixtures, materialised and scanned
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("side, expected", [("bad", "PRESENT"), ("good", "ABSENT")])
def test_b10_own_fixtures(tmp_path, side, expected):
    tree = _record()["check"]["fixtures"][side]
    assert tree, side
    assert _finding(_git_target(tmp_path / side, tree), LIVE_GAPS)["verdict"] == expected


# ---------------------------------------------------------------------------
# Behavior 11: the committed pattern
# ---------------------------------------------------------------------------

def _expected_pattern() -> str:
    tv = "(" + "|".join([T["TEN"], "org" + "_id", "organiz" + "ation", "work" + "space", "cust" + "omer",
                         "account" + "_id"]) + ")"
    ns = T["NS"] + r"\s*[=:]"
    rls = r"\b" + T["RLS"] + r"\b"
    ten = T["TEN"]
    guards = [f"require_{ten}", f"enforce_{ten}", f"{ten}_guard", f"{ten}_scope",
              f"scoped_to_{ten}", f"scope_to_{ten}", f"with_{ten}", f"assert_{ten}",
              "Ten" + "antScoped", "Scoped" + "Retriever", f"per_{ten}_collection",
              f"collection_for_{ten}", f"{ten}_collection", "mandatory_filter",
              "forced_filter", f"{ten}_isolation"]
    alts = [ns + r"[^\n]{0,160}" + tv, tv + r"[^\n]{0,80}" + ns,
            "shard_key", "shard_key_selector", "row[_ ]?level[_ ]?security",
            rls + r"[^\n]{0,80}" + tv, tv + r"[^\n]{0,80}" + rls] + guards
    return "(?i)(" + "|".join(alts) + ")"


def _patterns() -> tuple[str, str]:
    check = _record()["check"]
    rule = check["present_when"]["rules"][1]
    assert rule["kind"] == "content_absent"
    return rule["pattern"], check["mitigated_when"]["pattern"]


def test_b11_both_fields_carry_the_same_pattern():
    absent, mitigated = _patterns()
    assert absent == mitigated


def test_b11_pattern_is_the_spec_string():
    absent, mitigated = _patterns()
    assert absent == _expected_pattern()
    assert mitigated == _expected_pattern()


def test_b11_no_bare_generic_alternative_left():
    ns, rls = T["NS"], T["RLS"]
    for pattern in _patterns():
        for bare in (ns + r"\s*=|", "|" + ns + ":|", "|" + r"\b" + rls + r"\b" + "|"):
            assert bare not in pattern, bare


def test_b11_named_guards_kept():
    ten = T["TEN"]
    for pattern in _patterns():
        for guard in (f"require_{ten}", f"enforce_{ten}", f"{ten}_guard", f"{ten}_scope",
                      "Ten" + "antScoped", "Scoped" + "Retriever", f"{ten}_isolation"):
            assert re.search(r"(?:\(|\|)" + re.escape(guard) + r"(?:\||\))", pattern), guard


def test_b11_globs_and_fixtures_unchanged_vs_old_record(swapped_gaps):
    old = json.loads(_record_path(swapped_gaps).read_text(encoding="utf-8"))["check"]
    new = _record()["check"]
    assert new["fixtures"] == old["fixtures"]
    assert new["applies_when"] == old["applies_when"]
    assert new["mitigated_when"]["globs"] == old["mitigated_when"]["globs"]
    assert new["present_when"]["rules"][0] == old["present_when"]["rules"][0]
    assert new["present_when"]["rules"][1]["globs"] == old["present_when"]["rules"][1]["globs"]


def test_acceptance_record_diff_touches_exactly_two_lines(swapped_gaps):
    old = _record_path(swapped_gaps).read_text(encoding="utf-8").splitlines()
    new = _record_path(LIVE_GAPS).read_text(encoding="utf-8").splitlines()
    assert len(old) == len(new)
    changed = [i for i, (a, b) in enumerate(zip(old, new)) if a != b]
    assert len(changed) == 2, changed
    assert all('"pattern"' in new[i] for i in changed)


def test_acceptance_validate_ok():
    code, out, err = _run("validate", str(LIVE_GAPS))
    assert code == 0, err
    assert re.fullmatch(r"OK: \d+ gap record\(s\) valid\.\n", out), out


# ---------------------------------------------------------------------------
# Behavior 12: the self-scan does not move
# ---------------------------------------------------------------------------

def _self_scan(gaps: pathlib.Path) -> dict[str, str]:
    code, out, err = _run("scan", str(REPO_ROOT), "--json", "--gaps", str(gaps))
    assert code == 0, err
    return {f["gap_id"]: f["verdict"] for f in json.loads(out)["findings"]}


@pytest.fixture(scope="module")
def self_new() -> dict[str, str]:
    return _self_scan(LIVE_GAPS)


def test_b12_self_scan_gap071_is_manual(self_new):
    assert self_new[GAP] == "MANUAL"


def test_b12_self_scan_map_unchanged_from_old_register(self_new, old_gaps):
    if _later_iteration_landed():
        pytest.skip("a later iteration edited the register; the eb5dae0 comparison has expired")
    old = _self_scan(old_gaps)
    assert len(self_new) == 119
    assert self_new == old
    counts: dict[str, int] = {}
    for verdict in self_new.values():
        counts[verdict] = counts.get(verdict, 0) + 1
    assert counts == {"ABSENT": 34, "MANUAL": 40, "NOT_APPLICABLE": 36, "PRESENT": 9}
