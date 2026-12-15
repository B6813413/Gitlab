# Lab 05 JFET Analyzer Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans (recommended) or superpowers:subagent-driven-development to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a Python CLI that computes and verifies an N-channel JFET transfer curve and self-bias Q-point with explicit units and a physical-region warning.

**Architecture:** Three small modules: a transfer model, a self-bias solver using bounded bisection, and a plotting helper. A thin CLI parses arguments, validates inputs, prints tables with units, and can replay the acceptance cases. The solver is constrained to `ID ∈ [0, −VP/RS]`, which is exactly `VGS ∈ [VP, 0]`, so the unphysical quadratic root cannot be returned.

**Tech Stack:** Python 3.12, standard library (`argparse`, `math`, `unittest`, `tempfile`), matplotlib 3.11 for the plot only.

**Spec:** `jfet-analyzer/docs/design.md` (and `jfet-analyzer/docs/ideas.md` for the origin of the scope).

## Global Constraints

- N-channel JFET only; `VP = VGS(off) < 0`.
- Transfer equation `ID = IDSS · (1 − VGS/VP)²` only for `VP ≤ VGS ≤ 0`; `VGS ≤ VP` is cutoff (`ID ≈ 0`); `VGS > 0` is rejected.
- Unit contract: mA for current, kΩ for resistance, V for voltage; `mA × kΩ = V`; no A/Ω mixing without conversion.
- Self-bias: `VGS = −ID·RS`, `VDS = VDD − ID·(RD + RS)`.
- Select the root in `VP ≤ VGS ≤ 0`; if `VDS < VGS − VP`, report `WARNING - model not applicable` rather than a valid Q-point.
- Invalid parameters must produce an error and non-zero exit, never a numeric result.
- No Flask/web UI, ngspice, Playwright, GUI, MOSFET, or extra dependencies beyond matplotlib.
- Deliverables live in `jfet-analyzer/`: `README.md`, `src/jfet_model.py`, `src/self_bias.py`, `src/plotting.py`, `jfet_cli.py`, `tests/`, `docs/ideas.md`, `docs/design.md`, `docs/validation.md`, `outputs/transfer_curve.png`.
- Test command from `jfet-analyzer/`: `python -m unittest discover -s tests -v`.

## Review Focus

These are the failure modes the spec implies but a casual implementation gets wrong. Each has a pinned test in the task that owns the code.

1. **Unphysical quadratic root** (`ID = 8 mA` for J4 instead of `2 mA`) — Task 2 test `test_j4_physical_root_and_not_second_root` asserts `IDQ = 2` and `VGSQ ≥ VP`.
2. **Unit mixing** (mA with Ω, or A with kΩ) — Task 2 test `test_j4_q_point_units` asserts `VGSQ = −2 V`, `VDSQ = 9 V` from `mA × kΩ`.
3. **Low VDD falsely reported as a valid Q-point** — Task 2 test `test_j5_low_vdd_warning` asserts `saturation_ok` is False and status starts with `WARNING`.
4. **`VGS > 0` or `VP ≥ 0` silently computed** — Task 1 tests `test_positive_vgs_rejected` and `test_positive_vp_rejected`; Task 3 CLI test asserts non-zero exit.
5. **Cutoff boundary returning a non-zero current** — Task 1 test `test_j2_at_vp_is_cutoff` asserts exactly `0.0 mA` and region `cutoff`.

---

### Task 1: Transfer model and project scaffold

**Files:**
- Create: `src/__init__.py`, `src/jfet_model.py`, `tests/__init__.py`, `tests/test_jfet_model.py`, `requirements.txt`

**Interfaces:**
- Produces: `validate_transfer_params(idss_ma: float, vp_v: float) -> None`; `transfer_current(idss_ma: float, vp_v: float, vgs_v: float) -> float`; `transfer_region(vp_v: float, vgs_v: float) -> str` (`"shockley"` or `"cutoff"`); `transfer_curve(idss_ma: float, vp_v: float, points: int = 41) -> list[tuple[float, float]]`.

- [ ] **Step 1: Write the failing tests** in `tests/test_jfet_model.py`

