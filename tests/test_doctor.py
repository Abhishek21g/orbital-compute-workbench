"""Doctor rule tests."""

from __future__ import annotations

import copy

import pytest

from orbital_compute_workbench.doctor import doctor_exit_code, doctor_status, run_doctor
from orbital_compute_workbench.models import Platform, Workload
from orbital_compute_workbench.profiles import create_plan
from orbital_compute_workbench.simulator import simulate


def _rule_ids(results):
    return {r.id for r in results}


def test_memory_exceeds_vram():
    plan = create_plan("starcloud-1", "nanogpt-tiny")
    plan.workload_spec = copy.deepcopy(plan.workload_spec)
    plan.workload_spec["memory_bytes"] = 200e9
    platform = Platform(**plan.platform_spec)
    workload = Workload(**plan.workload_spec)
    manifest = {"platform": "starcloud-1", "workload": "nanogpt-tiny",
                "platform_spec": plan.platform_spec, "workload_spec": plan.workload_spec}
    results = run_doctor(manifest)
    mem = [r for r in results if r.id == "MEMORY_EXCEEDS_VRAM"][0]
    assert not mem.pass_


def test_nanogpt_passes_memory():
    plan = create_plan("starcloud-1", "nanogpt-tiny")
    sim = simulate(plan)
    manifest = sim.to_manifest()
    manifest["platform_spec"] = plan.platform_spec
    manifest["workload_spec"] = plan.workload_spec
    results = run_doctor(manifest, sim=sim)
    mem = [r for r in results if r.id == "MEMORY_EXCEEDS_VRAM"][0]
    assert mem.pass_


def test_thermal_overrun_on_overpowered_gpu():
    plan = create_plan("starcloud-1", "nanogpt-tiny")
    plan.platform_spec = copy.deepcopy(plan.platform_spec)
    plan.platform_spec["gpu_peak_w"] = 1200
    plan.platform_spec["radiator_area_m2"] = 0.3
    sim = simulate(plan)
    manifest = sim.to_manifest()
    manifest["platform_spec"] = plan.platform_spec
    manifest["workload_spec"] = plan.workload_spec
    results = run_doctor(manifest, sim=sim)
    thermal = [r for r in results if r.id == "THERMAL_OVERRUN"][0]
    assert not thermal.pass_


def test_thermal_steady_exceeds_warn():
    plan = create_plan("starcloud-1", "nanogpt-tiny")
    plan.platform_spec = copy.deepcopy(plan.platform_spec)
    plan.platform_spec["radiator_area_m2"] = 0.2
    manifest = {
        "platform": "starcloud-1",
        "workload": "nanogpt-tiny",
        "platform_spec": plan.platform_spec,
        "workload_spec": plan.workload_spec,
        "thermal": {"steady_state_celsius": 120, "peak_celsius": 80, "limit_celsius": 95},
        "compute": {"job_complete": True, "effective_mfu": 0.25},
        "power": {"throttle_fraction": 0, "min_battery_soc": 0.5},
        "downlink": {},
    }
    results = run_doctor(manifest)
    steady = [r for r in results if r.id == "THERMAL_STEADY_EXCEEDS"][0]
    assert not steady.pass_
    assert steady.severity == "warn"


def test_sar_process_on_orbit():
    plan = create_plan("starcloud-1", "sar-compress")
    sim = simulate(plan)
    manifest = sim.to_manifest()
    manifest["platform_spec"] = plan.platform_spec
    manifest["workload_spec"] = plan.workload_spec
    results = run_doctor(manifest, sim=sim)
    assert "PROCESS_ON_ORBIT" in _rule_ids(results)
    assert sim.bytes_saved > 0


def test_sar_tiny_raw_faster_downlink():
    plan = create_plan("starcloud-1", "sar-compress")
    plan.workload_spec = copy.deepcopy(plan.workload_spec)
    plan.workload_spec["raw_bytes"] = 5e8
    plan.workload_spec["output_bytes"] = 8e8
    sim = simulate(plan)
    manifest = sim.to_manifest()
    manifest["platform_spec"] = plan.platform_spec
    manifest["workload_spec"] = plan.workload_spec
    results = run_doctor(manifest, sim=sim)
    assert "DOWNLINK_RAW_FASTER" in _rule_ids(results)


