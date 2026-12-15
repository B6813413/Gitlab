"""Lab 05 JFET analyzer CLI. Units: mA, kOhm, V."""

import argparse
import os
import sys

from src.jfet_model import (
    transfer_current,
    transfer_curve,
    transfer_region,
    validate_transfer_params,
)
from src.plotting import save_transfer_plot
from src.self_bias import solve_self_bias


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="N-channel JFET transfer curve and self-bias Q-point"
    )
    commands = parser.add_subparsers(dest="command", required=True)

    transfer = commands.add_parser("transfer", help="print the Shockley transfer curve")
    transfer.add_argument("--idss", type=float, required=True, help="IDSS in mA")
    transfer.add_argument("--vp", type=float, required=True, help="VP in V (negative)")
    transfer.add_argument("--points", type=int, default=41, help="sample count")
    transfer.add_argument("--plot", help="PNG output path")

    bias = commands.add_parser("bias", help="solve the DC self-bias Q-point")
    bias.add_argument("--vdd", type=float, required=True, help="VDD in V")
    bias.add_argument("--rd", type=float, required=True, help="RD in kOhm")
    bias.add_argument("--rs", type=float, required=True, help="RS in kOhm")
    bias.add_argument("--idss", type=float, required=True, help="IDSS in mA")
    bias.add_argument("--vp", type=float, required=True, help="VP in V (negative)")

    commands.add_parser("verify", help="replay acceptance cases J1-J6")
    return parser


def cmd_transfer(args: argparse.Namespace) -> int:
    samples = transfer_curve(args.idss, args.vp, points=args.points)
    print(
        f"JFET transfer characteristic (IDSS={args.idss:.3f} mA, "
        f"VP={args.vp:.3f} V)"
    )
    print("VGS (V)      ID (mA)      Region")
    for vgs_v, id_ma in samples:
        print(
            f"{vgs_v:8.3f}   {id_ma:9.3f}   {transfer_region(args.vp, vgs_v)}"
        )

    plot_path = args.plot or os.path.join("outputs", "transfer_curve.png")
    save_transfer_plot(samples, plot_path)
    print(f"Plot saved to {plot_path}")
    return 0


def cmd_bias(args: argparse.Namespace) -> int:
    result = solve_self_bias(args.vdd, args.rd, args.rs, args.idss, args.vp)
    print("Self-bias Q-point (units: mA, kOhm, V)")
    print(f"IDQ     = {result['idq_ma']:.3f} mA")
    print(f"VGSQ    = {result['vgsq_v']:.3f} V")
    print(f"VSQ     = {result['vsq_v']:.3f} V")
    print(f"VDQ     = {result['vdq_v']:.3f} V")
    print(f"VDSQ    = {result['vdsq_v']:.3f} V")
    print(f"VDS_min = {result['vds_min_v']:.3f} V")
    print(f"Status  = {result['status']}")
    print(result["message"])
    return 0


def close(a: float, b: float, tolerance: float = 1e-6) -> bool:
    return abs(a - b) <= tolerance


def cmd_verify() -> int:
    cases = []

    id_j1 = transfer_current(8.0, -4.0, 0.0)
    cases.append((
        "J1", "IDSS=8, VP=-4, VGS=0", "ID=8.000 mA",
        f"ID={id_j1:.3f} mA", close(id_j1, 8.0),
    ))

    id_j2 = transfer_current(8.0, -4.0, -4.0)
    region_j2 = transfer_region(-4.0, -4.0)
    cases.append((
        "J2", "IDSS=8, VP=-4, VGS=-4", "ID=0.000 mA, cutoff",
        f"ID={id_j2:.3f} mA, {region_j2}", close(id_j2, 0.0) and region_j2 == "cutoff",
    ))

    id_j3 = transfer_current(8.0, -4.0, -2.0)
    cases.append((
        "J3", "IDSS=8, VP=-4, VGS=-2", "ID=2.000 mA",
        f"ID={id_j3:.3f} mA", close(id_j3, 2.0),
    ))

    q4 = solve_self_bias(15.0, 2.0, 1.0, 8.0, -4.0)
    observed_j4 = (
        f"IDQ={q4['idq_ma']:.3f} mA, VGSQ={q4['vgsq_v']:.3f} V, "
        f"VDSQ={q4['vdsq_v']:.3f} V, {q4['status']}"
    )
    cases.append((
        "J4", "VDD=15, RD=2, RS=1, IDSS=8, VP=-4",
        "IDQ=2.000 mA, VGSQ=-2.000 V, VDSQ=9.000 V, valid",
        observed_j4,
        close(q4["idq_ma"], 2.0) and close(q4["vgsq_v"], -2.0)
        and close(q4["vdsq_v"], 9.0) and q4["status"] == "valid",
    ))

    q5 = solve_self_bias(6.0, 2.0, 1.0, 8.0, -4.0)
    observed_j5 = (
        f"IDQ={q5['idq_ma']:.3f} mA, VDSQ={q5['vdsq_v']:.3f} V, {q5['status']}"
    )
    cases.append((
        "J5", "VDD=6 (others as J4)", "IDQ=2.000 mA, VDSQ=0.000 V, WARNING",
        observed_j5,
        close(q5["idq_ma"], 2.0) and close(q5["vdsq_v"], 0.0)
        and not q5["saturation_ok"] and q5["status"].startswith("WARNING"),
    ))

    errors = []
    for vgs_v, idss_ma, vp_v in ((0.5, 8.0, -4.0), (0.0, 8.0, 2.0)):
        try:
            transfer_current(idss_ma, vp_v, vgs_v)
        except ValueError as exc:
            errors.append(str(exc))
    observed_j6 = "ValueError: " + "; ".join(errors) if errors else "no error"
    cases.append((
        "J6", "VGS>0 or VP>=0", "ValueError (no numeric result)",
        observed_j6, len(errors) == 2,
    ))

    print("Case | Input | Expected | Observed | Result")
    for name, inputs, expected, observed, passed in cases:
        print(
            f"{name} | {inputs} | {expected} | {observed} | "
            f"{'PASS' if passed else 'FAIL'}"
        )
    passed_count = sum(1 for case in cases if case[4])
    print(f"{passed_count}/{len(cases)} cases PASS")
    return 0 if passed_count == len(cases) else 1


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.command == "transfer":
            return cmd_transfer(args)
        if args.command == "bias":
            return cmd_bias(args)
        if args.command == "verify":
            return cmd_verify()
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2
    return 2


if __name__ == "__main__":
    sys.exit(main())
