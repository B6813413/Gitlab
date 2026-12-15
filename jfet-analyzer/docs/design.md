# Lab 05 — JFET Analyzer: Software Design

> Status: **Design reviewed and approved by me** — I chose a CLI with two small, separate modules so each equation can be tested against a hand calculation before the next one is added. The unit contract (mA / kΩ / V) is fixed for the whole program, and the solver is bounded to the physical interval rather than trusting a quadratic root.

## Problem Statement

A second-year EE student needs to compute the DC transfer characteristic and the DC self-bias operating point of one N-channel JFET from device and resistor values. The tool must show units, reject values outside the model, and warn when the ideal saturation model does not apply, so the student can trust and explain every number.

## Assumptions and model limits (reference)

- N-channel JFET only. `VP = VGS(off) < 0`.
- Transfer: `ID = IDSS · (1 − VGS/VP)²`, valid for `VP ≤ VGS ≤ 0`.
- `VGS ≤ VP` → cutoff (`ID ≈ 0`). `VGS > 0` → outside lab scope, reject.
- Self-bias: `VG ≈ 0` (`IG ≈ 0`), `VGS = −ID·RS`, `VD = VDD − ID·RD`, `VDS = VDD − ID·(RD + RS)`.
- Saturation check: `VDS ≥ VGS − VP`. If it fails, show `WARNING — model not applicable`; never claim a valid Q-point.

## Functional Requirements

| ID | Requirement | Input | Output |
|----|-------------|-------|--------|
| FR-01 | Compute transfer current with region handling | `IDSS` (mA), `VP` (V < 0), `VGS` (V) | `ID` (mA) plus region (`shockley` / `cutoff`); error for invalid input |
| FR-02 | Generate and plot the transfer curve | `IDSS`, `VP`, sample count | Table of (`VGS`, `ID`) from `VP` to 0 and `ID (mA)` vs `VGS (V)` PNG with labelled axes and units |
| FR-03 | Solve the self-bias Q-point | `VDD` (V), `RD` (kΩ), `RS` (kΩ), `IDSS`, `VP` | `IDQ`, `VGSQ`, `VDQ`, `VSQ`, `VDSQ`, `VDS_min`, status (`valid` / `WARNING`), units |
| FR-04 | Replay the acceptance cases | none | Table of J1–J6 with Input → Expected → Observed → PASS/FAIL and exit code 0 only when all pass |

## Non-functional Requirements

| ID | Requirement |
|----|-------------|
| NFR-01 | Every numeric output and both plot axes show units; the unit contract is mA / kΩ / V everywhere. |
| NFR-02 | Invalid parameters (`VP ≥ 0`, `VGS > 0`, `IDSS ≤ 0`, `VDD ≤ 0`, `RS ≤ 0`, `RD < 0`) produce a clear error and a non-zero exit code — never a plausible-looking result. |
| NFR-03 | Deterministic, offline, Python standard library for computation plus matplotlib only for the plot. |

## Acceptance Criteria

| Case | Input | Expected behavior |
|------|-------|-------------------|
| AC-01 (J1) | `IDSS=8 mA, VP=−4 V, VGS=0 V` | `ID = 8.000 mA` (Shockley at `VGS=0` gives `IDSS`) |
| AC-02 (J2) | same, `VGS=VP=−4 V` | `ID = 0.000 mA`, region `cutoff` |
| AC-03 (J3) | same, `VGS=−2 V` | `ID = 2.000 mA` |
| AC-04 (J4) | `VDD=15 V, RD=2 kΩ, RS=1 kΩ, IDSS=8 mA, VP=−4 V` | `IDQ=2.000 mA`, `VGSQ=−2.000 V`, `VDSQ=9.000 V`, status `valid` |
| AC-05 (J5) | as J4 but `VDD=6 V` | `IDQ=2.000 mA`, `VDSQ=0.000 V`, `VDS_min=2.000 V`, status `WARNING — model not applicable` |
| AC-06 (J6) | `VGS=+0.5 V` or `VP=+2 V` | validation error, no numeric result |
| AC-07 | plot generated with defaults | axes labelled `VGS (V)` and `ID (mA)` |

## Input / Output Contract

| Name | Unit | Range / handling |
|------|------|------------------|
| `IDSS` | mA | `> 0` |
| `VP` | V | `< 0` for N-channel JFET |
| `VGS` | V | any real; `VP ≤ VGS ≤ 0` Shockley, `VGS ≤ VP` cutoff, `VGS > 0` error |
| `VDD` | V | `> 0` |
| `RD` | kΩ | `≥ 0` |
| `RS` | kΩ | `> 0` |
| `ID` / `IDQ` | mA | result of Shockley / self-bias solve |
| `VGSQ`, `VDQ`, `VSQ`, `VDSQ`, `VDS_min` | V | derived; `VDS_min = VGSQ − VP` |
| status | text | `valid`, `cutoff`, or `WARNING — model not applicable` |

Unit rule: `mA × kΩ = V`. No conversion is performed because both are used consistently; mixing A with kΩ is forbidden.

## Architecture / Data Flow

```mermaid
flowchart LR
    A["User inputs<br/>CLI flags"] --> B["Validate<br/>units + ranges"]
    B -->|"transfer"| C["Transfer Model<br/>ID = IDSS(1 - VGS/VP)^2<br/>cutoff / invalid"]
    B -->|"bias"| D["Self-Bias Solver<br/>bisection on ID in [0, -VP/RS]<br/>VGS = -ID*RS"]
    C --> E["Results<br/>table + labelled plot + status"]
    D --> E
    E --> F["Student Verify<br/>docs/validation.md + --verify"]
```

| Module | Responsibility | Consumes | Produces |
|--------|----------------|----------|----------|
| `src/jfet_model.py` | validate params, `transfer_current`, `transfer_curve` | `IDSS`, `VP`, `VGS` | `ID` (mA), region string, list of samples |
| `src/self_bias.py` | `solve_self_bias` with bounded bisection and saturation check | `VDD`, `RD`, `RS`, `IDSS`, `VP` | Q-point dict with units and status |
| `jfet_cli.py` | argument parsing, validation errors, table/plot output, `--verify` | parsed CLI flags | printed tables, PNG, exit code |

## Design Decision

I chose **bisection on `ID ∈ [0, −VP/RS]`** rather than the quadratic formula because that interval is exactly the physical region `VP ≤ VGS ≤ 0`. The function `f(ID) = IDSS(1 + ID·RS/VP)² − ID` is monotonically decreasing there, so the root is unique and the second (unphysical) algebraic root is excluded by construction. The transfer and self-bias code live in separate files so each can be checked with a hand calculation before the next is written.

## Out-of-Scope

AC/small-signal analysis, MOSFETs, P-channel JFETs, web UI or Flask, ngspice, Playwright, GUI, temperature/device variation.

- [x] Problem statement
- [x] 3+ functional requirements with input/output
- [x] 2+ non-functional requirements
- [x] 4+ acceptance criteria with Input → Expected
- [x] Out-of-scope list
- [x] Input/Output contract with units and ranges
- [x] Architecture diagram + module responsibilities
- [x] `Design reviewed and approved by me` with reason
