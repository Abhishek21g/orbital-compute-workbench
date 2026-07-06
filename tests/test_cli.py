"""CLI integration tests."""

from __future__ import annotations

import json
from pathlib import Path

from click.testing import CliRunner

from orbital_compute_workbench.cli import main


def test_cli_plan_run_doctor_report(tmp_path: Path):
    runner = CliRunner()
    out = str(tmp_path)

    r = runner.invoke(main, ["plan", "--workload", "nanogpt-tiny", "--platform", "starcloud-1", "--out-dir", out, "--json"])
    assert r.exit_code == 0
    plan_data = json.loads(r.output)
    plan_path = plan_data["path"]

    r = runner.invoke(main, ["run", "--plan", plan_path, "--seed", "42", "--out-dir", out, "--json"])
    assert r.exit_code == 0
    run_data = json.loads(r.output)
    manifest_path = Path(run_data["receipt_dir"]) / "manifest.json"
    assert manifest_path.exists()

    r = runner.invoke(main, ["doctor", "--receipt", str(manifest_path), "--json"])
    assert r.exit_code == 0
    doc = json.loads(r.output)
    assert doc["status"] == "pass"

    r = runner.invoke(main, ["report", "--receipt", str(manifest_path), "--format", "md"])
    assert r.exit_code == 0
    assert "Energy baseline" in r.output
    assert "Downlink" in r.output


def test_cli_plan_json_fields(tmp_path: Path):
    runner = CliRunner()
    r = runner.invoke(
        main,
        ["plan", "--workload", "sar-compress", "--platform", "starcloud-2", "--out-dir", str(tmp_path), "--json"],
    )
    data = json.loads(r.output)
    assert data["platform"] == "starcloud-2"
    assert data["flops_budget"] > 0


def test_cli_report_json(tmp_path: Path):
    runner = CliRunner()
    out = str(tmp_path)
    runner.invoke(main, ["plan", "--workload", "nanogpt-tiny", "--platform", "starcloud-1", "--out-dir", out])
    plan_files = list((tmp_path / "plans").glob("*.json"))
    runner.invoke(main, ["run", "--plan", str(plan_files[0]), "--out-dir", out])
    manifest = list((tmp_path / "receipts").glob("*/manifest.json"))[0]
    r = runner.invoke(main, ["report", "--receipt", str(manifest), "--format", "json"])
    data = json.loads(r.output)
    assert "compute" in data
    assert "doctor" in data
