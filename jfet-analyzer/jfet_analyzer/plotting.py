"""Plotting helpers for JFET Analyzer.

Uses the Agg backend so figures are saved to PNG files without opening an
interactive GUI window (suitable for headless/CI runs and repeatable scripts).
"""

from __future__ import annotations

from pathlib import Path
from typing import Iterable

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402  (backend must be set first)


def save_transfer_plot(
    points: Iterable[dict],
    out_path: str | Path,
    idss_ma: float,
    vp_v: float,
    probe_vgs_v: float | None = None,
) -> Path:
    """Save the Transfer Characteristic plot ``ID (mA)`` vs ``VGS (V)``.

    Args:
        points: iterable of ``{"vgs_v": float, "id_a": float}`` curve points.
        out_path: destination PNG path. Parent directories are created if needed.
        idss_ma: saturation current in milliamperes (mA) for marking IDSS.
        vp_v: pinch-off voltage in volts (V) for marking VP.
        probe_vgs_v: optional probe VGS in volts (V). Marked on the curve only
            when ``VP <= probe_vgs_v <= 0``; otherwise ignored (no error).

    Returns:
        Path of the saved PNG file.
    """
    xs = [p["vgs_v"] for p in points]
    ys_ma = [p["id_a"] * 1000.0 for p in points]

    fig, ax = plt.subplots(figsize=(7, 4.5), dpi=100)
    ax.plot(xs, ys_ma, color="#07766e", linewidth=2, label="Shockley model")
    ax.set_xlabel("VGS (V)")
    ax.set_ylabel("ID (mA)")
    ax.set_title("N-channel JFET Transfer Characteristic (Shockley)")
    ax.grid(True, linestyle="--", alpha=0.5)
    ax.legend()

    # Reference markers: VP at (VP, 0) and IDSS at (0, IDSS).
    ax.plot([vp_v], [0.0], marker="o", color="#a65a2c", label=f"VP = {vp_v:g} V")
    ax.plot([0.0], [idss_ma], marker="s", color="#125e8d", label=f"IDSS = {idss_ma:g} mA")

    # Optional probe point: only when inside the plotted range.
    if probe_vgs_v is not None and vp_v <= probe_vgs_v <= 0.0:
        probe_id_ma = idss_ma * (1.0 - probe_vgs_v / vp_v) ** 2
        ax.plot(
            [probe_vgs_v],
            [probe_id_ma],
            marker="x",
            color="#c0392b",
            markersize=10,
            label=f"probe VGS = {probe_vgs_v:g} V",
        )

    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=120, bbox_inches="tight")
    plt.close(fig)
    return out_path