```python
import unittest
from src.jfet_model import transfer_current, transfer_region, transfer_curve, validate_transfer_params

class TestTransfer(unittest.TestCase):
    def test_j1_vgs_zero_is_idss(self):
        self.assertAlmostEqual(transfer_current(8.0, -4.0, 0.0), 8.0, places=6)

    def test_j2_at_vp_is_cutoff(self):
        self.assertEqual(transfer_current(8.0, -4.0, -4.0), 0.0)
        self.assertEqual(transfer_region(-4.0, -4.0), "cutoff")

    def test_j3_vgs_minus_two(self):
        self.assertAlmostEqual(transfer_current(8.0, -4.0, -2.0), 2.0, places=6)
        self.assertEqual(transfer_region(-4.0, -2.0), "shockley")

    def test_below_vp_is_cutoff(self):
        self.assertEqual(transfer_current(8.0, -4.0, -5.0), 0.0)

    def test_positive_vgs_rejected(self):
        with self.assertRaises(ValueError):
            transfer_current(8.0, -4.0, 0.5)

    def test_positive_vp_rejected(self):
        with self.assertRaises(ValueError):
            validate_transfer_params(8.0, 2.0)

    def test_nonpositive_idss_rejected(self):
        with self.assertRaises(ValueError):
            validate_transfer_params(0.0, -4.0)

    def test_curve_endpoints_and_length(self):
        curve = transfer_curve(8.0, -4.0, points=41)
        self.assertEqual(len(curve), 41)
        self.assertEqual(curve[0][0], -4.0)
        self.assertEqual(curve[-1][0], 0.0)
        self.assertAlmostEqual(curve[-1][1], 8.0, places=6)
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m unittest discover -s tests -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'src.jfet_model'`.

- [ ] **Step 3: Implement the three functions in `src/jfet_model.py`**

`validate_transfer_params` raises `ValueError` with messages `IDSS must be > 0 mA` and `VP must be < 0 V for an N-channel JFET`. `transfer_current` calls it, rejects `vgs_v > 0` with `VGS must be <= 0 V for this lab`, returns `0.0` for `vgs_v <= vp_v`, otherwise returns the Shockley current. `transfer_region` returns `cutoff` for `vgs_v <= vp_v`, else `shockley`. `transfer_curve` uses `points` evenly spaced samples from `vp_v` to `0.0` inclusive. Create `requirements.txt` containing only `matplotlib`.

- [ ] **Step 4: Run tests to verify they pass**

Run: `python -m unittest discover -s tests -v`
Expected: PASS (8 tests).

- [ ] **Step 5: Commit**

```bash
git add jfet-analyzer/src jfet-analyzer/tests jfet-analyzer/requirements.txt
git commit -m "feat(lab5): add JFET transfer model with unit and range checks"
```

### Task 2: Self-bias solver

**Files:**
- Create: `src/self_bias.py`, `tests/test_self_bias.py`
- Modify: none

**Interfaces:**
- Consumes: `validate_transfer_params` from Task 1.
- Produces: `validate_bias_params(vdd_v: float, rd_kohm: float, rs_kohm: float, idss_ma: float, vp_v: float) -> None`; `solve_self_bias(vdd_v: float, rd_kohm: float, rs_kohm: float, idss_ma: float, vp_v: float) -> dict` with keys `idq_ma`, `vgsq_v`, `vsq_v`, `vdq_v`, `vdsq_v`, `vds_min_v`, `saturation_ok`, `status`, `message`.

- [ ] **Step 1: Write the failing tests** in `tests/test_self_bias.py`

```python
import unittest
from src.self_bias import solve_self_bias, validate_bias_params

class TestSelfBias(unittest.TestCase):
    def test_j4_q_point_units(self):
        r = solve_self_bias(15.0, 2.0, 1.0, 8.0, -4.0)
        self.assertAlmostEqual(r["idq_ma"], 2.0, places=6)
        self.assertAlmostEqual(r["vgsq_v"], -2.0, places=6)
        self.assertAlmostEqual(r["vdsq_v"], 9.0, places=6)
        self.assertTrue(r["saturation_ok"])
        self.assertEqual(r["status"], "valid")

    def test_j4_physical_root_and_not_second_root(self):
        r = solve_self_bias(15.0, 2.0, 1.0, 8.0, -4.0)
        self.assertGreaterEqual(r["vgsq_v"], -4.0)
        self.assertLessEqual(r["vgsq_v"], 0.0)
        self.assertNotAlmostEqual(r["idq_ma"], 8.0, places=3)

    def test_j5_low_vdd_warning(self):
        r = solve_self_bias(6.0, 2.0, 1.0, 8.0, -4.0)
        self.assertAlmostEqual(r["idq_ma"], 2.0, places=6)
        self.assertAlmostEqual(r["vdsq_v"], 0.0, places=6)
        self.assertAlmostEqual(r["vds_min_v"], 2.0, places=6)
        self.assertFalse(r["saturation_ok"])
        self.assertTrue(r["status"].startswith("WARNING"))

    def test_invalid_inputs_rejected(self):
        with self.assertRaises(ValueError):
            solve_self_bias(0.0, 2.0, 1.0, 8.0, -4.0)
        with self.assertRaises(ValueError):
            solve_self_bias(15.0, 2.0, 0.0, 8.0, -4.0)
        with self.assertRaises(ValueError):
            validate_bias_params(15.0, -1.0, 1.0, 8.0, -4.0)
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m unittest discover -s tests -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'src.self_bias'`.

