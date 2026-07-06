"""Markdown and JSON report generation."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def render_markdown(manifest: dict) -> str:
    compute = manifest.get("compute", {})
    thermal = manifest.get("thermal", {})
    power = manifest.get("power", {})
    downlink = manifest.get("downlink", {})
    baseline = manifest.get("baseline", {})
    doctor = manifest.get("doctor", [])

    lines = [
        "# Orbital Compute Receipt",
        "",
        f"**Run ID:** `{manifest.get('run_id')}`  ",
        f"**Platform:** {manifest.get('platform')}  ",
        f"**Workload:** {manifest.get('workload')}  ",
        f"**Status:** {manifest.get('status', 'unknown').upper()}",
        "",
        "## Compute",
        "",
        f"- FLOPs budget: {compute.get('flops_budget', 0):.3e}",
        f"- FLOPs achieved: {compute.get('flops_achieved', 0):.3e}",
        f"- Wall time: {compute.get('wall_seconds', 0):.1f} s",
        f"- Effective MFU: {compute.get('effective_mfu', 0):.3f}",
        f"- Job complete: {compute.get('job_complete', False)}",
        "",
        "## Thermal",
        "",
        f"- Peak: {thermal.get('peak_celsius', 0):.1f} °C",
        f"- Steady-state estimate: {thermal.get('steady_state_celsius', 0):.1f} °C",
        f"- Limit: {thermal.get('limit_celsius', 0):.1f} °C",
        "",
        "## Power",
        "",
        f"- Throttle fraction: {power.get('throttle_fraction', 0):.2%}",
        f"- Min battery SoC: {power.get('min_battery_soc', 0):.2%}",
        "",
        "## Downlink",
        "",
        f"- Raw bytes: {downlink.get('raw_bytes', 0):.3e}",
        f"- Output bytes: {downlink.get('output_bytes', 0):.3e}",
        f"- Bytes saved (on-orbit processing): {downlink.get('bytes_saved', 0):.3e}",
        f"- Recommendation: `{downlink.get('recommendation', 'none')}`",
        f"- t_down_raw: {downlink.get('t_down_raw_s', 0):.1f} s",
        f"- t_proc + t_down_proc: {downlink.get('t_proc_s', 0) + downlink.get('t_down_proc_s', 0):.1f} s",
        "",
        "## Energy baseline (terrestrial)",
        "",
        f"- Energy: {baseline.get('terrestrial_kwh', 0):.4f} kWh",
        f"- Cost @ ${baseline.get('cost_per_kwh_usd', 0.12)}/kWh: ${baseline.get('terrestrial_cost_usd', 0):.4f}",
        f"- Orbital marginal energy: {baseline.get('orbital_marginal_kwh', 0)} kWh (solar)",
        "",
        "## Doctor",
        "",
    ]

    for rule in doctor:
        icon = "PASS" if rule.get("pass") else "FAIL"
        lines.append(f"- **{rule.get('id')}** [{icon}] ({rule.get('severity')}): {rule.get('message')}")

    assumptions = manifest.get("assumptions", [])
    if assumptions:
        lines.extend(["", "## Labeled assumptions", ""])
        for a in assumptions:
            lines.append(f"- `{a}`")

    lines.extend(
        [
            "",
            "---",
            "*Independent demo using public specs and labeled assumptions. Not affiliated with Starcloud or NVIDIA.*",
            "",
        ]
    )
    return "\n".join(lines)


def write_report_files(manifest: dict, receipt_dir: Path) -> dict[str, Path]:
    receipt_dir.mkdir(parents=True, exist_ok=True)
    summary = {
        "run_id": manifest["run_id"],
        "status": manifest["status"],
        "platform": manifest["platform"],
        "workload": manifest["workload"],
        "compute": manifest["compute"],
        "thermal": manifest["thermal"],
        "power": manifest["power"],
        "downlink": manifest["downlink"],
        "baseline": manifest["baseline"],
        "doctor": manifest["doctor"],
    }

    manifest_path = receipt_dir / "manifest.json"
    summary_path = receipt_dir / "summary.json"
    report_path = receipt_dir / "report.md"

    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    summary_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    report_path.write_text(render_markdown(manifest), encoding="utf-8")

    return {
        "manifest": manifest_path,
        "summary": summary_path,
        "report": report_path,
    }


def timeline_to_csv(manifest: dict, path: Path) -> None:
    timeline = manifest.get("timeline", [])
    if not timeline:
        return
    headers = [
        "t_s",
        "solar_w",
        "load_w",
        "gpu_w",
        "battery_soc",
        "temp_c",
        "utilization",
        "utilization_actual",
        "flops_delta",
        "flops_total",
        "in_contact",
        "in_eclipse",
    ]
    rows = [",".join(headers)]
    for step in timeline:
        rows.append(
            ",".join(
                str(step[h]) for h in headers
            )
        )
    path.write_text("\n".join(rows) + "\n", encoding="utf-8")


def manifest_for_json_output(manifest: dict) -> dict[str, Any]:
    return manifest
