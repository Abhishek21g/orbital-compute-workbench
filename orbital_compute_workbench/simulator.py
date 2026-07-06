"""Deterministic orbital power, thermal, and compute simulator."""

from __future__ import annotations

import math

from orbital_compute_workbench.models import (
    Plan,
    Platform,
    SimulationResult,
    TimelineStep,
    Workload,
)
from orbital_compute_workbench.profiles import load_platform, load_workload, make_run_id

STEFAN_BOLTZMANN = 5.67e-8
DEFAULT_DT_S = 60.0
DEFAULT_SEED = 42
DEFAULT_COST_PER_KWH = 0.12
INITIAL_TEMP_K = 300.0


def orbital_phase(t_s: float, orbital_period_s: float) -> float:
    return (2.0 * math.pi * (t_s % orbital_period_s)) / orbital_period_s


def sun_visible(t_s: float, platform: Platform) -> float:
    phi = orbital_phase(t_s, platform.orbital_period_s)
    sunlit = phi < 2.0 * math.pi * (1.0 - platform.eclipse_fraction)
    if not sunlit:
        return 0.0
    return max(0.0, math.cos(phi))


def solar_power(t_s: float, platform: Platform) -> float:
    eta_sun = sun_visible(t_s, platform)
    return platform.solar_array_peak_w * eta_sun * platform.panel_efficiency


def radiated_power(temp_k: float, platform: Platform) -> float:
    t4_diff = temp_k**4 - platform.t_sink_k**4
    return platform.radiator_epsilon * STEFAN_BOLTZMANN * platform.radiator_area_m2 * max(0.0, t4_diff)


def steady_state_temp_c(platform: Platform, power_w: float | None = None) -> float:
    p = power_w if power_w is not None else platform.gpu_peak_w
    denom = platform.radiator_epsilon * STEFAN_BOLTZMANN * platform.radiator_area_m2
    t4 = (p / denom) + platform.t_sink_k**4
    return t4**0.25 - 273.15


def in_contact_window(t_s: float, platform: Platform) -> bool:
    phase_in_orbit = t_s % platform.orbital_period_s
    return phase_in_orbit < platform.contact_window_s


