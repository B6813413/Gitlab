"""DC self-bias solver for one N-channel JFET.

Unit contract: current mA, resistance kOhm, voltage V, so ID*RS is volts.
"""

import math

from src.jfet_model import validate_transfer_params

WARNING_STATUS = "WARNING - model not applicable"
VALID_STATUS = "valid"


def validate_bias_params(
    vdd_v: float,
    rd_kohm: float,
    rs_kohm: float,
    idss_ma: float,
    vp_v: float,
) -> None:
    """Reject supplies/resistances/devices outside this lab's model."""
    if not all(
        math.isfinite(value)
        for value in (vdd_v, rd_kohm, rs_kohm, idss_ma, vp_v)
    ):
        raise ValueError("VDD, RD, RS, IDSS and VP must be finite numbers")
    if vdd_v <= 0:
        raise ValueError("VDD must be > 0 V")
    if rd_kohm < 0:
        raise ValueError("RD must be >= 0 kohm")
    if rs_kohm <= 0:
        raise ValueError("RS must be > 0 kohm")
    validate_transfer_params(idss_ma, vp_v)


def solve_self_bias(
    vdd_v: float,
    rd_kohm: float,
    rs_kohm: float,
    idss_ma: float,
    vp_v: float,
) -> dict:
    """Return the physical self-bias Q-point and its operating-region status.

    Bisection is bounded to ID in [0, -VP/RS], which is exactly the physical
    interval VGS in [VP, 0], so the second quadratic root is never selected.
    """
    validate_bias_params(vdd_v, rd_kohm, rs_kohm, idss_ma, vp_v)

    low = 0.0
    high = -vp_v / rs_kohm

    def residual(id_ma: float) -> float:
        return idss_ma * (1.0 + id_ma * rs_kohm / vp_v) ** 2 - id_ma

    for _ in range(200):
        mid = (low + high) / 2.0
        if residual(mid) > 0.0:
            low = mid
        else:
            high = mid
        if high - low < 1e-12:
            break

    idq_ma = (low + high) / 2.0
    vgsq_v = -idq_ma * rs_kohm
    vsq_v = idq_ma * rs_kohm
    vdq_v = vdd_v - idq_ma * rd_kohm
    vdsq_v = vdd_v - idq_ma * (rd_kohm + rs_kohm)
    vds_min_v = vgsq_v - vp_v

    saturation_ok = vdsq_v >= vds_min_v - 1e-9
    if saturation_ok:
        status = VALID_STATUS
        message = "Shockley saturation model applies: VDSQ >= VGSQ - VP."
    else:
        status = WARNING_STATUS
        message = (
            f"VDSQ ({vdsq_v:.3f} V) < VGSQ - VP ({vds_min_v:.3f} V): "
            "device is outside saturation; Shockley Q-point is not applicable."
        )

    return {
        "idq_ma": idq_ma,
        "vgsq_v": vgsq_v,
        "vsq_v": vsq_v,
        "vdq_v": vdq_v,
        "vdsq_v": vdsq_v,
        "vds_min_v": vds_min_v,
        "saturation_ok": saturation_ok,
        "status": status,
        "message": message,
    }
