"""DC transfer model for one N-channel JFET (Shockley equation).

Unit contract: current in mA, voltage in V. VP is negative.
"""

import math
from typing import Literal


def validate_transfer_params(idss_ma: float, vp_v: float) -> None:
    """Reject device parameters outside the N-channel JFET model."""
    if not (math.isfinite(idss_ma) and math.isfinite(vp_v)):
        raise ValueError("IDSS and VP must be finite numbers")
    if idss_ma <= 0:
        raise ValueError("IDSS must be > 0 mA")
    if vp_v >= 0:
        raise ValueError("VP must be < 0 V for an N-channel JFET")


def transfer_region(vp_v: float, vgs_v: float) -> Literal["shockley", "cutoff"]:
    """Classify a gate-source voltage against the model's valid interval."""
    if vp_v >= 0:
        raise ValueError("VP must be < 0 V for an N-channel JFET")
    return "cutoff" if vgs_v <= vp_v else "shockley"


def transfer_current(idss_ma: float, vp_v: float, vgs_v: float) -> float:
    """Return ID in mA. Shockley for VP <= VGS <= 0, else cutoff or error."""
    validate_transfer_params(idss_ma, vp_v)
    if not math.isfinite(vgs_v):
        raise ValueError("VGS must be a finite number")
    if vgs_v > 0:
        raise ValueError("VGS must be <= 0 V for this lab")
    if transfer_region(vp_v, vgs_v) == "cutoff":
        return 0.0
    return idss_ma * (1.0 - vgs_v / vp_v) ** 2


def transfer_curve(
    idss_ma: float, vp_v: float, points: int = 41
) -> list[tuple[float, float]]:
    """Sample (VGS in V, ID in mA) evenly from VP to 0 V inclusive."""
    validate_transfer_params(idss_ma, vp_v)
    if points < 2:
        raise ValueError("points must be >= 2")
    step = -vp_v / (points - 1)
    samples = []
    for index in range(points):
        vgs_v = 0.0 if index == points - 1 else vp_v + index * step
        samples.append((vgs_v, transfer_current(idss_ma, vp_v, vgs_v)))
    return samples
