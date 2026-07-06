# Execution Board — Orbital Compute Workbench

**Track:** Product only (no upstream PR)  
**Branch:** `feature/orbital-compute-workbench`  
**Brief:** `agent/TARGET_BRIEF_STARCLOUD.md`  
**Status:** Phase 3 complete — published + site deployed

---

## Product Track Tasks

| # | Task | File(s) | Status |
|---|------|---------|--------|
| 1 | Package scaffold + pyproject | `pyproject.toml`, `orbital_compute_workbench/` | done |
| 2 | Platform profiles | `profiles/platforms/starcloud-{1,2}.yaml` | done |
| 3 | Workload profiles | `profiles/workloads/*.yaml` | done |
| 4 | Simulator (solar/thermal/power) | `orbital_compute_workbench/simulator.py` | done |
| 5 | Doctor rules (10 rules) | `orbital_compute_workbench/doctor.py` | done |
| 6 | Report generator | `orbital_compute_workbench/report.py` | done |
| 7 | CLI plan/run/doctor/report | `orbital_compute_workbench/cli.py` | done |
| 8 | 20+ pytest | `tests/` | done |
| 9 | Worked example receipt | `examples/nanogpt-orbit-receipt.json` | done |
| 10 | Static site | `site/` | done |

---

## CLI Commands

```bash
orbital-compute plan   --workload nanogpt-tiny --platform starcloud-1 [--json] [--out-dir out]
orbital-compute run    --plan out/plans/<id>.json [--seed 42] [--json] [--out-dir out]
orbital-compute doctor --receipt out/receipts/<id>/manifest.json [--json]
orbital-compute report --receipt out/receipts/<id>/manifest.json [--format md|json]
```

---

## Test Files

| File | Coverage |
|------|----------|
| `tests/test_simulator.py` | solar, thermal, power throttle, determinism |
| `tests/test_doctor.py` | all 10 doctor rules |
| `tests/test_workloads.py` | FLOPs budgets, memory, downlink tradeoff |
| `tests/test_cli.py` | plan/run/doctor/report end-to-end, --json |
| `tests/test_report.py` | markdown sections, receipt schema |

---

## Verification

```bash
cd ~/starcloud
pip install -e ".[dev]"
pytest -q
orbital-compute plan --workload nanogpt-tiny --platform starcloud-1
orbital-compute run --plan out/plans/*.json
orbital-compute doctor --receipt out/receipts/*/manifest.json
orbital-compute report --receipt out/receipts/*/manifest.json
```

---

## Phase Gate

| Phase | Output | Status |
|-------|--------|--------|
| 1 | TARGET_BRIEF + equations | done |
| 2 | EXECUTION_BOARD + MVP + tests | done |
| 3 | GitHub publish + site deploy | **done** |
| 4 | Outreach draft | pending |

---

## DO NOT

- Claim Starcloud or NVIDIA partnership
- Use unpublished proprietary bus/thermal numbers without `ASSUMPTION` label
- Open upstream PR (no public engineering GitHub)
