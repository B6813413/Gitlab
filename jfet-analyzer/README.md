# Lab 05 — JFET Analyzer

A small Python CLI for one **N-channel JFET**: it computes the DC Shockley transfer
characteristic and the DC self-bias operating point, with explicit units and a clear
warning when the ideal saturation model does not apply.

> This is a separate Lab 05 project inside the student's `Gitlab` repository. The
> worksheet suggests creating a brand-new repository (e.g. `jfet-analyzer`); the
> submission target chosen here is the repository supplied by the student, and all
> Lab 05 files are isolated under `jfet-analyzer/` so they do not touch the Lab 04
> BJT simulator.

## Model and limits

- `ID = IDSS · (1 − VGS/VP)²` for `VP ≤ VGS ≤ 0`, with `VP = VGS(off) < 0`.
- `VGS ≤ VP` → cutoff (`ID = 0`). `VGS > 0` → rejected (out of lab scope).
- Self-bias: gate grounded through `RG`, `IG ≈ 0`, `VGS = −ID·RS`,
  `VDS = VDD − ID·(RD + RS)`.
- The physical root satisfies `VP ≤ VGS ≤ 0`. Bisection on `ID ∈ [0, −VP/RS]` enforces
  this, so the second quadratic root is never reported.
- Saturation check: `VDS ≥ VGS − VP`. If it fails, the tool prints
  `WARNING - model not applicable`; it does not present a valid Q-point.
- Unit contract: **mA, kΩ, V** throughout (`mA × kΩ = V`). No A/Ω mixing.

## Install

```bash
python --version          # tested with 3.12.7
python -m pip install -r requirements.txt
```

Only `matplotlib` is required, and only for the transfer plot.

## Run

From this directory (`jfet-analyzer/`):

```bash
# 1. Transfer curve + labelled PNG
python jfet_cli.py transfer --idss 8 --vp -4 --plot outputs/transfer_curve.png

# 2. Normal self-bias Q-point
python jfet_cli.py bias --vdd 15 --rd 2 --rs 1 --idss 8 --vp -4

# 3. Low VDD: model warning
python jfet_cli.py bias --vdd 6 --rd 2 --rs 1 --idss 8 --vp -4

# 4. Replay acceptance cases J1-J6
python jfet_cli.py verify

# 5. Unit tests
python -m unittest discover -s tests -v
```

`transfer` saves to `outputs/transfer_curve.png` by default; `--plot PATH` overrides it.

### Example output (bias, normal case)

```
Self-bias Q-point (units: mA, kOhm, V)
IDQ     = 2.000 mA
VGSQ    = -2.000 V
VSQ     = 2.000 V
VDQ     = 11.000 V
VDSQ    = 9.000 V
VDS_min = 2.000 V
Status  = valid
Shockley saturation model applies: VDSQ >= VGSQ - VP.
```

With `VDD = 6 V`, the same device/resistors give `VDSQ = 0.000 V < VDS_min = 2.000 V`
and `Status = WARNING - model not applicable`.

`python jfet_cli.py verify` prints a case table ending in `6/6 cases PASS`.

## Files

```
jfet-analyzer/
├── README.md
├── requirements.txt
├── jfet_cli.py               # argparse CLI, table printing, verify command
├── src/
│   ├── __init__.py
│   ├── jfet_model.py         # validation, transfer_current, transfer_region, transfer_curve
│   ├── self_bias.py          # validate_bias_params, solve_self_bias (bisection + region check)
│   └── plotting.py           # labelled transfer plot (Agg backend)
├── tests/
│   ├── test_jfet_model.py
│   ├── test_self_bias.py
│   ├── test_plotting.py
│   └── test_cli.py
├── docs/
│   ├── ideas.md              # student idea first, then AI review
│   ├── design.md             # requirements, acceptance criteria, data-flow diagram
│   ├── validation.md         # J1-J6 with hand calculations and real observed output
│   └── superpowers/plans/    # implementation plan used to build this project
└── outputs/
    └── transfer_curve.png    # ID (mA) vs VGS (V), labelled axes and units
```

## Evidence

`docs/validation.md` records the hand substitutions for one transfer case (J3) and one
self-bias case (J4), the root-selection argument, the low-supply warning (J5), and the
observed program output for all six cases. The unit tests cover cutoff boundaries,
invalid inputs, the unphysical quadratic root, unit conversions and plot labels.
