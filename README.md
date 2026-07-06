# Orbital Compute Workbench

Plan, simulate, and validate GPU workloads under orbital power, thermal, and downlink constraints.

Independent demo using **public Starcloud platform specs** and labeled assumptions. Not affiliated with Starcloud or NVIDIA.

## Install

```bash
pip install -e ".[dev]"
```

## CLI

```bash
orbital-compute plan   --workload nanogpt-tiny --platform starcloud-1
orbital-compute run    --plan out/plans/<plan-id>.json
orbital-compute doctor --receipt out/receipts/<run-id>/manifest.json
orbital-compute report --receipt out/receipts/<run-id>/manifest.json
```

Add `--json` to any command for machine-readable stdout.

## Workloads

| Profile | Description |
|---------|-------------|
| `nanogpt-tiny` | Karpathy nanoGPT-class tiny train (SC-1 milestone reference) |
| `inference-batch` | 7B forward-pass batch inference |
| `sar-compress` | SAR edge case: TB raw → GB insights before downlink |

## Platforms

| Profile | Public basis |
|---------|--------------|
| `starcloud-1` | 60 kg, H100, ~325 km LEO (Nov 2025) |
| `starcloud-2` | 8 kW, B200 (public roadmap) |

## Test

```bash
pytest -q
```

## Demo site

Static interactive demo: `site/` → [enaguthi.com/starcloud-workbench/site/](https://enaguthi.com/starcloud-workbench/site/)

## License

MIT
