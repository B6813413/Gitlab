# Lab 05 — Engineering Verification

All values below are **observed from real runs**, not from a description of the code.
Commands were run from `jfet-analyzer/` with Python 3.12.7 and matplotlib 3.11.2.
Unit contract: mA, kΩ, V (`mA × kΩ = V`).

## Command evidence

```bash
python jfet_cli.py transfer --idss 8 --vp -4 --plot outputs/transfer_curve.png
python jfet_cli.py bias --vdd 15 --rd 2 --rs 1 --idss 8 --vp -4
python jfet_cli.py bias --vdd 6 --rd 2 --rs 1 --idss 8 --vp -4
python jfet_cli.py verify
python -m unittest discover -s tests -v
```

- `outputs/transfer_curve.png` created, 38,405 bytes, axes labelled `VGS (V)` and `ID (mA)`.
- `python jfet_cli.py verify` → `6/6 cases PASS`.
- `python -m unittest discover -s tests -v` → `Ran 17 tests ... OK`.

## Case table (J1–J6)

| Case | Input | Expected (hand calculation) | Observed (program) | PASS/FAIL |
|------|-------|-----------------------------|--------------------|-----------|
| J1 | `IDSS=8 mA, VP=-4 V, VGS=0 V` | `ID=8.000 mA` | `ID=8.000 mA` (`transfer`) | PASS |
| J2 | `IDSS=8 mA, VP=-4 V, VGS=-4 V` | `ID=0.000 mA`, cutoff | `ID=0.000 mA`, `cutoff` (`transfer`) | PASS |
| J3 | `IDSS=8 mA, VP=-4 V, VGS=-2 V` | `ID=2.000 mA` | `ID=2.000 mA`, `shockley` (`transfer`) | PASS |
| J4 | `VDD=15 V, RD=2 kΩ, RS=1 kΩ, IDSS=8 mA, VP=-4 V` | `IDQ=2.000 mA, VGSQ=-2.000 V, VDSQ=9.000 V, valid` | `IDQ=2.000 mA, VGSQ=-2.000 V, VSQ=2.000 V, VDQ=11.000 V, VDSQ=9.000 V, VDS_min=2.000 V, Status=valid` (`bias`) | PASS |
| J5 | J4 with `VDD=6 V` | `IDQ=2.000 mA, VDSQ=0.000 V, WARNING` | `IDQ=2.000 mA, VGSQ=-2.000 V, VDSQ=0.000 V, VDS_min=2.000 V, Status=WARNING - model not applicable` (`bias`) | PASS |
| J6 | `VGS=+0.5 V` or `VP=+2 V` | validation error, no numeric result | `Error: VGS must be <= 0 V for this lab` / `Error: VP must be < 0 V for an N-channel JFET`, exit code 2 | PASS |

## Manual reference: transfer (J3)

With `IDSS = 8 mA`, `VP = -4 V`, `VGS = -2 V`:

```
ID = IDSS * (1 - VGS/VP)^2
   = 8 * (1 - (-2)/(-4))^2
   = 8 * (1 - 0.5)^2
   = 8 * 0.25 = 2.000 mA
```

The program reports `2.000 mA` at `VGS = -2.000 V` in the transfer table, matching the
calculator result. At `VGS = 0` the same equation gives `8.000 mA = IDSS` (J1), and at
`VGS = VP` it gives `0.000 mA` (J2). For `VGS < VP` the program returns cutoff (`0.000 mA`).

## Manual reference: self-bias (J4) and root selection

With gate ground through `RG` and `IG ≈ 0`: `VGS = -ID·RS`. Using mA, kΩ and V:

```
ID = IDSS * (1 - VGS/VP)^2 = 8 * (1 + ID*RS/VP)^2
   = 8 * (1 - ID/4)^2
   = 8 - 4*ID + 0.5*ID^2
=> 0.5*ID^2 - 5*ID + 8 = 0   (equivalently ID^2 - 10*ID + 16 = 0)
=> ID = (10 +/- sqrt(100 - 64))/2 = (10 +/- 6)/2 = 2 mA or 8 mA
```

Only `ID` in `[0, -VP/RS] = [0, 4] mA` is physical, because that interval is exactly
`VGS = -ID·RS` in `[VP, 0] = [-4, 0] V`. `ID = 8 mA` would give `VGS = -8 V < VP = -4 V`,
i.e. beyond cutoff, so it is rejected. The solver bisects on that interval and returns
`IDQ = 2.000 mA`, `VGSQ = -2.000 V`.

Derived node voltages (mA × kΩ = V):

```
VSQ = IDQ*RS = 2*1 = 2.000 V
VDQ = VDD - IDQ*RD = 15 - 2*2 = 11.000 V
VDSQ = VDD - IDQ*(RD+RS) = 15 - 2*(2+1) = 9.000 V
VDS_min = VGSQ - VP = -2 - (-4) = 2.000 V
```

Saturation condition `VDSQ >= VGSQ - VP`: `9.000 >= 2.000` → **valid**. Program matches.

## Manual reference: low-supply warning (J5)

Changing only `VDD` does not change the self-bias equation, so `IDQ = 2.000 mA` and
`VGSQ = -2.000 V` remain. Then `VDSQ = 6 - 2*(2+1) = 0.000 V`, while
`VGSQ - VP = 2.000 V`. Since `0.000 < 2.000`, the device is not in saturation and the
Shockley Q-point is not applicable. The program prints
`Status = WARNING - model not applicable` instead of claiming success, as required.

## Limits of this verification

These cases check the ideal DC Shockley transfer model and the DC self-bias equations for
one N-channel JFET. They do not validate real-device behaviour, temperature effects,
channel-length modulation, AC response, or operation outside `VP <= VGS <= 0`.
