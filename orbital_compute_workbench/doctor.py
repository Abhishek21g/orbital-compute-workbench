"""Doctor rules for orbital constraint validation."""

from __future__ import annotations

from orbital_compute_workbench.models import DoctorResult, Plan, SimulationResult, Workload
from orbital_compute_workbench.simulator import steady_state_temp_c
from orbital_compute_workbench.models import Platform


def _platform_from_plan(plan: Plan) -> Platform:
    return Platform(**plan.platform_spec)


def _workload_from_plan(plan: Plan) -> Workload:
    return Workload(**plan.workload_spec)


def run_doctor(manifest: dict, sim: SimulationResult | None = None) -> list[DoctorResult]:
    plan_data = {
        "platform_spec": manifest.get("platform_spec") or _spec_from_manifest(manifest, "platform"),
        "workload_spec": manifest.get("workload_spec") or _spec_from_manifest(manifest, "workload"),
    }
    platform = Platform(**plan_data["platform_spec"]) if plan_data["platform_spec"] else _platform_from_manifest(manifest)
    workload = Workload(**plan_data["workload_spec"]) if plan_data["workload_spec"] else _workload_from_manifest(manifest)

    results: list[DoctorResult] = []

    # Pre-check: memory
    results.append(_check_memory(platform, workload))

    t_max = platform.gpu_t_max_c
    t_ss = manifest.get("thermal", {}).get("steady_state_celsius")
    if t_ss is None and sim is not None:
        t_ss = sim.steady_state_temp_c
    if t_ss is None:
        t_ss = steady_state_temp_c(platform)
    results.append(
        DoctorResult(
            id="THERMAL_STEADY_EXCEEDS",
            severity="warn",
            pass_=t_ss <= t_max,
            message="Steady-state junction temperature within limit"
            if t_ss <= t_max
            else f"Steady-state {t_ss:.1f}°C exceeds limit {t_max}°C at peak GPU power",
            evidence={"steady_state_celsius": t_ss, "limit_celsius": t_max},
        )
    )

    if sim is not None:
        results.extend(_post_sim_checks(sim, platform, workload))
    else:
        compute = manifest.get("compute", {})
        thermal = manifest.get("thermal", {})
        power = manifest.get("power", {})
        downlink = manifest.get("downlink", {})

        peak_t = thermal.get("peak_celsius", 0)
        results.append(
            DoctorResult(
                id="THERMAL_OVERRUN",
                severity="error",
                pass_=peak_t <= t_max,
                message="Peak temperature within limit"
                if peak_t <= t_max
                else f"Peak {peak_t}°C exceeded limit {t_max}°C",
                evidence={"peak_celsius": peak_t, "limit_celsius": t_max},
            )
        )

        throttle = power.get("throttle_fraction", 0)
        results.append(
            DoctorResult(
                id="POWER_CAP_THROTTLE",
                severity="warn",
                pass_=throttle <= 0.05,
                message="Power throttling within acceptable bounds"
                if throttle <= 0.05
                else f"GPU throttled {throttle:.1%} of active steps",
                evidence={"throttle_fraction": throttle},
            )
        )

        min_soc = power.get("min_battery_soc", 1.0)
        results.append(
            DoctorResult(
                id="BATTERY_DEPLETED",
                severity="error",
                pass_=min_soc >= 0.05,
                message="Battery state of charge remained above 5%"
                if min_soc >= 0.05
                else f"Battery dropped to {min_soc:.1%} SoC during compute",
                evidence={"min_battery_soc": min_soc},
            )
        )

        job_complete = compute.get("job_complete", False)
        results.append(
            DoctorResult(
                id="JOB_INCOMPLETE",
                severity="error",
                pass_=job_complete,
                message="Workload completed within simulation window"
                if job_complete
                else "Workload did not finish before simulation ended",
                evidence={
                    "flops_achieved": compute.get("flops_achieved"),
                    "flops_budget": compute.get("flops_budget"),
                },
            )
        )

        eff_mfu = compute.get("effective_mfu", 1.0)
        results.append(
            DoctorResult(
                id="MFU_DERATE_HIGH",
                severity="warn",
                pass_=not (throttle > 0.05 and eff_mfu < 0.15),
                message="Effective MFU acceptable"
                if not (throttle > 0.05 and eff_mfu < 0.15)
                else f"Effective MFU {eff_mfu:.3f} below 0.15 after throttling",
                evidence={"effective_mfu": eff_mfu, "throttle_fraction": throttle},
            )
        )

        out_bytes = downlink.get("output_bytes", 0)
        cap = downlink.get("downlink_bytes_capacity", float("inf"))
        if out_bytes > 0:
            results.append(
                DoctorResult(
                    id="CONTACT_INSUFFICIENT",
                    severity="warn",
                    pass_=cap >= out_bytes,
                    message="Contact window sufficient for downlink artifact"
                    if cap >= out_bytes
                    else "Insufficient contact time to downlink output artifact",
                    evidence={"output_bytes": out_bytes, "downlink_bytes_capacity": cap},
                )
            )

        raw_bytes = downlink.get("raw_bytes", 0)
        if raw_bytes > 0:
            results.extend(_downlink_tradeoff(downlink))

    return results


