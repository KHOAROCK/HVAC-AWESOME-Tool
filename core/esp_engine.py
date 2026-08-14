"""
esp_engine.py — Core ESP (External Static Pressure) calculation engine.
Supports 2 modes:
  - "quick": Interpolation từ bảng kinh nghiệm KS. Vương Cam (Pa tra sẵn)
  - "pro"  : Tính toán Co * Pv theo cơ sở dữ liệu HDP/ASHRAE
"""
from __future__ import annotations
import json, os, math
from core.physics_engine import (
    calc_velocity, calc_velocity_pressure, calc_friction_loss,
    calc_local_loss_co, velocity_warning, RHO_DEFAULT, EPS_GALV_MM
)
from data.experience_tables import (
    Q_POINTS, SUPPLY_FITTING_PA, RETURN_FITTING_PA,
    FITTING_DISPLAY_NAMES, FIXED_LOSSES, SYSTEM_FITTING_MAP
)

# ─────────────────────────────────────────────
# Load HDP database
# ─────────────────────────────────────────────
_HDP_DB: list[dict] = []


def _load_hdp_db() -> list[dict]:
    global _HDP_DB
    if _HDP_DB:
        return _HDP_DB
    path = os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        "data", "hdp_practical.json"
    )
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    _HDP_DB = data.get("fittings", [])
    return _HDP_DB


def get_hdp_db() -> list[dict]:
    return _load_hdp_db()


def get_hdp_fitting(hdp_id: str) -> dict | None:
    for item in _load_hdp_db():
        if item.get("id") == hdp_id:
            return item
    return None


# ─────────────────────────────────────────────
# Quick mode: nội suy bảng Vương Cam
# ─────────────────────────────────────────────

def _interp_quick(q_m3h: float, fitting_key: str, system: str) -> float | None:
    table = SYSTEM_FITTING_MAP.get(system, SUPPLY_FITTING_PA)
    if fitting_key not in table:
        return None
    pa_vals = table[fitting_key]
    q = max(Q_POINTS[0], min(Q_POINTS[-1], q_m3h))
    for i in range(len(Q_POINTS) - 1):
        q_lo, q_hi = Q_POINTS[i], Q_POINTS[i + 1]
        if q_lo <= q <= q_hi:
            pa_lo, pa_hi = pa_vals[i], pa_vals[i + 1]
            if pa_lo is None or pa_hi is None:
                return None
            return pa_lo + (pa_hi - pa_lo) * (q - q_lo) / (q_hi - q_lo)
    return pa_vals[-1]


# ─────────────────────────────────────────────
# Safe value helpers
# ─────────────────────────────────────────────

def _safe_float(v, default=0.0) -> float:
    try:
        if v is None:
            return default
        f = float(v)
        if math.isnan(f) or math.isinf(f):
            return default
        return f
    except Exception:
        return default


def _safe_int(v, default=1) -> int:
    try:
        if v is None:
            return default
        f = float(v)
        if math.isnan(f) or math.isinf(f):
            return default
        return int(f)
    except Exception:
        return default


def _clean_emoji(text: str) -> str:
    """Loại bỏ emoji để lấy tên thuần cho báo cáo chuyên nghiệp."""
    # Giữ lại các ký tự chữ, số, khoảng trắng và các ký tự kỹ thuật cơ bản
    return "".join(c for c in text if ord(c) < 128 or c.isalnum() or c.isspace() or c in "()-/.").strip()


# ─────────────────────────────────────────────
# Row calculator
# ─────────────────────────────────────────────

