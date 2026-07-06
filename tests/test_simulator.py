"""Simulator unit tests."""

from __future__ import annotations

import copy

import pytest

from orbital_compute_workbench.models import Plan, Platform
from orbital_compute_workbench.profiles import create_plan
from orbital_compute_workbench.simulator import (
    radiated_power,
    simulate,
    solar_power,
    steady_state_temp_c,
    sun_visible,
)


@pytest.fixture
def nanogpt_plan() -> Plan:
    return create_plan("starcloud-1", "nanogpt-tiny")


def test_nanogpt_completes_on_sc1(nanogpt_plan: Plan):
    sim = simulate(nanogpt_plan, seed=42)
    assert sim.job_complete
    assert sim.wall_seconds < 2 * 5436
    assert sim.peak_temp_c <= 95.0


def test_deterministic_same_seed(nanogpt_plan: Plan):
    a = simulate(nanogpt_plan, seed=42)
    b = simulate(nanogpt_plan, seed=42)
    assert a.run_id == b.run_id
    assert a.flops_achieved == b.flops_achieved
    assert a.peak_temp_c == b.peak_temp_c


def test_different_seed_same_run_id(nanogpt_plan: Plan):
    a = simulate(nanogpt_plan, seed=42)
    b = simulate(nanogpt_plan, seed=99)
    assert a.run_id != b.run_id


def test_high_gpu_power_triggers_thermal_or_throttle():
    plan = create_plan("starcloud-1", "nanogpt-tiny")
    plan.platform_spec = copy.deepcopy(plan.platform_spec)
    plan.platform_spec["gpu_peak_w"] = 1500
    plan.platform_spec["radiator_area_m2"] = 0.25
    sim = simulate(plan, seed=42)
    assert sim.peak_temp_c > 95.0 or sim.throttle_fraction > 0.05


def test_solar_zero_in_eclipse():
    platform = Platform(**create_plan("starcloud-1", "nanogpt-tiny").platform_spec)
    t_eclipse = platform.orbital_period_s * 0.9
    assert sun_visible(t_eclipse, platform) == 0.0
    assert solar_power(t_eclipse, platform) == 0.0


def test_solar_positive_in_sunlit():
    platform = Platform(**create_plan("starcloud-1", "nanogpt-tiny").platform_spec)
    t_sun = platform.orbital_period_s * 0.1
    assert solar_power(t_sun, platform) > 0.0


def test_steady_state_temp_increases_with_power():
    platform = Platform(**create_plan("starcloud-1", "nanogpt-tiny").platform_spec)
    low = steady_state_temp_c(platform, 200)
    high = steady_state_temp_c(platform, 800)
    assert high > low


def test_radiated_power_increases_with_temp():
    platform = Platform(**create_plan("starcloud-1", "nanogpt-tiny").platform_spec)
    assert radiated_power(350, platform) > radiated_power(300, platform)


def test_sc2_faster_than_sc1_on_sar():
    plan1 = create_plan("starcloud-1", "sar-compress")
    plan2 = create_plan("starcloud-2", "sar-compress")
    assert plan2.theoretical_wall_s < plan1.theoretical_wall_s


def test_timeline_not_empty(nanogpt_plan: Plan):
    sim = simulate(nanogpt_plan, seed=42)
    assert len(sim.timeline) > 0
    assert sim.timeline[0].t_s == 0.0


def test_effective_mfu_positive(nanogpt_plan: Plan):
    sim = simulate(nanogpt_plan, seed=42)
    assert sim.effective_mfu > 0.0


def test_terrestrial_baseline_computed(nanogpt_plan: Plan):
    sim = simulate(nanogpt_plan, seed=42)
    assert sim.terrestrial_kwh > 0.0
    assert sim.terrestrial_cost_usd > 0.0
