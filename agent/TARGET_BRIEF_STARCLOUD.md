# Target Brief: Starcloud — Orbital Compute Workbench

**Phase:** 2 complete (MVP shipped locally)  
**Status:** Ready for Phase 3 (publish + deploy)  
**Workspace:** `~/starcloud`  
**Product track only:** no upstream PR (no public engineering GitHub)

---

## Snapshot

| Field | Value |
|-------|-------|
| Company | [Starcloud](https://www.starcloud.com) (Redmond, WA) |
| Founded | Jan 2024 (YC; formerly Lumen Orbit) |
| Thesis | Orbital AI data centers — continuous solar, radiative cooling, bypass terrestrial power/permitting |
| Near-term market | Edge compute for other spacecraft (SAR, imaging) before downlink |
| Public milestones | Starcloud-1 (Nov 2025): first H100 in orbit, nanoGPT train/infer in space; Starcloud-2 (~2026): 8 kW + B200 |
| Long-term vision | 88,000 × 3-ton × 200 kW satellites → ~20 GW orbital compute (Starship-dependent) |
| Partnership claim | **None.** This workbench is an independent artifact; do not imply Starcloud or NVIDIA endorsement |

---

## What Starcloud Is Solving (from public sources)

Starcloud's published story centers on three bottlenecks for terrestrial AI infrastructure:

1. **Power** — grid interconnection and PPA delays; orbit offers continuous solar (in sun-sync LEO).
2. **Cooling** — vacuum radiative rejection instead of water/air chillers; thermal engineering is the binding constraint at scale.
3. **Data gravity** — Earth-observation and SAR satellites generate TB-scale raw data; processing on-orbit before downlink is 100–1000× higher $/GPU-hour value than bulk cloud training (per CEO interview).

Starcloud-1 validated that commercial GPU silicon (H100) can train and run inference in LEO. Starcloud-2 is the step-function proof for deployable radiators, higher power budget, and commercial edge workloads (B200, AWS Outposts-class hardware per secondary coverage).

**Native problem for this workbench:** Given a GPU workload and a published platform profile, can the job complete within orbital **power**, **thermal**, **solar/eclipse**, and **contact-window** constraints — and is on-orbit processing cheaper than shipping raw bytes home?

---

## Product Thesis — Orbital Compute Workbench

A Tinker Workbench–quality lab assistant (not a landing page):

| Command | Purpose |
|---------|---------|
| `plan` | Bind workload spec (model, batch, memory, FLOPs) to platform profile (`starcloud-1`, `starcloud-2`) |
| `run` | Deterministic simulated timeline: solar generation, battery SoC, GPU power, junction temperature, compute progress |
| `doctor` | Flag constraint violations and tradeoff recommendations |
| `report` | Emit receipt JSON + Markdown: pass/fail, energy $ vs terrestrial baseline, downlink bytes saved |

**Gold-standard bar** (from `PRODUCT_ARTIFACT_PROMPTS.md`): CLI with `--json`, mock/demo mode (no credentials), `out/receipts/<run-id>/` artifact trail, 20+ pytest on doctor rules, polished static site at `enaguthi.com/starcloud-workbench/site/`.

---

## Public Platform Facts → Simulator Parameters

All numbers below are **published or derived from published order-of-magnitude**. Anything not directly stated is labeled `ASSUMPTION` and overridable in YAML.

### Starcloud-1 (`starcloud-1`)

| Parameter | Value | Source / note |
|-----------|-------|---------------|
| Mass | 60 kg | [space.skyrocket.de](https://space.skyrocket.de/doc_sdat/starcloud-1.htm), SpaceNews |
| Bus | Corvus-Micro (Astro Digital) | space.skyrocket.de |
| Orbit | ~325 km LEO | space.skyrocket.de |
| Lifetime | ~11 months | space.skyrocket.de |
| GPU | NVIDIA H100, 80 GB HBM3 | Starcloud site, secondary coverage |
| GPU peak tensor FP16 | 989 TFLOPS | NVIDIA public H100 spec (terrestrial nameplate) |
| GPU power (orbit) | **500 W** | `ASSUMPTION` — reduced from 700 W TDP; aligns with thermal commentary in secondary analysis |
| Spacecraft bus + comm overhead | **150 W** | `ASSUMPTION` |
| Total peak load | **650 W** | derived |
| Radiator area | **1.2 m²** | `ASSUMPTION` — mid-range of 1–2 m² cited for ~500 W dissipation |
| Radiator ε | 0.85 | `ASSUMPTION` — typical optical solar reflector / radiator coating |
| Solar array peak | **800 W** | `ASSUMPTION` — sized slightly above peak load for margin |
| Battery capacity | **400 Wh** | `ASSUMPTION` — ~37 min at full load without solar |
| Orbital period | 90.6 min | standard for 325 km |
| Eclipse fraction | 0.35 | `ASSUMPTION` — typical LEO at this altitude |
| Contact window / orbit | 8 min | `ASSUMPTION` — single ground pass, X-band class |
| Downlink rate (avg during pass) | 150 Mbps | `ASSUMPTION` — conservative X-band; optical would be higher |

### Starcloud-2 (`starcloud-2`)

| Parameter | Value | Source / note |
|-----------|-------|---------------|
| Total spacecraft power | 8 kW | [SpaceNews interview](https://spacenews.com/starclouds-path-to-88000-computing-satellites/) |
| GPU | NVIDIA Blackwell B200 | SpaceNews, Futurum, secondary coverage |
| GPU count | **2** | `ASSUMPTION` — "multiple Blackwell" not enumerated publicly |
| GPU peak tensor FP8 | **2.25 PFLOPS** per B200 | NVIDIA public B200 spec (nameplate) |
| GPU power each | **1000 W** | `ASSUMPTION` — B200 TDP class ~1000 W terrestrial |
| Non-GPU load (AWS blade, ASICs, bus) | **2000 W** | `ASSUMPTION` |
| Radiator area | **12 m²** | `ASSUMPTION` — scales with 8 kW; tests deployable radiator milestone |
| Solar array peak | **10 kW** | `ASSUMPTION` — ~25% margin over peak |
| Battery capacity | **5 kWh** | `ASSUMPTION` |
| Eclipse fraction | 0.35 | same orbit class assumption |
| Contact window / orbit | 12 min | `ASSUMPTION` — larger aperture / optical |
| Downlink rate | 1 Gbps | `ASSUMPTION` — optical-class near-term |

### Future reference only (not MVP simulator default)

| Parameter | Value | Source |
|-----------|-------|--------|
| Constellation size | 88,000 | SpaceNews |
| Unit mass | 3,000 kg | SpaceNews |
| Unit power | 200 kW | SpaceNews |
| Fleet compute | ~20 GW | SpaceNews |

---

## Workload Profiles (bundled YAML)

### 1. `nanogpt-tiny` (Karpathy milestone reference)

Simulates the **class** of job Starcloud-1 publicized — tiny GPT train, not a claim of reproducing their exact run.

| Field | Default | Note |
|-------|---------|------|
| `n_params` | 1.3e6 | nanoGPT "baby Shakespeare" scale (~3 min on MacBook) |
| `n_tokens` | 3.2e5 | ~10 epochs over tiny corpus |
| `precision` | bf16 | |
| `mfu` | 0.25 | `ASSUMPTION` — conservative vs ~0.37 A100 BF16 cited in nanoGPT docs; space derating |
| `memory_bytes` | `16 * n_params` | nanoGPT training rule of thumb |
| `checkpoint_bytes` | `4 * n_params` | optional downlink artifact |

**Compute budget:**

\[
C = 6 \cdot N \cdot D \quad \text{(FLOPs)}
\]

where \(N\) = trainable parameters, \(D\) = training tokens (Chinchilla / nanoGPT convention).

**Wall time (continuous full-GPU):**

\[
t_{\text{compute}} = \frac{C}{\text{MFU} \cdot F_{\text{peak}}}
\]

### 2. `inference-batch`

| Field | Default | Note |
|-------|---------|------|
| `batch_size` | 32 | |
| `seq_len` | 2048 | |
| `n_layers` | 32 | LLM-class |
| `n_params` | 7e9 | 7B class |
| `tokens_total` | 65536 | |
| `mfu` | 0.35 | inference often higher util than train |

\[
C_{\text{infer}} \approx 2 \cdot N \cdot D_{\text{tokens}}
\]

(forward-only; factor 2 from standard inference FLOP estimate)

### 3. `sar-compress` (edge near-term market)

Synthetic SAR pipeline — TB raw → GB insights.

| Field | Default | Note |
|-------|---------|------|
| `raw_bytes` | 1.2e12 | 1.2 TB scene |
| `output_bytes` | 8e9 | 8 GB detections / chips |
| `flops_per_byte` | 50 | `ASSUMPTION` — CNN+CFAR-ish order of magnitude |
| `compression_ratio` | `raw / output` | doctor compares downlink times |

\[
C_{\text{sar}} = \text{flops\_per\_byte} \cdot \text{raw\_bytes}
\]

---

## Simulator Design

**Principles:**

- Deterministic, seeded (`seed=42` default).
- No propagator / SGP4 — bounded cyclic sun/eclipse model.
- Fixed time step \(\Delta t\) (default 60 s).
- All state scalar per timestep (no spatial thermal mesh in v0.1).

### Time index

\[
t_k = k \cdot \Delta t, \quad k = 0 \ldots K-1, \quad K = \lceil t_{\text{sim}} / \Delta t \rceil
\]

Default \(t_{\text{sim}}\) = max(2 orbits, workload wall-time × 1.2).

### 1. Sun / eclipse envelope

Orbital phase:

\[
\phi(t) = \frac{2\pi \cdot (t \bmod T_{\text{orb}})}{T_{\text{orb}}}
\]

Sun-visible fraction (rectangular eclipse model):

\[
s(t) =
\begin{cases}
1 & \phi(t) < 2\pi(1 - f_{\text{eclipse}}) \\
0 & \text{otherwise}
\end{cases}
\]

where \(f_{\text{eclipse}}\) = eclipse fraction (default 0.35).

Optional sun angle attenuation (simplified):

\[
\eta_{\text{sun}}(t) = s(t) \cdot \max\left(0,\; \cos\left(\phi(t) - \phi_0\right)\right)
\]

\(\phi_0\) = array boresight offset (default 0 for sun-sync).

### 2. Solar generation

\[
P_{\text{solar}}(t) = P_{\text{array,peak}} \cdot \eta_{\text{sun}}(t) \cdot \eta_{\text{panel}}
\]

\(\eta_{\text{panel}}\) default 0.30 (end-to-end array efficiency, `ASSUMPTION`).

### 3. Battery state of charge

Energy in joules, capacity \(E_{\text{batt,max}} = \text{Wh} \times 3600\).

\[
E_{\text{batt}}(t+\Delta t) = \mathrm{clip}\Big(
  E_{\text{batt}}(t) + \big(P_{\text{solar}}(t) - P_{\text{load}}(t)\big)\cdot\Delta t,\;
  0,\; E_{\text{batt,max}}
\Big)
\]

Initial \(E_{\text{batt}}(0) = 0.8 \cdot E_{\text{batt,max}}\).

**Available power for compute:**

\[
P_{\text{avail}}(t) = P_{\text{solar}}(t) + \frac{E_{\text{batt}}(t)}{\Delta t} - P_{\text{bus}}
\]

where \(P_{\text{bus}}\) = non-GPU housekeeping draw.

### 4. GPU load model

Workload requests utilization \(u \in [0,1]\) (1.0 during active compute).

\[
P_{\text{gpu}}(t) = P_{\text{gpu,idle}} + u(t)\cdot\big(P_{\text{gpu,peak}} - P_{\text{gpu,idle}}\big)
\]

\[
P_{\text{load}}(t) = P_{\text{bus}} + P_{\text{gpu}}(t)
\]

**Power cap enforcement:** if \(P_{\text{load}}(t) > P_{\text{avail}}(t)\), throttle:

\[
u_{\text{actual}}(t) = u(t) \cdot \min\left(1,\; \frac{P_{\text{avail}}(t) - P_{\text{bus}}}{P_{\text{gpu,peak}} - P_{\text{gpu,idle}}}\right)
\]

Progress accumulates:

\[
\Delta C_k = \text{MFU} \cdot F_{\text{peak}} \cdot u_{\text{actual}}(t_k) \cdot \Delta t
\]

Job completes when \(\sum_k \Delta C_k \geq C\).

### 5. Thermal model (lumped junction)

Stefan–Boltzmann radiative rejection to deep space:

\[
P_{\text{rad}}(T) = \varepsilon \cdot \sigma \cdot A_{\text{rad}} \cdot \left(T^4 - T_{\text{sink}}^4\right)
\]

- \(\sigma = 5.67\times10^{-8}\,\mathrm{W\,m^{-2}K^{-4}}\)
- \(T_{\text{sink}} = 200\,\mathrm{K}\) default (`ASSUMPTION` — effective space sink)
- \(T\) = GPU junction / cold-plate temperature (K)

Thermal capacitance \(C_{\text{th}}\) (default 500 J/K, `ASSUMPTION`):

\[
T(t+\Delta t) = T(t) + \frac{P_{\text{gpu}}(t) - P_{\text{rad}}(T(t))}{C_{\text{th}}} \cdot \Delta t
\]

**Steady-state ceiling** (for doctor pre-check):

\[
T_{\text{ss}} = \left(\frac{P_{\text{gpu,peak}}}{\varepsilon \sigma A_{\text{rad}}} + T_{\text{sink}}^4\right)^{1/4}
\]

Platform `T_gpu_max` defaults: H100 95 °C (368 K), B200 90 °C (363 K) — terrestrial spec used as soft limit.

### 6. Ground contact / downlink

Contact indicator \(c(t) \in \{0,1\}\): 1 during pass windows spaced every \(T_{\text{orb}}\).

\[
W_{\text{contact}} = \sum_k c(t_k)\cdot\Delta t
\]

Bytes transmissible during simulation:

\[
B_{\text{down}} = \frac{R_{\text{down}} \cdot W_{\text{contact}}}{8}
\]

**Downlink time for raw data** (if no on-orbit processing):

\[
t_{\text{down,raw}} = \frac{S_{\text{raw}}}{R_{\text{down}}} \cdot \frac{1}{f_{\text{pass}}}
\]

where \(f_{\text{pass}} = W_{\text{contact}} / t_{\text{sim}}\) is pass duty cycle over sim window.

**On-orbit processing time:**

\[
t_{\text{proc}} = t_{\text{compute}} \quad \text{(from §4 progress integration)}
\]

**Downlink time for processed output:**

\[
t_{\text{down,proc}} = \frac{S_{\text{out}}}{R_{\text{down}}} \cdot \frac{1}{f_{\text{pass}}}
\]

**Bytes saved:**

\[
\Delta B = S_{\text{raw}} - S_{\text{out}}
\]

**Latency tradeoff metric:**

\[
\Delta t_{\text{delivery}} = t_{\text{proc}} + t_{\text{down,proc}} - t_{\text{down,raw}}
\]

Negative \(\Delta t_{\text{delivery}}\) ⇒ on-orbit wins on time-to-insight.

### 7. Terrestrial baseline (report only)

For energy cost comparison — not a claim of orbital $/GPU-hour parity (that's Starship-era).

\[
E_{\text{terra}} = P_{\text{gpu,peak}} \cdot t_{\text{compute}} / 3600 \quad \text{(Wh)}
\]

\[
\text{Cost}_{\text{terra}} = E_{\text{terra}} \cdot c_{\text{kWh}}
\]

Default \(c_{\text{kWh}} = 0.12\) USD (`ASSUMPTION` — US hyperscaler blended rate).

**Orbital marginal energy cost** in v0.1: \(c_{\text{orbit}} = 0\) USD/kWh (solar), with fixed **platform amortization** optional field:

\[
\text{Cost}_{\text{orbit,amort}} = \frac{C_{\text{platform}}}{L_{\text{life}}} \cdot \frac{t_{\text{compute}}}{8760}
\]

\(C_{\text{platform}}\) not published — leave `null` in receipt unless user supplies `--platform-cost-usd`.

**Reported savings:**

\[
\text{Energy savings} = E_{\text{terra}} \quad \text{(kWh equivalent, since orbit marginal ≈ 0)}
\]

\[
\text{Downlink savings} = \Delta B
\]

---

## Doctor Rules (v0.1)

Each rule returns `{id, severity, pass, message, evidence}`.

| ID | Severity | Trigger |
|----|----------|---------|
| `THERMAL_OVERRUN` | error | \(\exists k: T(t_k) > T_{\text{gpu,max}}\) |
| `THERMAL_STEADY_EXCEEDS` | warn | \(T_{\text{ss}} > T_{\text{gpu,max}}\) at planned \(P_{\text{gpu,peak}}\) |
| `POWER_CAP_THROTTLE` | warn | \(\sum_k \mathbb{1}[u_{\text{actual}} < u_{\text{requested}}] / K > 0.05\) |
| `BATTERY_DEPLETED` | error | \(E_{\text{batt}}(t_k) < 0.05 \cdot E_{\text{batt,max}}\) while GPU active |
| `JOB_INCOMPLETE` | error | \(\sum \Delta C_k < C\) at end of \(t_{\text{sim}}\) |
| `CONTACT_INSUFFICIENT` | warn | \(B_{\text{down}} < S_{\text{out}}\) for workloads with downlink artifact |
| `DOWNLINK_RAW_FASTER` | info | \(t_{\text{down,raw}} < t_{\text{proc}} + t_{\text{down,proc}}\) — recommend ship-raw |
| `PROCESS_ON_ORBIT` | info | opposite of above — recommend on-orbit |
| `MEMORY_EXCEEDS_VRAM` | error | workload `memory_bytes` > GPU HBM capacity |
| `MFU_DERATE_HIGH` | warn | effective MFU < 0.15 after throttling |

Doctor exit code: `0` if no errors, `1` if any error-severity rule fails.

---

## CLI Surface (proposed)

```text
orbital-compute plan   --workload nanogpt-tiny --platform starcloud-1 [--json]
orbital-compute run    --plan out/plans/<id>.json [--seed 42] [--json]
orbital-compute doctor --receipt out/receipts/<id>/manifest.json [--json]
orbital-compute report --receipt out/receipts/<id>/manifest.json [--format md|json]
```

**Artifacts:**

```text
out/
  plans/<plan-id>.json
  receipts/<run-id>/
    manifest.json      # full state + timeline summary
    summary.json       # doctor + headline metrics
    timeline.csv       # optional per-step P, T, SoC, progress
    report.md
```

---

## Receipt Schema (sketch)

```json
{
  "run_id": "uuid",
  "seed": 42,
  "platform": "starcloud-1",
  "workload": "nanogpt-tiny",
  "status": "pass|fail",
  "compute": {
    "flops_budget": 2.496e12,
    "flops_achieved": 2.501e12,
    "wall_seconds": 1840,
    "effective_mfu": 0.23
  },
  "thermal": {
    "peak_celsius": 82.4,
    "limit_celsius": 95.0,
    "steady_state_celsius": 78.1
  },
  "power": {
    "throttle_fraction": 0.08,
    "min_battery_soc": 0.42
  },
  "downlink": {
    "raw_bytes": 0,
    "output_bytes": 5200000,
    "bytes_saved": 0,
    "recommendation": "process_on_orbit"
  },
  "baseline": {
    "terrestrial_kwh": 0.32,
    "terrestrial_cost_usd": 0.038,
    "orbital_marginal_kwh": 0.0
  },
  "doctor": [ /* rule results */ ],
  "assumptions": [ /* list of ASSUMPTION keys used */ ]
}
```

---

## MVP Scope (Phase 2 — after brief approval)

| # | Deliverable |
|---|-------------|
| 1 | Python package `orbital-compute-workbench` (click CLI) |
| 2 | `profiles/platforms/starcloud-{1,2}.yaml` |
| 3 | `profiles/workloads/{nanogpt-tiny,inference-batch,sar-compress}.yaml` |
| 4 | `simulator/` — equations above, pure functions |
| 5 | `doctor/` — rule engine |
| 6 | 20+ pytest: thermal overrun, throttle, battery, downlink tradeoff, memory, incomplete job |
| 7 | `examples/nanogpt-orbit-receipt.json` — worked demo output |
| 8 | Static site `site/` → deploy to `enaguthi.com/starcloud-workbench/site/` |

**Out of scope v0.1:** SGP4, radiation SEU model, multi-GPU scheduling, real TLE ingestion, live telemetry, partnership branding.

---

## Test Plan (20+ cases)

| # | Test | Expected |
|---|------|----------|
| 1 | nanoGPT on SC-1 completes in < 2 orbits | pass, no THERMAL_OVERRUN |
| 2 | Force `P_gpu_peak=900W` on SC-1 | THERMAL_OVERRUN or heavy throttle |
| 3 | `sar-compress` 1.2 TB on SC-1 | PROCESS_ON_ORBIT, bytes_saved > 0 |
| 4 | `sar-compress` tiny 1 GB raw | DOWNLINK_RAW_FASTER |
| 5 | Battery depleted during eclipse compute | BATTERY_DEPLETED |
| 6 | Workload VRAM > 80 GB on SC-1 | MEMORY_EXCEEDS_VRAM |
| 7 | SC-2 runs same SAR job faster | lower wall_seconds |
| 8 | Deterministic: same seed → identical receipt | hash match |
| 9 | `steady_state` pre-check warns before run | THERMAL_STEADY_EXCEEDS |
| 10 | Contact window 0 | CONTACT_INSUFFICIENT |
| 11 | `--json` on all subcommands | valid JSON stdout |
| 12 | report.md contains energy + downlink sections | snapshot test |
| 13–20 | Parametric edge cases on \(\varepsilon\), \(A_{\text{rad}}\), MFU | doctor severity transitions |

---

## Site Outline (`enaguthi.com/starcloud-workbench/site/`)

- Hero: "Plan GPU workloads under orbital constraints" (no partnership logos).
- Interactive panel: pick platform + workload → calls bundled receipt (precomputed) or WASM-less JS calculator mirroring simulator.
- Timeline viz: solar / eclipse / temperature / SoC strips (Chart.js or vanilla canvas).
- Doctor panel: pass/fail cards with evidence strings.
- Download: example `nanogpt-orbit-receipt.json`.
- Footer: "Independent demo using public specs and labeled assumptions."

Match polish level of Hexo SIA Eval / Tinker Workbench sites.

---

## Assumptions Register

Every `ASSUMPTION` must appear in receipt `assumptions[]` so users can override in YAML:

- GPU derated power in orbit
- Radiator area, ε, \(T_{\text{sink}}\)
- Solar array peak, battery Wh
- Eclipse fraction, contact window, downlink rate
- MFU derating for space environment
- Terrestrial $/kWh
- B200 count on SC-2

---

## Phase Gate

| Phase | Output | Status |
|-------|--------|--------|
| **1** | This brief + approved equations | done |
| **2** | `EXECUTION_BOARD.md` + Python MVP + tests | **done** |
| 3 | Site + example receipt + GitHub publish | pending |
| 4 | Outreach draft (careers@ / contact form) | pending |

**Approve to proceed:** Reply with changes to parameters/equations, or "approved" to start Phase 2 (`EXECUTION_BOARD.md` + implementation).

---

## Sources

- [Starcloud-1 product page](https://www.starcloud.com/starcloud-1)
- [SpaceNews — path to 88,000 computing satellites](https://spacenews.com/starclouds-path-to-88000-computing-satellites/)
- [Starcloud-1 — space.skyrocket.de](https://space.skyrocket.de/doc_sdat/starcloud-1.htm)
- [karpathy/nanoGPT](https://github.com/karpathy/nanoGPT) — FLOPs/memory conventions
- NVIDIA public H100 / B200 datasheets (peak FLOPS, TDP class)
- Secondary context (labeled, not authoritative): ArkSpace analysis, New Space Economy, Futurum Series A coverage

---

## Outreach One-Liner (Phase 4, draft)

> Built an open Orbital Compute Workbench (plan/run/doctor/report) for GPU workloads under published Starcloud platform constraints — nanoGPT-style receipt + downlink tradeoff demo. https://enaguthi.com/starcloud-workbench/site/
