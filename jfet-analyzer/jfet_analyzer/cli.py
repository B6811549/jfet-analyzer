"""Command-line interface for JFET Analyzer.

Owns argument parsing, SI unit conversion, output text, and exit codes.
Calculation logic lives in model.py / self_bias.py; this module never
contains device equations.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .model import generate_curve, transfer_id, validate_device_params
from .plotting import save_transfer_plot
from .self_bias import solve_self_bias


class _Parser(argparse.ArgumentParser):
    """ArgumentParser that exits with code 1 (not 2) on usage errors."""

    def error(self, message: str) -> None:
        self.print_usage(sys.stderr)
        self.exit(1, f"error: {message}\n")


def _build_parser() -> argparse.ArgumentParser:
    parser = _Parser(
        prog="python -m jfet_analyzer",
        description="JFET Analyzer — N-channel JFET Transfer Curve & Self-Bias Q-point",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_transfer = sub.add_parser(
        "transfer", help="Transfer Characteristic: ID vs VGS curve + optional probe point"
    )
    p_transfer.add_argument("--idss-ma", type=float, required=True, help="IDSS in milliamperes (mA)")
    p_transfer.add_argument("--vp-v", type=float, required=True, help="Pinch-off voltage VP in volts (V), must be < 0")
    p_transfer.add_argument("--vgs-v", type=float, required=False, help="Probe VGS in volts (V)")
    p_transfer.add_argument("--out", default="outputs/transfer_curve.png", help="Output PNG path (default: outputs/transfer_curve.png)")

    p_selfbias = sub.add_parser(
        "selfbias", help="Self-Bias Q-point: IDQ, VGSQ, VDSQ + model validity check"
    )
    p_selfbias.add_argument("--idss-ma", type=float, required=True, help="IDSS in milliamperes (mA)")
    p_selfbias.add_argument("--vp-v", type=float, required=True, help="Pinch-off voltage VP in volts (V), must be < 0")
    p_selfbias.add_argument("--vdd-v", type=float, required=True, help="Supply voltage VDD in volts (V)")
    p_selfbias.add_argument("--rd-kohm", type=float, required=True, help="Drain resistance RD in kilo-ohms (kΩ)")
    p_selfbias.add_argument("--rs-kohm", type=float, required=True, help="Source resistance RS in kilo-ohms (kΩ)")

    return parser


def _run_transfer(args: argparse.Namespace) -> int:
    try:
        idss_a = args.idss_ma / 1000.0
        vp_v = args.vp_v
        vgs_v = args.vgs_v

        probe_result = None
        if vgs_v is not None:
            probe_result = transfer_id(idss_a, vp_v, vgs_v)
            if probe_result["status"] == "MODEL_LIMIT":
                print(f"Error: MODEL_LIMIT: {probe_result['message']}", file=sys.stderr)
                return 1

        points = generate_curve(idss_a, vp_v, n_points=201)
        saved = save_transfer_plot(
            points,
            args.out,
            idss_ma=args.idss_ma,
            vp_v=vp_v,
            probe_vgs_v=vgs_v,
        )

        print("Transfer Characteristic — N-channel JFET (Shockley)")
        print(f"  IDSS = {args.idss_ma:.3f} mA, VP = {vp_v:.3f} V")
        if probe_result is not None:
            id_ma = 0.0 if probe_result["id_a"] is None else probe_result["id_a"] * 1000.0
            print(f"  Probe VGS = {vgs_v:.3f} V -> ID = {id_ma:.3f} mA")
            print(f"  Status: {probe_result['status']}")
        else:
            print(f"  Curve: {len(points)} points, VGS from {vp_v:.3f} V to 0.000 V")
        print(f"  Plot: {Path(saved).as_posix()}")
        return 0

    except (ValueError, OSError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1


def _run_selfbias(args: argparse.Namespace) -> int:
    try:
        idss_a = args.idss_ma / 1000.0
        vp_v = args.vp_v
        vdd_v = args.vdd_v
        rd_ohm = args.rd_kohm * 1000.0
        rs_ohm = args.rs_kohm * 1000.0

        result = solve_self_bias(idss_a, vp_v, vdd_v, rd_ohm, rs_ohm)

        idq_ma = result["idq_a"] * 1000.0
        print("Self-Bias Q-Point — N-channel JFET")
        print(f"  IDQ  = {idq_ma:.3f} mA")
        print(f"  VGSQ = {result['vgsq_v']:.3f} V")
        print(f"  VDSQ = {result['vdsq_v']:.3f} V")
        print(f"  Check VGSQ + IDQ*RS = 0 : residual = {result['residual_selfbias_v']:.2e} V")
        print(f"  Check Shockley ID equation : residual = {result['residual_shockley_a']:.2e} A")
        sat_word = "PASS" if result["saturation_ok"] else "FAIL"
        print(f"  Check VDSQ >= VGSQ - VP : {sat_word} (limit {result['vds_limit_v']:.3f} V)")
        print(f"  Status: {result['status']}")
        if result["status"] == "WARNING_MODEL_NOT_APPLICABLE":
            print(f"  WARNING: {result['message']}")

        return 0 if result["status"] == "OK" else 2

    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    if args.command == "transfer":
        return _run_transfer(args)
    if args.command == "selfbias":
        return _run_selfbias(args)
    print("error: unknown command", file=sys.stderr)
    return 1