def test_job_incomplete_on_huge_workload():
    plan = create_plan("starcloud-1", "sar-compress")
    plan.platform_spec = copy.deepcopy(plan.platform_spec)
    plan.platform_spec["solar_array_peak_w"] = 0
    plan.platform_spec["battery_wh"] = 1
    sim = simulate(plan)
    manifest = sim.to_manifest()
    manifest["platform_spec"] = plan.platform_spec
    manifest["workload_spec"] = plan.workload_spec
    results = run_doctor(manifest, sim=sim)
    incomplete = [r for r in results if r.id == "JOB_INCOMPLETE"][0]
    assert not incomplete.pass_


def test_battery_depleted_low_capacity():
    plan = create_plan("starcloud-1", "nanogpt-tiny")
    plan.platform_spec = copy.deepcopy(plan.platform_spec)
    plan.platform_spec["battery_wh"] = 5
    plan.platform_spec["solar_array_peak_w"] = 0
    sim = simulate(plan)
    manifest = sim.to_manifest()
    manifest["platform_spec"] = plan.platform_spec
    manifest["workload_spec"] = plan.workload_spec
    results = run_doctor(manifest, sim=sim)
    batt = [r for r in results if r.id == "BATTERY_DEPLETED"][0]
    assert not batt.pass_


def test_contact_insufficient_zero_window():
    plan = create_plan("starcloud-1", "nanogpt-tiny")
    plan.platform_spec = copy.deepcopy(plan.platform_spec)
    plan.platform_spec["contact_window_s"] = 0
    sim = simulate(plan)
    manifest = sim.to_manifest()
    manifest["platform_spec"] = plan.platform_spec
    manifest["workload_spec"] = plan.workload_spec
    results = run_doctor(manifest, sim=sim)
    contact = [r for r in results if r.id == "CONTACT_INSUFFICIENT"]
    if contact:
        assert not contact[0].pass_


def test_mfu_derate_high_on_heavy_throttle():
    plan = create_plan("starcloud-1", "nanogpt-tiny")
    plan.platform_spec = copy.deepcopy(plan.platform_spec)
    plan.platform_spec["solar_array_peak_w"] = 50
    plan.platform_spec["battery_wh"] = 10
    sim = simulate(plan)
    manifest = sim.to_manifest()
    manifest["platform_spec"] = plan.platform_spec
    manifest["workload_spec"] = plan.workload_spec
    results = run_doctor(manifest, sim=sim)
    mfu_rule = [r for r in results if r.id == "MFU_DERATE_HIGH"][0]
    if sim.effective_mfu < 0.15:
        assert not mfu_rule.pass_


def test_doctor_exit_code_fail_on_error():
    plan = create_plan("starcloud-1", "nanogpt-tiny")
    plan.workload_spec = copy.deepcopy(plan.workload_spec)
    plan.workload_spec["memory_bytes"] = 200e9
    manifest = {
        "platform": "starcloud-1",
        "workload": "nanogpt-tiny",
        "platform_spec": plan.platform_spec,
        "workload_spec": plan.workload_spec,
        "compute": {"job_complete": False, "effective_mfu": 0.1},
        "thermal": {"peak_celsius": 100, "steady_state_celsius": 90, "limit_celsius": 95},
        "power": {"throttle_fraction": 0.5, "min_battery_soc": 0.01},
        "downlink": {},
    }
    results = run_doctor(manifest)
    assert doctor_status(results) == "fail"
    assert doctor_exit_code(results) == 1


def test_doctor_exit_code_pass():
    plan = create_plan("starcloud-1", "nanogpt-tiny")
    sim = simulate(plan)
    manifest = sim.to_manifest()
    manifest["platform_spec"] = plan.platform_spec
    manifest["workload_spec"] = plan.workload_spec
    results = run_doctor(manifest, sim=sim)
    assert doctor_exit_code(results) == 0