def calculate_row(row: dict, mode: str = "pro", system: str = "supply",
                  rho: float = RHO_DEFAULT, unit_friction: float = 1.0) -> dict:
    q      = _safe_float(row.get("q_m3h"), 0.0)
    w      = _safe_float(row.get("w_mm"), 0.0)
    h      = _safe_float(row.get("h_mm"), 0.0)
    d      = _safe_float(row.get("d_mm"), 0.0)
    length = _safe_float(row.get("length_m"), 0.0)
    qty    = max(1, _safe_int(row.get("qty"), 1))

    # Note: physics_engine sử dụng d_mm > 0 để xác định ống tròn
    v  = calc_velocity(q, w, h, d)
    pv = calc_velocity_pressure(v, rho)

    item_key = row.get("item_key", "") or ""
    if not isinstance(item_key, str):
        item_key = ""
    clean_id = item_key.split(" | ")[0] if " | " in item_key else item_key

    # 1. Tính Trở lực cục bộ (Local Loss)
    local_pa = 0.0
    manual_pa = _safe_float(row.get("manual_pa"), 0.0)

    if manual_pa > 0:
        # Ưu tiên nhập tay nhân với số lượng
        local_pa = manual_pa * qty
    elif mode == "quick":
        # Tra bảng nội suy
        pa_each = _interp_quick(q, clean_id, system)
        if pa_each is not None:
            local_pa = pa_each * qty
        elif clean_id in FIXED_LOSSES:
            val = FIXED_LOSSES[clean_id]
            # Nếu là loại tính theo mét (ống mềm)
            if clean_id in ["ong_mem_pa_per_m"]:
                local_pa = val * length * qty
            elif clean_id != "straight_duct":
                local_pa = val * qty
    else:  # mode == "pro"
        # Thử tra nhanh trước
        pa_each = _interp_quick(q, clean_id, system)
        if pa_each is not None:
            local_pa = pa_each * qty
        else:
            fitting = get_hdp_fitting(clean_id)
            if fitting:
                cat = fitting.get("category", "")
                fixed_dp = fitting.get("fixed_dP", None)
                co = fitting.get("Co", None)
                if cat == "duct" and fitting.get("id") == "HDP-48":
                    # Flexible duct fixed loss (4.5 Pa/m)
                    local_pa = 4.5 * length * qty
                elif fixed_dp is not None:
                    local_pa = fixed_dp * qty
                elif co is not None:
                    local_pa = calc_local_loss_co(co, v, rho) * qty

    # 2. Tính Trở lực ma sát (Friction Loss)
    friction_pa = 0.0
    dp_per_m = 0.0
    is_fast_straight = (clean_id == "straight_duct")
    
    if is_fast_straight:
        dp_per_m = unit_friction
        friction_pa = dp_per_m * length * qty
    elif length > 0 and q > 0:
        single_friction, dp_per_m = calc_friction_loss(q, w, h, length, d, EPS_GALV_MM, rho)
        friction_pa = single_friction * qty

    # 3. Xử lý Mô tả thông minh
    user_desc = str(row.get("description") or "").strip()
    fitting_display = ""
    if clean_id in FITTING_DISPLAY_NAMES:
        fitting_display = _clean_emoji(FITTING_DISPLAY_NAMES[clean_id])
    elif mode == "pro":
        f = get_hdp_fitting(clean_id)
        if f:
            fitting_display = f.get("description", "")
            
    final_desc = user_desc if user_desc else fitting_display

    # 4. Tổng hợp
    total_pa = round(friction_pa + local_pa, 2)
    warn     = velocity_warning(v, is_main=True)

    return {
        **row,
        "final_description": final_desc,
        "velocity_ms": round(v, 2),
        "pv_pa":       round(pv, 2),
        "dp_per_m":    round(dp_per_m, 2),
        "friction_pa": round(friction_pa, 2),
        "local_pa":    round(local_pa, 2),
        "total_pa":    total_pa,
        "warning":     warn,
    }


def calculate_table(rows: list[dict], mode: str = "pro",
                    system: str = "supply",
                    safety_factor: float = 1.05,
                    rho: float = RHO_DEFAULT,
                    unit_friction: float = 1.0) -> dict:
    """
    Tính toán cho toàn bộ bảng (một hệ thống).
    """
    computed       = [calculate_row(r, mode, system, rho, unit_friction) for r in rows]
    total_friction = sum(r["friction_pa"] for r in computed)
    total_local    = sum(r["local_pa"]    for r in computed)
    subtotal       = total_friction + total_local
    design_esp     = round(subtotal * safety_factor, 2)

    return {
        "rows":              computed,
        "total_friction_pa": round(total_friction, 2),
        "total_local_pa":    round(total_local, 2),
        "subtotal_pa":       round(subtotal, 2),
        "safety_factor":     safety_factor,
        "design_esp_pa":     design_esp,
    }


# ─────────────────────────────────────────────
# Helpers for UI
# ─────────────────────────────────────────────

def get_hdp_options() -> list[str]:
    db = _load_hdp_db()
    return [f"{item['id']} | {item['description']}" for item in db]


def get_quick_options(system: str = "supply") -> list[str]:
    table = SYSTEM_FITTING_MAP.get(system, SUPPLY_FITTING_PA)
    fittings = [f"{k} | {FITTING_DISPLAY_NAMES.get(k, k)}" for k in table.keys()]
    fixed    = [f"{k} | {FITTING_DISPLAY_NAMES.get(k, k)}" for k in FIXED_LOSSES.keys()]
    # Remove duplicates if any
    seen = set()
    result = []
    for opt in fittings + fixed:
        if opt not in seen:
            result.append(opt)
            seen.add(opt)
    return result