- [ ] **Step 3: Implement `src/self_bias.py`**

`validate_bias_params` raises `ValueError` for `VDD <= 0 V`, `RD < 0 kohm`, `RS <= 0 kohm`, and delegates the `IDSS`/`VP` checks to Task 1. `solve_self_bias` bisects `f(id) = IDSS * (1 + id*RS/VP)**2 - id` on `[0, -VP/RS]` for 200 iterations (or until width `< 1e-12`), then derives `VGSQ = −IDQ·RS`, `VSQ = IDQ·RS`, `VDQ = VDD − IDQ·RD`, `VDSQ = VDD − IDQ·(RD+RS)`, `VDS_min = VGSQ − VP`. Set `saturation_ok = VDSQ >= VDS_min` (allow `1e-9` tolerance) and `status = "valid"` or `"WARNING - model not applicable"`, with `message` explaining the region. Always return the dict even when warning.

- [ ] **Step 4: Run tests to verify they pass**

Run: `python -m unittest discover -s tests -v`
Expected: PASS (12 tests total).

- [ ] **Step 5: Commit**

```bash
git add jfet-analyzer/src/self_bias.py jfet-analyzer/tests/test_self_bias.py
git commit -m "feat(lab5): add bounded self-bias Q-point solver with region check"
```

### Task 3: CLI, labelled plot, and verify command

**Files:**
- Create: `jfet_cli.py`, `src/plotting.py`, `tests/test_cli.py`, `tests/test_plotting.py`

**Interfaces:**
- Consumes: all Task 1 and Task 2 functions.
- Produces: `save_transfer_plot(samples: list[tuple[float, float]], out_path: str) -> object` returning the matplotlib `Figure`; module constants `XLABEL = "VGS (V)"`, `YLABEL = "ID (mA)"`; CLI subcommands `transfer`, `bias`, `verify`.

- [ ] **Step 1: Write the failing tests**

`tests/test_plotting.py`:

```python
import os, tempfile, unittest
from src.plotting import save_transfer_plot, XLABEL, YLABEL

class TestPlotting(unittest.TestCase):
    def test_axis_labels_and_file(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "curve.png")
            fig = save_transfer_plot([(-4.0, 0.0), (-2.0, 2.0), (0.0, 8.0)], path)
            self.assertEqual(fig.axes[0].get_xlabel(), XLABEL)
            self.assertEqual(fig.axes[0].get_ylabel(), YLABEL)
            self.assertTrue(os.path.getsize(path) > 0)
```

`tests/test_cli.py` (run from the `jfet-analyzer` directory via `cwd`):

```python
import subprocess, sys, os, unittest
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def run(*args):
    return subprocess.run([sys.executable, "jfet_cli.py", *args], cwd=ROOT,
                          capture_output=True, text=True)

class TestCLI(unittest.TestCase):
    def test_transfer_output_has_units_and_idss(self):
        p = run("transfer", "--idss", "8", "--vp", "-4")
        self.assertEqual(p.returncode, 0)
        self.assertIn("VGS (V)", p.stdout)
        self.assertIn("ID (mA)", p.stdout)
        self.assertIn("8.000", p.stdout)

    def test_bias_valid_then_warning(self):
        good = run("bias", "--vdd", "15", "--rd", "2", "--rs", "1", "--idss", "8", "--vp", "-4")
        self.assertEqual(good.returncode, 0)
        self.assertIn("IDQ     = 2.000 mA", good.stdout)
        self.assertIn("VGSQ    = -2.000 V", good.stdout)
        self.assertIn("VDSQ    = 9.000 V", good.stdout)
        self.assertIn("valid", good.stdout)
        bad = run("bias", "--vdd", "6", "--rd", "2", "--rs", "1", "--idss", "8", "--vp", "-4")
        self.assertEqual(bad.returncode, 0)
        self.assertIn("WARNING - model not applicable", bad.stdout)

    def test_invalid_input_exits_nonzero(self):
        p = run("transfer", "--idss", "8", "--vp", "2")
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("VP must be < 0", p.stderr)

    def test_verify_reports_all_pass(self):
        p = run("verify")
        self.assertEqual(p.returncode, 0)
        self.assertIn("6/6 cases PASS", p.stdout)
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m unittest discover -s tests -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'src.plotting'` and missing `jfet_cli.py`.

