
#!/usr/bin/env python3
"""Synchronize and validate axiom_table.json against bilingual LaTeX sources."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any


def load_table(json_path: Path) -> dict[str, Any]:
    data = json.loads(json_path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not isinstance(data.get("axioms"), list):
        raise ValueError("Invalid axiom_table.json: missing 'axioms' list.")
    return data


def validate_structure(data: dict[str, Any], strict: bool) -> list[str]:
    errors: list[str] = []
    axioms = data["axioms"]
    ids = [a.get("id") for a in axioms]

    if len(ids) != len(set(ids)):
        errors.append("Duplicate axiom IDs found in axiom_table.json.")

    counts = data.get("counts", {})
    group_a_count = sum(1 for a in axioms if a.get("group") == "A")
    group_b_count = sum(1 for a in axioms if a.get("group") == "B")

    if counts.get("total") != len(axioms):
        errors.append(f"counts.total ({counts.get('total')}) != len(axioms) ({len(axioms)}).")
    if counts.get("group_a") != group_a_count:
        errors.append(f"counts.group_a ({counts.get('group_a')}) != actual ({group_a_count}).")
    if counts.get("group_b") != group_b_count:
        errors.append(f"counts.group_b ({counts.get('group_b')}) != actual ({group_b_count}).")

    if strict:
        if len(axioms) != 14 or group_a_count != 4 or group_b_count != 10:
            errors.append(
                f"Strict count mismatch: expected 14 (A=4, B=10), got {len(axioms)} (A={group_a_count}, B={group_b_count})."
            )

        by_id = {a["id"]: a for a in axioms if "id" in a}
        for ax_id in ("3.3", "3.4", "3.8", "3.10"):
            if ax_id not in by_id:
                errors.append(f"Missing required axiom '{ax_id}' in strict mode.")

        ax_3_3 = by_id.get("3.3", {})
        ax_3_4 = by_id.get("3.4", {})
        if "3.4" not in ax_3_3.get("parallel_with", []) or "3.3" not in ax_3_4.get("parallel_with", []):
            errors.append("Strict check failed: 3.3 and 3.4 must declare each other in parallel_with.")

        ax_3_8 = by_id.get("3.8", {})
        if ax_3_8.get("max_n") != 4:
            errors.append(f"Strict check failed: axiom 3.8 max_n must be 4, got {ax_3_8.get('max_n')}.")

        ax_3_10 = by_id.get("3.10", {})
        boundary = set(ax_3_10.get("boundary", []))
        if boundary != {"3.1", "3.9"}:
            errors.append(f"Strict check failed: axiom 3.10 boundary must be {{'3.1', '3.9'}}, got {sorted(boundary)}.")

        # Check DAG acyclicity and dependency references
        id_set = set(by_id.keys())
        for ax_id, node in by_id.items():
            for dep in node.get("depends_on", []):
                if dep not in id_set:
                    errors.append(f"Axiom {ax_id} depends on unknown axiom '{dep}'.")

        visiting: set[str] = set()
        visited: set[str] = set()

        def dfs(node_id: str) -> None:
            if node_id in visited:
                return
            if node_id in visiting:
                errors.append(f"Cycle detected in depends_on involving '{node_id}'.")
                return
            visiting.add(node_id)
            for dep in by_id.get(node_id, {}).get("depends_on", []):
                if dep in by_id:
                    dfs(dep)
            visiting.remove(node_id)
            visited.add(node_id)

        for ax_id in by_id:
            dfs(ax_id)

    return errors


def check_tex_references(axioms: list[dict[str, Any]], tex_paths: list[Path], strict: bool) -> list[str]:
    errors: list[str] = []
    expected_ids = [a["id"] for a in axioms if "id" in a]

    for tex_path in tex_paths:
        if not tex_path.exists():
            msg = f"Missing LaTeX file: {tex_path}"
            if strict:
                errors.append(msg)
            else:
                print(f"[WARN] {msg}")
            continue

        content = tex_path.read_text(encoding="utf-8")
        missing = [ax_id for ax_id in expected_ids if not re.search(rf"\b{re.escape(ax_id)}\b", content)]
        if missing:
            msg = f"{tex_path}: missing axiom references {missing}"
            if strict:
                errors.append(msg)
            else:
                print(f"[WARN] {msg}")

        if strict and tex_path.name.endswith("_ja.tex"):
            if "3.8" in content and not re.search(r"n\s*(<=|\\le|\\leq)\s*4", content):
                errors.append(f"{tex_path}: strict check failed for 3.8 truncation (n <= 4).")
        if strict and tex_path.name.endswith("_en.tex"):
            if "3.8" in content and not re.search(r"n\s*(<=|\\le|\\leq)\s*4", content):
                errors.append(f"{tex_path}: strict check failed for 3.8 truncation (n <= 4).")

    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate and sync axiom_table.json with LaTeX sources.")
    parser.add_argument("--json", required=True, type=Path, help="Path to axiom_table.json")
    parser.add_argument("--tex", nargs="*", type=Path, default=[], help="Paths to bilingual LaTeX sources")
    parser.add_argument("--strict", action="store_true", help="Enforce strict counts, invariants, and TeX presence")
    args = parser.parse_args()

    try:
        data = load_table(args.json)
    except Exception as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 1

    errors = validate_structure(data, strict=args.strict)
    errors.extend(check_tex_references(data["axioms"], args.tex, strict=args.strict))

    if errors:
        for err in errors:
            print(f"[FAIL] {err}", file=sys.stderr)
        return 1

    print(f"[OK] Synced {len(data['axioms'])} axioms from {args.json} (strict={args.strict}).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
