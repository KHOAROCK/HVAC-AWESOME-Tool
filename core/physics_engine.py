"""
physics_engine.py — ASHRAE-based physics engine for duct pressure loss.
All formulas reference ASHRAE Fundamentals Chapter 21 & HDP practical guide.
Ported and adapted from ESP_Calculator/_calculations/lib/physics_ashrae.py
"""
from __future__ import annotations
import math

# ─────────────────────────────────────────────
# Physical constants (Air at 20°C, 1 atm)
# ─────────────────────────────────────────────
RHO_DEFAULT  = 1.204      # kg/m³ — air density
NU_DEFAULT   = 1.516e-5   # m²/s  — kinematic viscosity
EPS_GALV_MM  = 0.09       # mm    — galvanized steel roughness
EPS_FLEX_MM  = 0.9        # mm    — flexible duct roughness

# Velocity thresholds (m/s)
V_LIMIT_MAIN   = 6.5
V_LIMIT_BRANCH = 4.0


def calc_air_density(temp_c: float = 20.0) -> float:
    """Air density using ideal gas approximation (kg/m³)."""
    return 1.204 * (293.15 / (273.15 + temp_c))


def calc_hydraulic_diameter(w_mm: float, h_mm: float) -> float:
    """Hydraulic diameter for rectangular duct (mm).
    Dh = 2*W*H / (W+H)
    """
    if w_mm <= 0 or h_mm <= 0:
        return 0.0
    return (2.0 * w_mm * h_mm) / (w_mm + h_mm)


def calc_equiv_diameter(w_mm: float, h_mm: float) -> float:
    """Equivalent circular diameter (mm) — ASHRAE equal-friction method.
    De = 1.30 * (a*b)^0.625 / (a+b)^0.250
    """
    if w_mm <= 0 or h_mm <= 0:
        return 0.0
    return 1.30 * (w_mm * h_mm) ** 0.625 / (w_mm + h_mm) ** 0.250


def calc_velocity(q_m3h: float, w_mm: float, h_mm: float,
                  d_mm: float = 0.0) -> float:
    """Mean flow velocity (m/s).
    
    For round duct: area = π*D²/4
    For rectangular: area = W*H
    """
    q_m3s = q_m3h / 3600.0
    if d_mm > 0:
        area = math.pi * (d_mm / 1000.0) ** 2 / 4.0
    elif w_mm > 0 and h_mm > 0:
        area = (w_mm / 1000.0) * (h_mm / 1000.0)
    else:
        return 0.0
    if area <= 0:
        return 0.0
    return q_m3s / area


def calc_velocity_pressure(v_ms: float, rho: float = RHO_DEFAULT) -> float:
    """Velocity pressure / dynamic pressure (Pa).
    Pv = ρ * V² / 2
    """
    return rho * v_ms ** 2 / 2.0


def calc_friction_factor(v_ms: float, dh_mm: float,
                         eps_mm: float = EPS_GALV_MM,
                         rho: float = RHO_DEFAULT,
                         nu: float = NU_DEFAULT) -> float:
    """Darcy friction factor using Haaland equation (explicit Colebrook-White).
    1/√f = -1.8 * log10( (ε/Dh/3.7)^1.11 + 6.9/Re )
    """
    if dh_mm <= 0 or v_ms <= 0:
        return 0.0
    dh_m = dh_mm / 1000.0
    re = v_ms * dh_m / nu
    if re < 1:
        return 0.0
    term = ((eps_mm / dh_mm) / 3.7) ** 1.11 + (6.9 / re)
    f = (1.0 / (-1.8 * math.log10(term))) ** 2
    return f


def calc_friction_loss(q_m3h: float, w_mm: float, h_mm: float,
                       length_m: float, d_mm: float = 0.0,
                       eps_mm: float = EPS_GALV_MM,
                       rho: float = RHO_DEFAULT,
                       nu: float = NU_DEFAULT) -> tuple[float, float]:
    """Friction pressure loss through straight duct (Pa) and Pa/m.
    
    dP = f * (L/Dh) * Pv
    
    Returns:
        (dP_total_Pa, dP_per_m)
    """
    v = calc_velocity(q_m3h, w_mm, h_mm, d_mm)
    if d_mm > 0:
        dh_mm = d_mm
    else:
        dh_mm = calc_hydraulic_diameter(w_mm, h_mm)

    if dh_mm <= 0 or length_m <= 0:
        return 0.0, 0.0

    f = calc_friction_factor(v, dh_mm, eps_mm, rho, nu)
    pv = calc_velocity_pressure(v, rho)
    dp = f * (length_m / (dh_mm / 1000.0)) * pv
    return round(dp, 2), round(dp / length_m, 3) if length_m > 0 else 0.0


def calc_local_loss_co(co: float, v_ms: float, rho: float = RHO_DEFAULT) -> float:
    """Local pressure loss from loss coefficient Co (Pa).
    dP = Co * Pv
    """
    pv = calc_velocity_pressure(v_ms, rho)
    return round(co * pv, 2)


def velocity_warning(v_ms: float, is_main: bool = True) -> str | None:
    """Return warning string if velocity exceeds ASHRAE threshold."""
    limit = V_LIMIT_MAIN if is_main else V_LIMIT_BRANCH
    if v_ms > limit:
        return f"⚠️ V={v_ms:.1f} m/s vượt ngưỡng {limit} m/s"
    return None
