# Lab 05 — JFET Analyzer: Ideas & Scope

## Before AI (student notes — written first)

- **Who will use it?** A second-year electrical-engineering student checking DC JFET bias calculations before the lab test or while doing homework.
- **What problem does it solve?** Shockley transfer and self-bias are quick on paper but easy to get wrong: the sign of `VP`, the mA/kΩ unit mix, and the two roots from the quadratic. I want a small program whose numbers I can re-check with a calculator.
- **Inputs:** `IDSS` (mA), `VP` (V, negative), `VGS` (V) for the transfer curve; `VDD` (V), `RD` (kΩ), `RS` (kΩ), `IDSS`, `VP` for self-bias.
- **Outputs:** a table of `ID` vs `VGS` with units, a plot `ID (mA)` vs `VGS (V)`, and a Q-point (`IDQ`, `VGSQ`, `VDSQ`) plus a status saying whether the ideal model applies.
- **Engineering cautions:** `VP < 0` for an N-channel JFET; Shockley is valid only for `VP ≤ VGS ≤ 0`; `VGS ≤ VP` is cutoff; `VGS > 0` is outside this lab; the quadratic has two roots and only `VP ≤ VGS ≤ 0` is physical; `mA × kΩ = V` so units must match; if `VDS < VGS − VP` the device is not in saturation and I must not present the Shockley answer as a valid Q-point.

### My scope decision

- **Project name:** `jfet-analyzer`.
- **Problem statement:** I want to compute and verify the DC transfer characteristic and the self-bias operating point of one N-channel JFET from device and resistor values, with explicit units and a clear warning when the ideal saturation model does not apply, so that I can trust the numbers and explain them.
- **Minimum features today:** (1) transfer curve from `VP` to 0 with a labelled plot, (2) self-bias Q-point with physical-root selection and saturation warning, (3) CLI with clear input errors, (4) a command that replays the acceptance cases.
- **Out of scope:** AC analysis, MOSFET/P-channel devices, web UI/Flask, ngspice, Playwright, GUI, temperature and device variation.
- **Why this scope:** One device and DC only is enough to prove I understand the equations, the units and the physical-region check within one 3-hour lab session.

- [x] At least 5 lines of my own ideas (user, problem, inputs, outputs, engineering cautions)
- [x] Project name, 2–3 sentence problem statement, minimum features, out-of-scope and reason

## AI Review (added in Step 2)

1. **Suggestion: solve self-bias with bisection on `ID ∈ [0, −VP/RS]` instead of picking a quadratic root by formula.**
   **Accepted.** The interval is exactly `VGS ∈ [VP, 0]`, so the unphysical root (e.g. 8 mA in J4) cannot be returned, and the function is monotonic there. This matches the lab's requirement to check the physical root.
2. **Suggestion: keep all currents in mA and all resistances in kΩ so `ID·RS` is directly volts.**
   **Accepted, with a documented unit contract.** It avoids silent A/kΩ conversion mistakes; every output and both plot axes carry the unit.
3. **Suggestion: add a `--verify` command that replays J1–J6 and prints PASS/FAIL.**
   **Accepted.** It gives repeatable evidence for Step 7, while `docs/validation.md` still contains the manual reference calculations.
4. **Suggestion: add pandas, SciPy and a small Flask page for plotting.**
   **Rejected.** Out of scope for this lab and adds dependencies; standard library + matplotlib is enough.
5. **Suggestion: treat `VGS < VP` as `ID = 0` with no further status.**
   **Partly accepted.** The current is 0, but the CLI prints `cutoff` explicitly so the region is never confused with a Q-point.

- [x] At least 2 AI review items with accept/reject reasons
- [x] I can explain my idea and scope without reading the AI answer
