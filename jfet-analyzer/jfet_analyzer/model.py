"""Transfer Characteristic model for N-channel JFET (Shockley equation).

All calculation functions here are pure functions that receive SI units
(idss_a in A, vp_v/vgs_v in V) and return dict results.  They never print
and never read CLI arguments.  The CLI layer (cli.py) owns unit conversion
and output text.
"""

from __future__ import annotations

import math


def validate_device_params(idss_a: float, vp_v: float) -> None:
    """Validate device parameters in SI units.

    Raises:
        ValueError: if any parameter is non-finite, IDSS <= 0, or VP >= 0.
    """
    if not math.isfinite(idss_a):
        raise ValueError("IDSS must be a finite number")
    if idss_a <= 0.0:
        raise ValueError("IDSS must be > 0")
    if not math.isfinite(vp_v):
        raise ValueError("VP must be a finite number")
    if vp_v >= 0.0:
        raise ValueError("VP must be < 0 for N-channel JFET")


def transfer_id(idss_a: float, vp_v: float, vgs_v: float) -> dict:
    """Compute drain current for a given gate-source voltage.

    Args:
        idss_a: Saturation current in amperes (A), must be > 0.
        vp_v: Pinch-off voltage in volts (V), must be < 0 for N-channel JFET.
        vgs_v: Gate-source voltage in volts (V).

    Returns:
        dict with keys:
            id_a: Drain current in amperes (A), or None in MODEL_LIMIT.
            status: "OK", "CUTOFF", or "MODEL_LIMIT".
            message: human-readable explanation in English.
    """
    validate_device_params(idss_a, vp_v)

    if not math.isfinite(vgs_v):
        raise ValueError("VGS must be a finite number")

    if vgs_v <= vp_v:
        return {
            "id_a": 0.0,
            "status": "CUTOFF",
            "message": f"VGS ({vgs_v:.6g} V) <= VP ({vp_v:.6g} V): cutoff, ID = 0",
        }

    if vgs_v > 0.0:
        return {
            "id_a": None,
            "status": "MODEL_LIMIT",
            "message": f"VGS ({vgs_v:.6g} V) > 0 V: outside the V_P <= V_GS <= 0 model range",
        }

    id_a = idss_a * (1.0 - vgs_v / vp_v) ** 2
    return {
        "id_a": id_a,
        "status": "OK",
        "message": "Shockley equation valid in the V_P <= V_GS <= 0 range",
    }


def generate_curve(idss_a: float, vp_v: float, n_points: int = 201) -> list[dict]:
    """Generate curve data points from VP to 0 V inclusive.

    Args:
        idss_a: Saturation current in amperes (A), must be > 0.
        vp_v: Pinch-off voltage in volts (V), must be < 0.
        n_points: number of points (must be >= 2).

    Returns:
        list of {"vgs_v": float, "id_a": float}, length n_points, evenly
        spaced from vp_v to 0.0 inclusive.

    Raises:
        ValueError: if n_points < 2.
    """
    validate_device_params(idss_a, vp_v)

    if not isinstance(n_points, int) or n_points < 2:
        raise ValueError("n_points must be an integer >= 2")

    points: list[dict] = []
    for i in range(n_points):
        vgs_i = vp_v + i * (0.0 - vp_v) / (n_points - 1)
        point = transfer_id(idss_a, vp_v, vgs_i)
        points.append({"vgs_v": vgs_i, "id_a": point["id_a"]})
    return points