def _post_sim_checks(sim: SimulationResult, platform: Platform, workload: Workload) -> list[DoctorResult]:
    results: list[DoctorResult] = []
    t_max = platform.gpu_t_max_c

    results.append(
        DoctorResult(
            id="THERMAL_OVERRUN",
            severity="error",
            pass_=sim.peak_temp_c <= t_max,
            message="Peak temperature within limit"
            if sim.peak_temp_c <= t_max
            else f"Peak {sim.peak_temp_c:.1f}°C exceeded limit {t_max}°C",
            evidence={"peak_celsius": sim.peak_temp_c, "limit_celsius": t_max},
        )
    )

    results.append(
        DoctorResult(
            id="POWER_CAP_THROTTLE",
            severity="warn",
            pass_=sim.throttle_fraction <= 0.05,
            message="Power throttling within acceptable bounds"
            if sim.throttle_fraction <= 0.05
            else f"GPU throttled {sim.throttle_fraction:.1%} of active steps",
            evidence={"throttle_fraction": sim.throttle_fraction},
        )
    )

    results.append(
        DoctorResult(
            id="BATTERY_DEPLETED",
            severity="error",
            pass_=sim.min_battery_soc >= 0.05,
            message="Battery state of charge remained above 5%"
            if sim.min_battery_soc >= 0.05
            else f"Battery dropped to {sim.min_battery_soc:.1%} SoC during compute",
            evidence={"min_battery_soc": sim.min_battery_soc},
        )
    )

    results.append(
        DoctorResult(
            id="JOB_INCOMPLETE",
            severity="error",
            pass_=sim.job_complete,
            message="Workload completed within simulation window"
            if sim.job_complete
            else "Workload did not finish before simulation ended",
            evidence={"flops_achieved": sim.flops_achieved, "flops_budget": sim.flops_budget},
        )
    )

    results.append(
        DoctorResult(
            id="MFU_DERATE_HIGH",
            severity="warn",
            pass_=not (sim.throttle_fraction > 0.05 and sim.effective_mfu < 0.15),
            message="Effective MFU acceptable"
            if not (sim.throttle_fraction > 0.05 and sim.effective_mfu < 0.15)
            else f"Effective MFU {sim.effective_mfu:.3f} below 0.15 after throttling",
            evidence={
                "effective_mfu": sim.effective_mfu,
                "throttle_fraction": sim.throttle_fraction,
            },
        )
    )

    out_bytes = workload.downlink_output_bytes()
    if out_bytes > 0:
        results.append(
            DoctorResult(
                id="CONTACT_INSUFFICIENT",
                severity="warn",
                pass_=sim.downlink_bytes_capacity >= out_bytes,
                message="Contact window sufficient for downlink artifact"
                if sim.downlink_bytes_capacity >= out_bytes
                else "Insufficient contact time to downlink output artifact",
                evidence={
                    "output_bytes": out_bytes,
                    "downlink_bytes_capacity": sim.downlink_bytes_capacity,
                },
            )
        )

    if workload.raw_bytes > 0:
        downlink = {
            "t_down_raw_s": sim.t_down_raw_s,
            "t_proc_s": sim.t_proc_s,
            "t_down_proc_s": sim.t_down_proc_s,
            "raw_bytes": workload.raw_bytes,
            "output_bytes": out_bytes,
        }
        results.extend(_downlink_tradeoff(downlink))

    return results


def _downlink_tradeoff(downlink: dict) -> list[DoctorResult]:
    t_raw = downlink.get("t_down_raw_s", 0)
    t_proc = downlink.get("t_proc_s", 0)
    t_out = downlink.get("t_down_proc_s", 0)
    total_proc = t_proc + t_out

    if t_raw < total_proc:
        return [
            DoctorResult(
                id="DOWNLINK_RAW_FASTER",
                severity="info",
                pass_=True,
                message="Shipping raw data is faster than on-orbit processing for this profile",
                evidence={"t_down_raw_s": t_raw, "t_proc_plus_down_s": total_proc},
            )
        ]
    return [
        DoctorResult(
            id="PROCESS_ON_ORBIT",
            severity="info",
            pass_=True,
            message="On-orbit processing wins on time-to-insight vs shipping raw",
            evidence={"t_down_raw_s": t_raw, "t_proc_plus_down_s": total_proc},
        )
    ]


def _check_memory(platform: Platform, workload: Workload) -> DoctorResult:
    ok = workload.memory_bytes <= platform.gpu_vram_bytes
    return DoctorResult(
        id="MEMORY_EXCEEDS_VRAM",
        severity="error",
        pass_=ok,
        message="Workload fits in GPU HBM"
        if ok
        else f"Workload needs {workload.memory_bytes:.0e} B, platform has {platform.gpu_vram_bytes:.0e} B",
        evidence={
            "memory_bytes": workload.memory_bytes,
            "vram_bytes": platform.gpu_vram_bytes,
        },
    )


def doctor_status(results: list[DoctorResult]) -> str:
    if any(not r.pass_ and r.severity == "error" for r in results):
        return "fail"
    return "pass"


def doctor_exit_code(results: list[DoctorResult]) -> int:
    return 1 if any(not r.pass_ and r.severity == "error" for r in results) else 0


def _spec_from_manifest(manifest: dict, kind: str) -> dict:
    # Manifests store platform/workload names; specs may be embedded at run time
    return manifest.get(f"{kind}_spec", {})


def _platform_from_manifest(manifest: dict) -> Platform:
    from orbital_compute_workbench.profiles import load_platform

    return load_platform(manifest["platform"])


def _workload_from_manifest(manifest: dict) -> Workload:
    from orbital_compute_workbench.profiles import load_workload

    return load_workload(manifest["workload"])
