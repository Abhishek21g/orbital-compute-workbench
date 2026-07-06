"""Workload FLOPs and profile tests."""

from __future__ import annotations

from orbital_compute_workbench.profiles import create_plan, list_platforms, list_workloads, load_workload
from orbital_compute_workbench.simulator import simulate


def test_list_profiles_non_empty():
    assert "starcloud-1" in list_platforms()
    assert "starcloud-2" in list_platforms()
    assert "nanogpt-tiny" in list_workloads()
    assert "sar-compress" in list_workloads()


def test_nanogpt_flops_budget():
    wl = load_workload("nanogpt-tiny")
    expected = 6 * 1.3e6 * 3.2e5
    assert wl.flops_budget() == expected


def test_infer_flops_budget():
    wl = load_workload("inference-batch")
    expected = 2 * 7e9 * 65536
    assert wl.flops_budget() == expected


def test_sar_flops_budget():
    wl = load_workload("sar-compress")
    expected = 50 * 1.2e12
    assert wl.flops_budget() == expected


def test_plan_has_assumptions():
    plan = create_plan("starcloud-1", "nanogpt-tiny")
    assert "gpu_derated_power_orbit" in plan.assumptions


def test_inference_batch_completes():
    plan = create_plan("starcloud-2", "inference-batch")
    sim = simulate(plan)
    assert sim.job_complete
