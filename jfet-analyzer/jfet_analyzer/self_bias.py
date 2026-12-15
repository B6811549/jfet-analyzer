"""Self-Bias Q-point solver for N-channel JFET.

Solves the coupled equations:

    ID   = IDSS * (1 - VGS / VP)^2          (Shockley)
    VGS  = -ID * RS                          (self-bias, IG ~ 0)
    VDS  = VDD - ID * (RD + RS)

The intersection of Shockley's curve with the self-bias load line is found
by bisection on f(ID) = ID - IDSS*(1 + ID*RS/VP)^2 over the interval
[0, min(IDSS, -VP/RS)], which is guaranteed to bracket the single physical
root with VP <= VGS <= 0.
"""

from __future__ import annotations

import math

from .model import validate_device_params


def validate_bias_params(
    idss_a: float,
    vp_v: float,
    vdd_v: float,
    rd_ohm: float,
    rs_ohm: float,
) -> None:
    """Validate self-bias parameters in SI units.

    Raises:
        ValueError: if any parameter is non-finite or out of range.
    """
    validate_device_params(idss_a, vp_v)

    for name, value in (("VDD", vdd_v), ("RD", rd_ohm), ("RS", rs_ohm)):
        if not isinstance(value, (int, float)):
            raise ValueError(f"{name} must be a number")
        if not math.isfinite(value):
            raise ValueError(f"{name} must be a finite number")
        if value <= 0.0:
            raise ValueError(f"{name} must be > 0")


def solve_self_bias(
    idss_a: float,
    vp_v: float,
    vdd_v: float,
    rd_ohm: float,
    rs_ohm: float,
    tol_a: float = 1e-9,
    max_iterations: int = 60,
) -> dict:
    """Solve for the Self-Bias Q-point by bisection.

    All inputs are SI units.  Outputs are SI units; the CLI layer converts
    IDQ to mA for display.

    Args:
        idss_a: Saturation current in amperes (A), must be > 0.
        vp_v: Pinch-off voltage in volts (V), must be < 0.
        vdd_v: Supply voltage in volts (V), must be > 0.
        rd_ohm: Drain resistance in ohms (Ω), must be > 0.
        rs_ohm: Source resistance in ohms (Ω), must be > 0.
        tol_a: current tolerance in amperes (A) for stopping the bisection.
        max_iterations: maximum bisection iterations.

    Returns:
        dict with keys:
            idq_a: quiescent drain current in amperes (A)
            vgsq_v: quiescent gate-source voltage in volts (V)
            vdsq_v: quiescent drain-source voltage in volts (V)
            status: "OK" or "WARNING_MODEL_NOT_APPLICABLE"
            saturation_ok: True when VDSQ >= VGSQ - VP
            vds_limit_v: VGSQ - VP (the saturation limit in volts)
            residual_shockley_a: |IDQ - IDSS*(1 - VGSQ/VP)^2| in amperes
            residual_selfbias_v: |VGSQ + IDQ*RS| in volts
            message: human-readable explanation in English
    """
    validate_bias_params(idss_a, vp_v, vdd_v, rd_ohm, rs_ohm)

    lo = 0.0
    hi = min(idss_a, -vp_v / rs_ohm)

    def f(x: float) -> float:
        return x - idss_a * (1.0 + x * rs_ohm / vp_v) ** 2

    # f(lo) = -IDSS < 0 and f(hi) >= 0 bracket the single physical root.
    for _ in range(max_iterations):
        if hi - lo <= tol_a:
            break
        mid = (lo + hi) / 2.0
        if f(mid) < 0.0:
            lo = mid
        else:
            hi = mid

    idq_a = (lo + hi) / 2.0
    vgsq_v = -idq_a * rs_ohm
    vdsq_v = vdd_v - idq_a * (rd_ohm + rs_ohm)

    vds_limit_v = vgsq_v - vp_v
    saturation_ok = vdsq_v >= vds_limit_v - 1e-9

    residual_shockley_a = abs(
        idq_a - idss_a * (1.0 - vgsq_v / vp_v) ** 2
    )
    residual_selfbias_v = abs(vgsq_v + idq_a * rs_ohm)

    if saturation_ok:
        status = "OK"
        message = "Saturation condition satisfied: VDSQ >= VGSQ - VP"
    else:
        status = "WARNING_MODEL_NOT_APPLICABLE"
        message = (
            "VDSQ < VGSQ - VP; computed values are candidates from the "
            "saturation equations, NOT a valid Q-point"
        )

    return {
        "idq_a": idq_a,
        "vgsq_v": vgsq_v,
        "vdsq_v": vdsq_v,
        "status": status,
        "saturation_ok": saturation_ok,
        "vds_limit_v": vds_limit_v,
        "residual_shockley_a": residual_shockley_a,
        "residual_selfbias_v": residual_selfbias_v,
        "message": message,
    }
