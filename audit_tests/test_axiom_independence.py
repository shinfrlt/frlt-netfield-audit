
"""Independence, DAG integrity, and SSOT consistency tests for axiom_table.json."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
JSON_PATH = REPO_ROOT / "audit_tests" / "axiom_table.json"
SCRIPT_PATH = REPO_ROOT / "scripts" / "sync_axiom_table.py"
TEX_JA = REPO_ROOT / "papers" / "frlt_netfield_short_report_ja.tex"
TEX_EN = REPO_ROOT / "papers" / "frlt_netfield_short_report_en.tex"


@pytest.fixture(scope="module")
def table_data() -> dict:
    assert JSON_PATH.exists(), f"Missing SSOT table: {JSON_PATH}"
    return json.loads(JSON_PATH.read_text(encoding="utf-8"))


def test_axiom_counts_and_groups(table_data: dict) -> None:
    axioms = table_data["axioms"]
    ids = [ax["id"] for ax in axioms]

    assert len(axioms) == 14
    assert len(ids) == len(set(ids)), "Duplicate axiom IDs detected"

    group_a = [ax for ax in axioms if ax["group"] == "A"]
    group_b = [ax for ax in axioms if ax["group"] == "B"]
    assert len(group_a) == 4
    assert len(group_b) == 10

    counts = table_data["counts"]
    assert counts["total"] == 14
    assert counts["group_a"] == 4
    assert counts["group_b"] == 10


def test_dependency_dag_is_acyclic_and_closed(table_data: dict) -> None:
    by_id = {ax["id"]: ax for ax in table_data["axioms"]}

    for ax_id, node in by_id.items():
        for dep in node.get("depends_on", []):
            assert dep in by_id, f"Axiom {ax_id} references unknown dependency {dep}"

    state: dict[str, int] = {}  # 0=unvisited, 1=visiting, 2=visited

    def dfs(node_id: str) -> None:
        s = state.get(node_id, 0)
        assert s != 1, f"Cycle detected involving axiom {node_id}"
        if s == 2:
            return
        state[node_id] = 1
        for dep in by_id[node_id].get("depends_on", []):
            dfs(dep)
        state[node_id] = 2

    for ax_id in by_id:
        dfs(ax_id)


def test_structural_invariants(table_data: dict) -> None:
    by_id = {ax["id"]: ax for ax in table_data["axioms"]}

    # 3.3 and 3.4 are parallel peers (neither depends on the other)
    assert "3.4" not in by_id["3.3"].get("depends_on", [])
    assert "3.3" not in by_id["3.4"].get("depends_on", [])
    assert "3.4" in by_id["3.3"].get("parallel_with", [])
    assert "3.3" in by_id["3.4"].get("parallel_with", [])

    # 3.8 truncation bound
    assert by_id["3.8"].get("max_n") == 4

    # 3.10 boundary set
    assert set(by_id["3.10"].get("boundary", [])) == {"3.1", "3.9"}


def test_group_a_roots_have_no_group_b_dependencies(table_data: dict) -> None:
    group_b_ids = {ax["id"] for ax in table_data["axioms"] if ax["group"] == "B"}
    for ax in table_data["axioms"]:
        if ax["group"] == "A":
            deps = set(ax.get("depends_on", []))
            assert deps.isdisjoint(group_b_ids), f"Group-A axiom {ax['id']} depends on Group-B: {deps & group_b_ids}"


def test_sync_script_strict_with_bilingual_tex() -> None:
    if not (TEX_JA.exists() and TEX_EN.exists()):
        pytest.skip("Bilingual LaTeX sources not yet present in papers/")

    proc = subprocess.run(
        [
            sys.executable,
            str(SCRIPT_PATH),
            "--strict",
            "--json",
            str(JSON_PATH),
            "--tex",
            str(TEX_JA),
            str(TEX_EN),
        ],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, f"sync_axiom_table.py failed:\n{proc.stdout}\n{proc.stderr}"
