"""Data models for orbital compute workbench."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass
class Platform:
    name: str
    description: str
    gpu_model: str
    gpu_count: int
    gpu_peak_flops: float
    gpu_peak_w: float
    gpu_idle_w: float
    gpu_vram_gb: float
    gpu_t_max_c: float
    bus_w: float
    radiator_area_m2: float
    radiator_epsilon: float
    t_sink_k: float
    thermal_capacitance_j_per_k: float
    solar_array_peak_w: float
    panel_efficiency: float
    battery_wh: float
    orbital_period_s: float
    eclipse_fraction: float
    contact_window_s: float
    downlink_bps: float
    assumptions: list[str] = field(default_factory=list)

    @property
    def gpu_vram_bytes(self) -> float:
        return self.gpu_vram_gb * 1e9

    @property
    def gpu_t_max_k(self) -> float:
        return self.gpu_t_max_c + 273.15

    @property
    def battery_j(self) -> float:
        return self.battery_wh * 3600.0


@dataclass
class Workload:
    name: str
    kind: str
    description: str
    mfu: float
    memory_bytes: float
    raw_bytes: float = 0
    output_bytes: float = 0
    n_params: float = 0
    n_tokens: float = 0
    tokens_total: float = 0
    flops_per_byte: float = 0
    checkpoint_bytes: float = 0

    def flops_budget(self) -> float:
        if self.kind == "train":
            return 6.0 * self.n_params * self.n_tokens
        if self.kind == "infer":
            return 2.0 * self.n_params * self.tokens_total
        if self.kind == "sar":
            return self.flops_per_byte * self.raw_bytes
        raise ValueError(f"unknown workload kind: {self.kind}")

    def downlink_output_bytes(self) -> float:
        if self.output_bytes > 0:
            return self.output_bytes
        if self.checkpoint_bytes > 0:
            return self.checkpoint_bytes
        return 0.0


@dataclass
class Plan:
    plan_id: str
    platform: str
    workload: str
    platform_spec: dict[str, Any]
    workload_spec: dict[str, Any]
    flops_budget: float
    theoretical_wall_s: float
    assumptions: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class TimelineStep:
    t_s: float
    solar_w: float
    load_w: float
    gpu_w: float
    battery_soc: float
    temp_c: float
    utilization: float
    utilization_actual: float
    flops_delta: float
    flops_total: float
    in_contact: bool
    in_eclipse: bool


@dataclass
class SimulationResult:
    run_id: str
    seed: int
    plan: Plan
    flops_budget: float
    flops_achieved: float
    wall_seconds: float
    effective_mfu: float
    peak_temp_c: float
    steady_state_temp_c: float
    throttle_fraction: float
    min_battery_soc: float
    contact_seconds: float
    downlink_bytes_capacity: float
    t_down_raw_s: float
    t_down_proc_s: float
    t_proc_s: float
    bytes_saved: float
    terrestrial_kwh: float
    terrestrial_cost_usd: float
    job_complete: bool
    timeline: list[TimelineStep] = field(default_factory=list)

    def to_manifest(self) -> dict[str, Any]:
        platform = self.plan.platform
        workload = self.plan.workload
        recommendation = "none"
        if self.plan.workload_spec.get("raw_bytes", 0) > 0:
            total_proc = self.t_proc_s + self.t_down_proc_s
            if self.t_down_raw_s < total_proc:
                recommendation = "ship_raw"
            else:
                recommendation = "process_on_orbit"

        return {
            "run_id": self.run_id,
            "seed": self.seed,
            "platform": platform,
            "workload": workload,
            "plan_id": self.plan.plan_id,
            "status": "pending",
            "compute": {
                "flops_budget": self.flops_budget,
                "flops_achieved": self.flops_achieved,
                "wall_seconds": self.wall_seconds,
                "effective_mfu": self.effective_mfu,
                "job_complete": self.job_complete,
            },
            "thermal": {
                "peak_celsius": round(self.peak_temp_c, 2),
                "limit_celsius": self.plan.platform_spec.get("gpu_t_max_c"),
                "steady_state_celsius": round(self.steady_state_temp_c, 2),
            },
            "power": {
                "throttle_fraction": round(self.throttle_fraction, 4),
                "min_battery_soc": round(self.min_battery_soc, 4),
            },
            "downlink": {
                "raw_bytes": self.plan.workload_spec.get("raw_bytes", 0),
                "output_bytes": self.plan.workload_spec.get("output_bytes", 0)
                or self.plan.workload_spec.get("checkpoint_bytes", 0),
                "bytes_saved": self.bytes_saved,
                "t_down_raw_s": round(self.t_down_raw_s, 2),
                "t_down_proc_s": round(self.t_down_proc_s, 2),
                "t_proc_s": round(self.t_proc_s, 2),
                "recommendation": recommendation,
                "contact_seconds": round(self.contact_seconds, 2),
                "downlink_bytes_capacity": self.downlink_bytes_capacity,
            },
            "baseline": {
                "terrestrial_kwh": round(self.terrestrial_kwh, 6),
                "terrestrial_cost_usd": round(self.terrestrial_cost_usd, 6),
                "orbital_marginal_kwh": 0.0,
                "cost_per_kwh_usd": 0.12,
            },
            "assumptions": self.plan.assumptions,
            "doctor": [],
        }


@dataclass
class DoctorResult:
    id: str
    severity: str
    pass_: bool
    message: str
    evidence: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "severity": self.severity,
            "pass": self.pass_,
            "message": self.message,
            "evidence": self.evidence,
        }
