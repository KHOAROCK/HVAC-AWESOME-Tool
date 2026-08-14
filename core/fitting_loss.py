"""
fitting_loss.py — Engine tính trở lực cục bộ phụ kiện ống gió
Nguồn: KS. Vương Cam / ASHRAE Duct Fitting Database v6.0
Phương pháp: Nội suy tuyến tính từ bảng kinh nghiệm (Quick Loss mode)
"""
from __future__ import annotations
import math
from data.experience_tables import (
    Q_POINTS, SUPPLY_FITTING_PA, RETURN_FITTING_PA,
    FIXED_LOSSES, SAFETY_FACTOR, SYSTEM_FITTING_MAP, FITTING_DISPLAY_NAMES,
)


# ─────────────────────────────────────────────────────────────
# HELPERS
# ─────────────────────────────────────────────────────────────

def _interp(q_m3h: float, fitting_key: str, system: str) -> float | None:
    """
    Nội suy tuyến tính tổn thất (Pa) cho 1 fitting tại lưu lượng Q (m³/h).
    Trả về None nếu không có dữ liệu tại điểm Q đó.

    Args:
        q_m3h:      Lưu lượng m³/h (sẽ clamp 250–6000)
        fitting_key:Tên fitting (key trong SUPPLY_FITTING_PA / RETURN_FITTING_PA)
        system:     'supply' | 'return' | 'exhaust'

    Returns:
        Pa loss per 1 unit of that fitting, hoặc None
    """
    table = SYSTEM_FITTING_MAP.get(system, SUPPLY_FITTING_PA)
    if fitting_key not in table:
        return None

    pa_vals = table[fitting_key]
    q = max(Q_POINTS[0], min(Q_POINTS[-1], q_m3h))   # clamp 250–6000

    # Tìm khoảng nội suy
    for i in range(len(Q_POINTS) - 1):
        q_lo, q_hi = Q_POINTS[i], Q_POINTS[i + 1]
        if q_lo <= q <= q_hi:
            pa_lo, pa_hi = pa_vals[i], pa_vals[i + 1]
            if pa_lo is None or pa_hi is None:
                return None
            # Nội suy tuyến tính
            return pa_lo + (pa_hi - pa_lo) * (q - q_lo) / (q_hi - q_lo)

    # Đúng điểm cuối
    return pa_vals[-1]


# ─────────────────────────────────────────────────────────────
# PUBLIC API
# ─────────────────────────────────────────────────────────────

def calc_fitting_loss(
    q_m3h: float,
    fittings: dict[str, int],
    system: str = "supply",
) -> dict:
    """
    Tính tổng trở lực cục bộ (Pa) của danh sách fitting tại lưu lượng Q.

    Args:
        q_m3h:    Lưu lượng đoạn ống (m³/h)
        fittings: dict {fitting_key: quantity} — số lượng từng loại phụ kiện
        system:   'supply' | 'return' | 'exhaust'

    Returns:
        {
          "total_pa": float,
          "breakdown": [{"key", "name", "qty", "pa_each", "pa_total", "warning"}],
          "clamped":   bool — True nếu Q bị clamp ra ngoài vùng bảng tra
        }
    """
    clamped = q_m3h < Q_POINTS[0] or q_m3h > Q_POINTS[-1]
    total = 0.0
    breakdown = []

    for key, qty in fittings.items():
        if qty <= 0:
            continue
        pa_each = _interp(q_m3h, key, system)
        warning = None
        if pa_each is None:
            warning = "Không có dữ liệu kinh nghiệm tại Q này — hãy dùng Manual DFDB"
            pa_each = 0.0
        pa_sub = pa_each * qty
        total += pa_sub
        breakdown.append({
            "key":      key,
            "name":     FITTING_DISPLAY_NAMES.get(key, key),
            "qty":      qty,
            "pa_each":  pa_each,
            "pa_total": pa_sub,
            "warning":  warning,
        })

    return {"total_pa": total, "breakdown": breakdown, "clamped": clamped}


def calc_flex_duct_loss(length_m: float) -> float:
    """Trở lực ống mềm: 4.5 Pa/m (trung bình 4–5 Pa/m)."""
    return length_m * FIXED_LOSSES["ong_mem_pa_per_m"]


def calc_fixed_terminal_loss(n_terminals: int = 1) -> float:
    """Trở lực miệng gió + OBD: 25 Pa mỗi miệng."""
    return n_terminals * FIXED_LOSSES["mieng_gio_obd"]


def calc_branch_pressure(
    segments: list[dict],
    system: str = "supply",
) -> dict:
    """
    Tính tổng tổn thất áp suất (Pa) của một nhánh ống gió.

    Mỗi segment cần có:
        - friction_pa_m  (float): Trở lực ma sát Pa/m (từ DuctSolver)
        - length_m       (float): Chiều dài đoạn ống (m)
        - fittings       (dict):  {fitting_key: qty} — Quick Loss
        - flex_length_m  (float): Chiều dài ống mềm (m) — mặc định 0
        - q_m3h          (float): Lưu lượng m³/h — dùng để tra bảng fitting

    Returns:
        {
          "dp_friction_pa": float,
          "dp_local_pa":    float,
          "dp_fixed_pa":    float,
          "dp_subtotal_pa": float,
          "dp_design_pa":   float — sau khi nhân hệ số dự phòng
          "safety_factor":  float
        }
    """
    dp_friction = 0.0
    dp_local    = 0.0
    dp_fixed    = 0.0

    for seg in segments:
        l = seg.get("length_m", 0.0)
        dp_friction += seg.get("friction_pa_m", 0.0) * l

        q = seg.get("q_m3h", 0.0)
        fit_result = calc_fitting_loss(q, seg.get("fittings", {}), system)
        dp_local += fit_result["total_pa"]

        flex_l = seg.get("flex_length_m", 0.0)
        dp_fixed += calc_flex_duct_loss(flex_l)

    dp_sub = dp_friction + dp_local + dp_fixed
    sf = SAFETY_FACTOR.get(system, 1.05)
    dp_design = dp_sub * sf

    return {
        "dp_friction_pa": round(dp_friction, 2),
        "dp_local_pa":    round(dp_local, 2),
        "dp_fixed_pa":    round(dp_fixed, 2),
        "dp_subtotal_pa": round(dp_sub, 2),
        "dp_design_pa":   round(dp_design, 2),
        "safety_factor":  sf,
    }