def simulate(
    plan: Plan,
    seed: int = DEFAULT_SEED,
    dt_s: float = DEFAULT_DT_S,
    cost_per_kwh: float = DEFAULT_COST_PER_KWH,
) -> SimulationResult:
    platform = Platform(**plan.platform_spec)
    workload = Workload(**plan.workload_spec)

    flops_budget = plan.flops_budget
    peak_flops = platform.gpu_peak_flops
    theoretical_wall = flops_budget / (workload.mfu * peak_flops)

    min_sim = 2.0 * platform.orbital_period_s
    t_sim = max(min_sim, theoretical_wall * 1.2)
    steps = max(1, int(math.ceil(t_sim / dt_s)))

    battery_j = platform.battery_j
    energy_batt = 0.8 * battery_j
    temp_k = INITIAL_TEMP_K

    flops_total = 0.0
    job_complete = False
    completion_time = t_sim

    throttle_steps = 0
    active_steps = 0
    compute_seconds = 0.0
    min_soc = 1.0
    min_soc_active = 1.0
    peak_temp_c = temp_k - 273.15
    contact_seconds = 0.0

    timeline: list[TimelineStep] = []

    for k in range(steps):
        t_s = k * dt_s
        u_requested = 0.0 if job_complete else 1.0

        p_solar = solar_power(t_s, platform)
        in_eclipse = sun_visible(t_s, platform) == 0.0
        in_contact = in_contact_window(t_s, platform)
        if in_contact:
            contact_seconds += dt_s

        # Available power before deciding GPU draw
        p_avail = p_solar + (energy_batt / dt_s) - platform.bus_w
        gpu_headroom = max(0.0, p_avail)
        gpu_span = max(1e-9, platform.gpu_peak_w - platform.gpu_idle_w)
        u_max = min(1.0, gpu_headroom / gpu_span) if u_requested > 0 else 0.0
        u_actual = u_requested * u_max

        if u_requested > 0:
            active_steps += 1
            compute_seconds += dt_s
            if u_actual < u_requested - 1e-9:
                throttle_steps += 1

        p_gpu = platform.gpu_idle_w + u_actual * (platform.gpu_peak_w - platform.gpu_idle_w)
        p_load = platform.bus_w + p_gpu

        energy_batt = max(0.0, min(battery_j, energy_batt + (p_solar - p_load) * dt_s))
        soc = energy_batt / battery_j if battery_j > 0 else 0.0
        min_soc = min(min_soc, soc)
        if u_requested > 0:
            min_soc_active = min(min_soc_active, soc)

        p_rad = radiated_power(temp_k, platform)
        temp_k = temp_k + ((p_gpu - p_rad) / platform.thermal_capacitance_j_per_k) * dt_s
        temp_c = temp_k - 273.15
        peak_temp_c = max(peak_temp_c, temp_c)

        flops_delta = workload.mfu * peak_flops * u_actual * dt_s
        if not job_complete:
            flops_total += flops_delta
            if flops_total >= flops_budget:
                job_complete = True
                completion_time = t_s + dt_s
                flops_total = flops_budget

        timeline.append(
            TimelineStep(
                t_s=t_s,
                solar_w=p_solar,
                load_w=p_load,
                gpu_w=p_gpu,
                battery_soc=soc,
                temp_c=temp_c,
                utilization=u_requested,
                utilization_actual=u_actual,
                flops_delta=flops_delta,
                flops_total=min(flops_total, flops_budget),
                in_contact=in_contact,
                in_eclipse=in_eclipse,
            )
        )

    wall_seconds = completion_time if job_complete else t_sim
    active_time = compute_seconds if compute_seconds > 0 else wall_seconds
    effective_mfu = flops_total / (peak_flops * active_time) if active_time > 0 else 0.0
    throttle_fraction = throttle_steps / active_steps if active_steps > 0 else 0.0

    raw_bytes = workload.raw_bytes
    out_bytes = workload.downlink_output_bytes()
    downlink_rate = platform.downlink_bps
    pass_duty = contact_seconds / t_sim if t_sim > 0 else 0.0

    t_down_raw = (raw_bytes * 8 / downlink_rate) / pass_duty if raw_bytes > 0 and pass_duty > 0 else 0.0
    t_down_proc = (out_bytes * 8 / downlink_rate) / pass_duty if out_bytes > 0 and pass_duty > 0 else 0.0
    t_proc = wall_seconds
    bytes_saved = max(0.0, raw_bytes - out_bytes) if raw_bytes > 0 else 0.0

    downlink_bytes_capacity = downlink_rate * contact_seconds / 8.0
    terrestrial_kwh = platform.gpu_peak_w * wall_seconds / 3600.0 / 1000.0
    terrestrial_cost = terrestrial_kwh * cost_per_kwh

    run_id = make_run_id(plan.plan_id, seed)

    return SimulationResult(
        run_id=run_id,
        seed=seed,
        plan=plan,
        flops_budget=flops_budget,
        flops_achieved=flops_total,
        wall_seconds=wall_seconds,
        effective_mfu=effective_mfu,
        peak_temp_c=peak_temp_c,
        steady_state_temp_c=steady_state_temp_c(platform),
        throttle_fraction=throttle_fraction,
        min_battery_soc=min_soc_active if active_steps > 0 else min_soc,
        contact_seconds=contact_seconds,
        downlink_bytes_capacity=downlink_bytes_capacity,
        t_down_raw_s=t_down_raw,
        t_down_proc_s=t_down_proc,
        t_proc_s=t_proc,
        bytes_saved=bytes_saved,
        terrestrial_kwh=terrestrial_kwh,
        terrestrial_cost_usd=terrestrial_cost,
        job_complete=job_complete,
        timeline=timeline,
    )
