"""Load platform and workload YAML profiles."""

from __future__ import annotations

import hashlib
import uuid
from pathlib import Path

import yaml

from orbital_compute_workbench.models import Plan, Platform, Workload

PACKAGE_ROOT = Path(__file__).resolve().parent.parent
PROFILES_ROOT = PACKAGE_ROOT / "profiles"


_FLOAT_KEYS = {
    "gpu_peak_flops",
    "gpu_peak_w",
    "gpu_idle_w",
    "gpu_vram_gb",
    "gpu_t_max_c",
    "bus_w",
    "radiator_area_m2",
    "radiator_epsilon",
    "t_sink_k",
    "thermal_capacitance_j_per_k",
    "solar_array_peak_w",
    "panel_efficiency",
    "battery_wh",
    "orbital_period_s",
    "eclipse_fraction",
    "contact_window_s",
    "downlink_bps",
    "mfu",
    "memory_bytes",
    "raw_bytes",
    "output_bytes",
    "n_params",
    "n_tokens",
    "tokens_total",
    "flops_per_byte",
    "checkpoint_bytes",
}
_INT_KEYS = {"gpu_count"}


def _coerce_value(key: str, value):
    if value is None:
        return value
    if key in _INT_KEYS:
        return int(value)
    if key in _FLOAT_KEYS:
        return float(value)
    return value


def _coerce_dict(data: dict) -> dict:
    return {k: _coerce_value(k, v) for k, v in data.items()}


def _load_yaml(path: Path) -> dict:
    with path.open(encoding="utf-8") as fh:
        data = yaml.safe_load(fh)
    return _coerce_dict(data)


def list_platforms() -> list[str]:
    return sorted(p.stem for p in (PROFILES_ROOT / "platforms").glob("*.yaml"))


def list_workloads() -> list[str]:
    return sorted(p.stem for p in (PROFILES_ROOT / "workloads").glob("*.yaml"))


def load_platform(name: str) -> Platform:
    path = PROFILES_ROOT / "platforms" / f"{name}.yaml"
    if not path.exists():
        raise FileNotFoundError(f"platform profile not found: {name}")
    data = _load_yaml(path)
    return Platform(**data)


def load_workload(name: str) -> Workload:
    path = PROFILES_ROOT / "workloads" / f"{name}.yaml"
    if not path.exists():
        raise FileNotFoundError(f"workload profile not found: {name}")
    data = _load_yaml(path)
    return Workload(**data)


def make_plan_id(platform: str, workload: str) -> str:
    digest = hashlib.sha256(f"{platform}:{workload}".encode()).hexdigest()[:12]
    return f"plan-{digest}"


def make_run_id(plan_id: str, seed: int) -> str:
    digest = hashlib.sha256(f"{plan_id}:{seed}".encode()).hexdigest()[:12]
    return f"run-{digest}"


def create_plan(platform_name: str, workload_name: str) -> Plan:
    platform = load_platform(platform_name)
    workload = load_workload(workload_name)
    flops = workload.flops_budget()
    peak_flops = platform.gpu_peak_flops
    theoretical_wall = flops / (workload.mfu * peak_flops) if peak_flops > 0 else 0.0
    assumptions = list(dict.fromkeys(platform.assumptions + ["mfu_derating", "terrestrial_cost_per_kwh"]))
    return Plan(
        plan_id=make_plan_id(platform_name, workload_name),
        platform=platform_name,
        workload=workload_name,
        platform_spec=_load_yaml(PROFILES_ROOT / "platforms" / f"{platform_name}.yaml"),
        workload_spec=_load_yaml(PROFILES_ROOT / "workloads" / f"{workload_name}.yaml"),
        flops_budget=flops,
        theoretical_wall_s=theoretical_wall,
        assumptions=assumptions,
    )


def new_uuid() -> str:
    return str(uuid.uuid4())
