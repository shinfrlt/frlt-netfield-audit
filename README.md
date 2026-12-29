# frlt-netfield-audit
# frlt-netfield-audit

[![Axiom Audit](https://github.com/shinfrlt/frlt-netfield-audit/actions/workflows/audit.yml/badge.svg)](https://github.com/shinfrlt/frlt-netfield-audit/actions/workflows/audit.yml)
<!-- [![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.XXXXXXX.svg)](https://doi.org/10.5281/zenodo.XXXXXXX) -->

Automated logical integrity and independence audit repository for the **FRLT / Net-Field framework**.

## Repository Structure

| Path | Role |
| :--- | :--- |
| `.github/workflows/audit.yml` | GitHub Actions workflow (`Axiom Audit`) |
| `audit_tests/axiom_table.json` | Single source of truth (SSOT) for the 14 axioms (`Group A`: `M1`–`M4`, `Group B`: `3.1`–`3.10`) |
| `scripts/sync_axiom_table.py` | Strict validator syncing `axiom_table.json` against the LaTeX manuscript |
| `audit_tests/test_axiom_independence.py` | `pytest` suite verifying axiom independence and invariants |
| `papers/frlt_netfield_short_report_en.tex` | English short report LaTeX manuscript |

## Local Verification

```bash
python scripts/sync_axiom_table.py --strict --json audit_tests/axiom_table.json --tex papers/frlt_netfield_short_report_en.tex
pytest audit_tests/test_axiom_independence.py
