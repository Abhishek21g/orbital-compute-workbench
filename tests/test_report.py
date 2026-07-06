"""Report generation tests."""

from __future__ import annotations

from orbital_compute_workbench.profiles import create_plan
from orbital_compute_workbench.report import render_markdown
from orbital_compute_workbench.simulator import simulate
from orbital_compute_workbench.doctor import run_doctor, doctor_status


def test_report_contains_required_sections():
    plan = create_plan("starcloud-1", "nanogpt-tiny")
    sim = simulate(plan)
    manifest = sim.to_manifest()
    manifest["platform_spec"] = plan.platform_spec
    manifest["workload_spec"] = plan.workload_spec
    results = run_doctor(manifest, sim=sim)
    manifest["doctor"] = [r.to_dict() for r in results]
    manifest["status"] = doctor_status(results)

    md = render_markdown(manifest)
    assert "## Compute" in md
    assert "## Thermal" in md
    assert "## Downlink" in md
    assert "## Energy baseline" in md
    assert "## Doctor" in md
    assert "Not affiliated" in md


def test_manifest_schema_keys():
    plan = create_plan("starcloud-1", "nanogpt-tiny")
    sim = simulate(plan)
    manifest = sim.to_manifest()
    for key in ("run_id", "seed", "platform", "workload", "compute", "thermal", "power", "downlink", "baseline"):
        assert key in manifest