- [ ] **Step 3: Implement `src/plotting.py`**

Set the matplotlib `Agg` backend before importing `pyplot`. `save_transfer_plot` plots `ID (mA)` vs `VGS (V)` with markers and grid, uses the plain title `JFET Transfer Characteristic (N-channel)`, applies `XLABEL`/`YLABEL`, saves to `out_path`, and returns the `Figure` without calling `show()`.

- [ ] **Step 4: Implement `jfet_cli.py`**

Use `argparse` with subcommands:
- `transfer --idss FLOAT --vp FLOAT [--points INT default 41] [--plot PATH]`: print a table headed `VGS (V)      ID (mA)      Region` with 3-decimal formatting, then print `Plot saved to <path>` when `--plot` is given and save to `outputs/transfer_curve.png` by default (create the directory).
- `bias --vdd FLOAT --rd FLOAT --rs FLOAT --idss FLOAT --vp FLOAT`: print exactly the aligned lines `IDQ     = %.3f mA`, `VGSQ    = %.3f V`, `VSQ     = %.3f V`, `VDQ     = %.3f V`, `VDSQ    = %.3f V`, `VDS_min = %.3f V`, `Status  = <status>`, then the message.
- `verify`: run J1–J6 from the acceptance criteria, print `Case | Input | Expected | Observed | Result` rows, then `6/6 cases PASS` only if every case passed, otherwise exit 1.
Catch `ValueError` in `main`, print `Error: <message>` to stderr and return 2.

- [ ] **Step 5: Run the full test suite**

Run: `python -m unittest discover -s tests -v`
Expected: PASS (17 tests total).

- [ ] **Step 6: Commit**

```bash
git add jfet-analyzer/jfet_cli.py jfet-analyzer/src/plotting.py jfet-analyzer/tests
git commit -m "feat(lab5): add CLI, labelled transfer plot, and case replay"
```

### Task 4: Validation evidence and README

**Files:**
- Create: `docs/validation.md`, `README.md`
- Modify: `outputs/transfer_curve.png` (generated by the CLI, committed as evidence)

**Interfaces:**
- Consumes: the real stdout of `python jfet_cli.py transfer`, `bias`, and `verify` from Task 3.

- [ ] **Step 1: Run the commands and capture real output**

Run from `jfet-analyzer/`:
```bash
python jfet_cli.py transfer --idss 8 --vp -4 --plot outputs/transfer_curve.png
python jfet_cli.py bias --vdd 15 --rd 2 --rs 1 --idss 8 --vp -4
python jfet_cli.py bias --vdd 6 --rd 2 --rs 1 --idss 8 --vp -4
python jfet_cli.py verify
python -m unittest discover -s tests -v
```
Expected: exit 0 for all; `6/6 cases PASS`; 17 tests PASS; PNG present with non-zero size.

- [ ] **Step 2: Write `docs/validation.md`**

Build a table with columns `Case | Input | Expected (hand calc) | Observed (program) | PASS/FAIL` for J1–J6 using the **actual observed output from Step 1**. Add the manual substitution for J3 (`8·(1−(−2)/(−4))² = 2.000 mA`) and for J4 (`0.5·ID² − 5·ID + 8 = 0` → `ID = 2` or `8`; `8` gives `VGS = −8 < VP` so it is rejected), plus the saturation check `VDSQ = 9 ≥ VGSQ − VP = 2` and the J5 check `0 < 2` → warning.

- [ ] **Step 3: Write `README.md`**

Include: project purpose, model limits, install (`python -m pip install -r requirements.txt`), the exact run commands from Step 1, an example transfer/bias output, the file tree, the unit contract, and a note that this is a separate project inside the `Gitlab` repository (the worksheet suggests a new repository; the submissions target chosen here is the repository supplied by the student).

- [ ] **Step 4: Verify deliverables and commit**

Run: `git status --short` and confirm every file in the Global Constraints list exists.
Run: `python -m unittest discover -s tests -v` once more.
```bash
git add jfet-analyzer
git commit -m "docs(lab5): add validation evidence, plot and README"
```

## Execution Handoff

Execution method: **Native** (the requester asked for end-to-end completion without an interactive review round). Use `superpowers:executing-plans` for these tasks.
