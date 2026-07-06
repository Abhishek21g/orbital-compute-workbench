"""CLI entry point: plan, run, doctor, report."""

from __future__ import annotations

import json
import sys
from dataclasses import asdict
from pathlib import Path

import click

from orbital_compute_workbench.doctor import doctor_exit_code, doctor_status, run_doctor
from orbital_compute_workbench.models import Plan
from orbital_compute_workbench.profiles import create_plan, list_platforms, list_workloads
from orbital_compute_workbench.report import render_markdown, timeline_to_csv, write_report_files
from orbital_compute_workbench.simulator import simulate


def _load_plan(path: Path) -> Plan:
    data = json.loads(path.read_text(encoding="utf-8"))
    return Plan(**data)


def _load_manifest(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _emit(data: dict | list | str, as_json: bool) -> None:
    if as_json:
        if isinstance(data, str):
            click.echo(data)
        else:
            click.echo(json.dumps(data, indent=2))
    elif isinstance(data, dict):
        for key, val in data.items():
            click.echo(f"{key}: {val}")
    else:
        click.echo(data)


@click.group()
def main() -> None:
    """Orbital Compute Workbench — plan GPU workloads under orbital constraints."""


@main.command()
@click.option("--workload", required=True, type=click.Choice(list_workloads()))
@click.option("--platform", required=True, type=click.Choice(list_platforms()))
@click.option("--out-dir", default="out", show_default=True, type=click.Path())
@click.option("--json", "as_json", is_flag=True, help="Emit JSON to stdout")
def plan(workload: str, platform: str, out_dir: str, as_json: bool) -> None:
    """Bind workload to platform profile and write plan JSON."""
    plan_obj = create_plan(platform, workload)
    plans_dir = Path(out_dir) / "plans"
    plans_dir.mkdir(parents=True, exist_ok=True)
    plan_path = plans_dir / f"{plan_obj.plan_id}.json"
    plan_path.write_text(json.dumps(plan_obj.to_dict(), indent=2), encoding="utf-8")

    output = {
        "plan_id": plan_obj.plan_id,
        "platform": platform,
        "workload": workload,
        "flops_budget": plan_obj.flops_budget,
        "theoretical_wall_s": round(plan_obj.theoretical_wall_s, 2),
        "path": str(plan_path),
    }
    _emit(output, as_json)
    if not as_json:
        click.echo(f"Wrote {plan_path}")


@main.command()
@click.option("--plan", "plan_path", required=True, type=click.Path(exists=True))
@click.option("--seed", default=42, show_default=True, type=int)
@click.option("--out-dir", default="out", show_default=True, type=click.Path())
@click.option("--json", "as_json", is_flag=True)
def run(plan_path: str, seed: int, out_dir: str, as_json: bool) -> None:
    """Simulate orbital execution timeline and write receipt artifacts."""
    plan_obj = _load_plan(Path(plan_path))
    sim = simulate(plan_obj, seed=seed)
    manifest = sim.to_manifest()
    manifest["platform_spec"] = plan_obj.platform_spec
    manifest["workload_spec"] = plan_obj.workload_spec

    doctor_results = run_doctor(manifest, sim=sim)
    manifest["doctor"] = [r.to_dict() for r in doctor_results]
    manifest["status"] = doctor_status(doctor_results)
    manifest["timeline"] = [asdict(step) for step in sim.timeline]

    receipt_dir = Path(out_dir) / "receipts" / sim.run_id
    paths = write_report_files(manifest, receipt_dir)
    timeline_to_csv(manifest, receipt_dir / "timeline.csv")

    output = {
        "run_id": sim.run_id,
        "status": manifest["status"],
        "wall_seconds": sim.wall_seconds,
        "receipt_dir": str(receipt_dir),
        "manifest": str(paths["manifest"]),
    }
    _emit(output, as_json)
    if not as_json:
        click.echo(f"Wrote receipt to {receipt_dir}")


@main.command()
@click.option("--receipt", "receipt_path", required=True, type=click.Path(exists=True))
@click.option("--json", "as_json", is_flag=True)
def doctor(receipt_path: str, as_json: bool) -> None:
    """Evaluate doctor rules on an existing receipt manifest."""
    manifest = _load_manifest(Path(receipt_path))
    results = run_doctor(manifest)
    manifest["doctor"] = [r.to_dict() for r in results]
    manifest["status"] = doctor_status(results)
    Path(receipt_path).write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    output = {
        "status": manifest["status"],
        "doctor": manifest["doctor"],
        "exit_code": doctor_exit_code(results),
    }
    _emit(output, as_json)
    if not as_json:
        for rule in results:
            mark = "PASS" if rule.pass_ else "FAIL"
            click.echo(f"[{mark}] {rule.id}: {rule.message}")
    sys.exit(doctor_exit_code(results))


@main.command()
@click.option("--receipt", "receipt_path", required=True, type=click.Path(exists=True))
@click.option("--format", "fmt", default="md", type=click.Choice(["md", "json"]))
@click.option("--out", "out_path", default=None, type=click.Path())
def report(receipt_path: str, fmt: str, out_path: str | None) -> None:
    """Generate report from receipt manifest."""
    manifest = _load_manifest(Path(receipt_path))
    if fmt == "json":
        content = json.dumps(manifest, indent=2)
    else:
        content = render_markdown(manifest)

    if out_path:
        Path(out_path).write_text(content, encoding="utf-8")
        click.echo(f"Wrote {out_path}")
    else:
        click.echo(content)


if __name__ == "__main__":
    main()
