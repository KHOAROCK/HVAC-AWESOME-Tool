"""
Phase 3 - Psychrometric Design Workflow utilities.

This module adds an HVAC air-side DESIGN MODE on top of the existing
psychrometric calculator and chart visualizer.

Main features:

1. RSHF / ESHF / GSHF calculation.
2. ADP search on saturation curve using python-hvac AirConditioningProcess.
3. Supply-air state from ADP and coil bypass factor BF.
4. Required supply dry-air mass flow from room sensible load.
5. One-stage AC process workflow:
   Outdoor + Return -> Mixed -> Coil -> Supply -> Room.
6. Optional Streamlit tab renderer.

Important constraint:

This module does NOT re-implement humid-air property equations.
Humid-air states and process heat calculations are delegated to:

    - hvac.fluids.HumidAir
    - hvac.air_conditioning.core.process.AirConditioningProcess
    - utils.psychrometric_engine where available
    - utils.psychrometric_chart where available

Expected project structure:

    project_root/
        app.py
        utils/
            psychrometric_engine.py
            psychrometric_chart.py
            psychrometric_design.py   <-- this file
        Repositories/
            python-hvac/
                hvac/

Suggested UI integration:

    from utils.psychrometric_design import render_design_process_tab

    with tab5:
        render_design_process_tab()
"""

from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


def _ensure_python_hvac_on_path() -> None:
    """Ensure local python-hvac repository can be imported."""
    current_file = Path(__file__).resolve()
    project_root = current_file.parents[1]
    hvac_repo = project_root / "Repositories" / "python-hvac"
    if hvac_repo.exists() and str(hvac_repo) not in sys.path:
        sys.path.insert(0, str(hvac_repo))


_ensure_python_hvac_on_path()

from hvac import Quantity  # noqa: E402
from hvac.fluids import HumidAir  # noqa: E402
from hvac.air_conditioning.core.process import AirConditioningProcess  # noqa: E402

Q_ = Quantity


class PsychrometricDesignError(ValueError):
    """Raised when design-mode inputs or calculations are invalid."""


def _safe_float(value: Any, label: str = "value") -> float:
    try:
        number = float(value)
    except Exception as exc:
        raise PsychrometricDesignError(f"Invalid numeric {label}: {value}") from exc
    if math.isnan(number) or math.isinf(number):
        raise PsychrometricDesignError(f"Invalid numeric {label}: {value}")
    return number


def _positive(value: Any, label: str) -> float:
    number = _safe_float(value, label)
    if number <= 0:
        raise PsychrometricDesignError(f"{label} must be greater than 0.")
    return number


def _non_negative(value: Any, label: str) -> float:
    number = _safe_float(value, label)
    if number < 0:
        raise PsychrometricDesignError(f"{label} must be greater than or equal to 0.")
    return number


def _q_to_float(qty: Any, unit: str) -> float:
    return float(qty.to(unit).m)


def _quantity(value: float, unit: str):
    return Q_(float(value), unit)


def create_air_state(
    mode: str,
    values: Dict[str, float],
    pressure_pa: Optional[float] = None,
) -> HumidAir:
    """
    Create HumidAir state.

    Prefer utils.psychrometric_engine.create_air_state if available,
    otherwise use a local thin HumidAir wrapper.
    """
    try:
        from utils.psychrometric_engine import create_air_state as engine_create_air_state

        return engine_create_air_state(mode=mode, values=values, pressure_pa=pressure_pa)
    except Exception:
        kwargs: Dict[str, Any] = {}
        if pressure_pa is not None:
            kwargs["P"] = Q_(_positive(pressure_pa, "Atmospheric pressure"), "Pa")

        if mode == "TDB_RH":
            rh = _safe_float(values.get("RH"), "RH")
            if rh < 0 or rh > 100:
                raise PsychrometricDesignError("Relative humidity must be between 0 and 100%.")
            kwargs.update({
                "Tdb": Q_(_safe_float(values.get("Tdb"), "Tdb"), "degC"),
                "RH": Q_(rh, "pct"),
            })
        elif mode == "TDB_W":
            w = _non_negative(values.get("W"), "Humidity ratio")
            kwargs.update({
                "Tdb": Q_(_safe_float(values.get("Tdb"), "Tdb"), "degC"),
                "W": Q_(w, "g/kg"),
            })
        else:
            raise PsychrometricDesignError(f"Unsupported state mode in design fallback: {mode}")

        air = HumidAir(**kwargs)
        _ = air.W.to("g/kg").m
        _ = air.h.to("kJ/kg").m
        return air


def get_air_properties(air: HumidAir) -> Dict[str, float]:
    """Get primitive dict from HumidAir, preferring existing engine helper."""
    try:
        from utils.psychrometric_engine import get_air_properties as engine_get_air_properties

        return engine_get_air_properties(air)
    except Exception:
        return {
            "Tdb_C": _q_to_float(air.Tdb, "degC"),
            "Twb_C": _q_to_float(air.Twb, "degC"),
            "Tdp_C": _q_to_float(air.Tdp, "degC"),
            "RH_pct": _q_to_float(air.RH, "pct"),
            "W_g_per_kg": _q_to_float(air.W, "g/kg"),
            "W_kg_per_kg": _q_to_float(air.W, "kg/kg"),
            "h_kJ_per_kg": _q_to_float(air.h, "kJ/kg"),
            "rho_kg_per_m3": _q_to_float(air.rho, "kg/m**3"),
            "v_m3_per_kg": _q_to_float(air.v, "m**3/kg"),
            "P_Pa": _q_to_float(air.P, "Pa"),
        }


def airflow_to_mass_flow(air: HumidAir, value: float, unit: str):
    """Convert airflow to dry-air mass flow, preferring existing engine helper."""
    try:
        from utils.psychrometric_engine import airflow_to_mass_flow as engine_airflow_to_mass_flow

        return engine_airflow_to_mass_flow(air=air, value=value, unit=unit)
    except Exception:
        value = _positive(value, "Airflow")
        if unit == "kg/hr":
            return Q_(value, "kg/hr")
        if unit == "kg/s":
            return Q_(value, "kg/s")
        if unit == "m3/hr":
            return Q_(value, "m**3/hr") * air.rho
        if unit == "m3/s":
            return Q_(value, "m**3/s") * air.rho
        if unit == "L/s":
            return Q_(value, "liter/second") * air.rho
        if unit == "CFM":
            return Q_(value, "ft**3/min") * air.rho
        raise PsychrometricDesignError(f"Unsupported airflow unit: {unit}")


def state_from_props_dict(props: Dict[str, float], pressure_pa: Optional[float] = None) -> HumidAir:
    """Create HumidAir from a properties dict containing Tdb_C and W_g_per_kg."""
    return create_air_state(
        mode="TDB_W",
        values={
            "Tdb": props["Tdb_C"],
            "W": props["W_g_per_kg"],
        },
        pressure_pa=pressure_pa or props.get("P_Pa"),
    )


def saturated_air_at_tdb(tdb_C: float, pressure_pa: Optional[float] = None) -> HumidAir:
    """Create saturated humid air at a given dry-bulb temperature."""
    return create_air_state(
        mode="TDB_RH",
        values={"Tdb": tdb_C, "RH": 100.0},
        pressure_pa=pressure_pa,
    )


def process_loads_per_kg_s(air_in: HumidAir, air_out: HumidAir) -> Dict[str, float]:
    """
    Calculate process loads for 1 kg/s dry-air flow.

    Returns positive magnitudes for total, sensible and latent components.
    """
    process = AirConditioningProcess(
        air_in=air_in,
        air_out=air_out,
        m_da=Q_(1.0, "kg/s"),
    )
    q_total_raw = _q_to_float(process.Q, "kW")
    q_sensible_raw = _q_to_float(process.Q_sen, "kW")
    try:
        q_latent_raw = _q_to_float(process.Q_lat, "kW")
    except Exception:
        q_latent_raw = q_total_raw - q_sensible_raw

    q_total = abs(q_total_raw)
    q_sensible = abs(q_sensible_raw)
    q_latent = abs(q_latent_raw)
    shr = q_sensible / q_total if q_total > 0 else float("nan")
    return {
        "q_total_kW_per_kg_s": q_total,
        "q_sensible_kW_per_kg_s": q_sensible,
        "q_latent_kW_per_kg_s": q_latent,
        "q_total_raw_kW_per_kg_s": q_total_raw,
        "q_sensible_raw_kW_per_kg_s": q_sensible_raw,
        "q_latent_raw_kW_per_kg_s": q_latent_raw,
        "shr": shr,
    }


def calculate_shf_values(
    room_sensible_kw: float,
    room_latent_kw: float,
    outdoor_air_sensible_kw: float = 0.0,
    outdoor_air_latent_kw: float = 0.0,
    bypass_factor: float = 0.1,
) -> Dict[str, float]:
    """
    Calculate RSHF, ESHF and GSHF.

    Definitions used here:

    RSHF = RSH / (RSH + RLH)
    ESHF = (RSH + BF * OASH) / [(RSH + BF * OASH) + (RLH + BF * OALH)]
    GSHF = (RSH + OASH) / [(RSH + OASH) + (RLH + OALH)]

    This matches the common one-stage AC workflow where bypassed outdoor-air
    load contributes to the effective room sensible/latent balance.
    """
    rsh = _non_negative(room_sensible_kw, "Room sensible load")
    rlh = _non_negative(room_latent_kw, "Room latent load")
    oash = _non_negative(outdoor_air_sensible_kw, "Outdoor-air sensible load")
    oalh = _non_negative(outdoor_air_latent_kw, "Outdoor-air latent load")
    bf = _safe_float(bypass_factor, "Bypass factor")
    if bf < 0 or bf > 1:
        raise PsychrometricDesignError("Bypass factor must be between 0 and 1.")

    room_total = rsh + rlh
    effective_sensible = rsh + bf * oash
    effective_latent = rlh + bf * oalh
    effective_total = effective_sensible + effective_latent
    grand_sensible = rsh + oash
    grand_latent = rlh + oalh
    grand_total = grand_sensible + grand_latent

    return {
        "RSHF": rsh / room_total if room_total > 0 else float("nan"),
        "ESHF": effective_sensible / effective_total if effective_total > 0 else float("nan"),
        "GSHF": grand_sensible / grand_total if grand_total > 0 else float("nan"),
        "room_total_kw": room_total,
        "effective_sensible_kw": effective_sensible,
        "effective_latent_kw": effective_latent,
        "effective_total_kw": effective_total,
        "grand_sensible_kw": grand_sensible,
        "grand_latent_kw": grand_latent,
        "grand_total_kw": grand_total,
    }


def estimate_outdoor_air_loads(
    outdoor_air: HumidAir,
    room_air: HumidAir,
    outdoor_airflow_value: float,
    outdoor_airflow_unit: str = "m3/hr",
) -> Dict[str, float]:
    """
    Estimate outdoor-air sensible/latent loads relative to room air.

    The process is evaluated from outdoor air to room air with the outdoor
    dry-air mass flow. Positive values are returned as magnitudes.
    """
    m_da = airflow_to_mass_flow(outdoor_air, outdoor_airflow_value, outdoor_airflow_unit)
    process = AirConditioningProcess(
        air_in=outdoor_air,
        air_out=room_air,
        m_da=m_da,
    )
    q_total = abs(_q_to_float(process.Q, "kW"))
    q_sensible = abs(_q_to_float(process.Q_sen, "kW"))
    try:
        q_latent = abs(_q_to_float(process.Q_lat, "kW"))
    except Exception:
        q_latent = max(q_total - q_sensible, 0.0)
    return {
        "outdoor_air_total_kw": q_total,
        "outdoor_air_sensible_kw": q_sensible,
        "outdoor_air_latent_kw": q_latent,
        "outdoor_air_m_da_kg_s": _q_to_float(m_da, "kg/s"),
        "outdoor_air_m_da_kg_hr": _q_to_float(m_da, "kg/hr"),
    }


def _shr_between_room_and_saturated_adp(
    room_air: HumidAir,
    adp_tdb_C: float,
    pressure_pa: Optional[float] = None,
) -> float:
    """SHR of process between room air and saturated ADP candidate."""
    adp_air = saturated_air_at_tdb(adp_tdb_C, pressure_pa)
    loads = process_loads_per_kg_s(room_air, adp_air)
    return loads["shr"]


def find_adp_from_shf(
    room_air: HumidAir,
    target_shf: float,
    pressure_pa: Optional[float] = None,
    t_min_C: float = -5.0,
    max_iter: int = 80,
    tolerance: float = 1e-4,
) -> Dict[str, Any]:
    """
    Find Apparatus Dew Point (ADP) on saturation curve from target SHF.

    The solver scans the saturation curve and then refines the best bracket.
    It uses AirConditioningProcess for SHR evaluation, so psychrometric heat
    calculations remain delegated to python-hvac.
    """
    target = _safe_float(target_shf, "target_shf")
    if target <= 0 or target >= 1:
        raise PsychrometricDesignError("Target SHF must be between 0 and 1, exclusive.")

    room_tdb = _q_to_float(room_air.Tdb, "degC")
    room_tdp = _q_to_float(room_air.Tdp, "degC")
    high = min(room_tdp - 0.01, room_tdb - 0.01)
    low = min(t_min_C, high - 1.0)

    # Scan first because SHR monotonicity may vary slightly with library details.
    candidates: List[Tuple[float, float, float]] = []
    n_scan = 240
    for i in range(n_scan + 1):
        t = low + (high - low) * i / n_scan
        try:
            shr = _shr_between_room_and_saturated_adp(room_air, t, pressure_pa)
            if not math.isnan(shr) and not math.isinf(shr):
                candidates.append((abs(shr - target), t, shr))
        except Exception:
            continue

    if not candidates:
        raise PsychrometricDesignError("Could not evaluate ADP candidates on saturation curve.")

    candidates.sort(key=lambda item: item[0])
    best_error, best_t, best_shr = candidates[0]

    # Try to find a sign-change bracket around the target for bisection.
    bracket: Optional[Tuple[float, float]] = None
    sorted_by_t = sorted(candidates, key=lambda item: item[1])
    for a, b in zip(sorted_by_t[:-1], sorted_by_t[1:]):
        _, t1, shr1 = a
        _, t2, shr2 = b
        f1 = shr1 - target
        f2 = shr2 - target
        if f1 == 0:
            bracket = (t1, t1)
            break
        if f1 * f2 <= 0:
            bracket = (t1, t2)
            break

    if bracket is not None:
        lo, hi = bracket
        if lo == hi:
            best_t = lo
            best_shr = target
        else:
            f_lo = _shr_between_room_and_saturated_adp(room_air, lo, pressure_pa) - target
            for _ in range(max_iter):
                mid = (lo + hi) / 2.0
                shr_mid = _shr_between_room_and_saturated_adp(room_air, mid, pressure_pa)
                f_mid = shr_mid - target
                if abs(f_mid) < tolerance:
                    best_t = mid
                    best_shr = shr_mid
                    break
                if f_lo * f_mid <= 0:
                    hi = mid
                else:
                    lo = mid
                    f_lo = f_mid
                best_t = (lo + hi) / 2.0
                best_shr = _shr_between_room_and_saturated_adp(room_air, best_t, pressure_pa)

    adp_air = saturated_air_at_tdb(best_t, pressure_pa)
    adp_props = get_air_properties(adp_air)
    return {
        "adp_air": adp_air,
        "adp": adp_props,
        "target_shf": target,
        "solved_shf": best_shr,
        "shf_error": best_shr - target,
        "solver_abs_error": abs(best_shr - target),
    }


def calculate_supply_from_adp_bf(
    room_air: HumidAir,
    adp_air: HumidAir,
    bypass_factor: float,
    pressure_pa: Optional[float] = None,
) -> Dict[str, Any]:
    """
    Calculate supply air state from ADP and bypass factor.

    Leaving/supply condition is approximated as a bypass/contact mixture:

        T_supply = T_adp + BF * (T_room - T_adp)
        W_supply = W_adp + BF * (W_room - W_adp)

    The resulting state is created using HumidAir(Tdb, W), not manual RH/h.
    """
    bf = _safe_float(bypass_factor, "Bypass factor")
    if bf < 0 or bf > 1:
        raise PsychrometricDesignError("Bypass factor must be between 0 and 1.")

    t_room = _q_to_float(room_air.Tdb, "degC")
    t_adp = _q_to_float(adp_air.Tdb, "degC")
    w_room = _q_to_float(room_air.W, "g/kg")
    w_adp = _q_to_float(adp_air.W, "g/kg")

    t_supply = t_adp + bf * (t_room - t_adp)
    w_supply = w_adp + bf * (w_room - w_adp)

    supply_air = create_air_state(
        mode="TDB_W",
        values={"Tdb": t_supply, "W": w_supply},
        pressure_pa=pressure_pa,
    )
    return {
        "supply_air": supply_air,
        "supply": get_air_properties(supply_air),
        "bypass_factor": bf,
    }


def calculate_required_supply_airflow(
    room_air: HumidAir,
    supply_air: HumidAir,
    room_sensible_kw: float,
) -> Dict[str, float]:
    """
    Calculate required supply dry-air mass flow from room sensible load.

    AirConditioningProcess is evaluated for 1 kg/s from supply to room.
    Required m_da = room_sensible_kw / sensible_capacity_per_kg_s.
    """
    rsh = _positive(room_sensible_kw, "Room sensible load")
    unit_loads = process_loads_per_kg_s(supply_air, room_air)
    q_sensible_per_kg_s = unit_loads["q_sensible_kW_per_kg_s"]
    if q_sensible_per_kg_s <= 0:
        raise PsychrometricDesignError("Supply-to-room sensible capacity is not positive.")

    m_da_kg_s = rsh / q_sensible_per_kg_s
    m_da = Q_(m_da_kg_s, "kg/s")
    room_density = room_air.rho
    supply_density = supply_air.rho

    return {
        "supply_m_da_kg_s": m_da_kg_s,
        "supply_m_da_kg_hr": _q_to_float(m_da, "kg/hr"),
        "supply_volume_flow_at_supply_m3_hr": _q_to_float(m_da / supply_density, "m**3/hr"),
        "supply_volume_flow_at_room_m3_hr": _q_to_float(m_da / room_density, "m**3/hr"),
        "supply_volume_flow_at_supply_L_s": _q_to_float(m_da / supply_density, "liter/second"),
        "sensible_capacity_per_kg_s": q_sensible_per_kg_s,
        "total_capacity_per_kg_s_room_process": unit_loads["q_total_kW_per_kg_s"],
        "room_process_shr_check": unit_loads["shr"],
    }


def calculate_coil_performance(
    mixed_air: HumidAir,
    supply_air: HumidAir,
    m_da_kg_s: float,
) -> Dict[str, float]:
    """Calculate coil performance from mixed air to supply air."""
    m_da = Q_(_positive(m_da_kg_s, "Dry-air mass flow"), "kg/s")
    process = AirConditioningProcess(
        air_in=mixed_air,
        air_out=supply_air,
        m_da=m_da,
    )
    q_total_raw = _q_to_float(process.Q, "kW")
    q_sensible_raw = _q_to_float(process.Q_sen, "kW")
    try:
        q_latent_raw = _q_to_float(process.Q_lat, "kW")
    except Exception:
        q_latent_raw = q_total_raw - q_sensible_raw

    w_in = _q_to_float(mixed_air.W, "kg/kg")
    w_out = _q_to_float(supply_air.W, "kg/kg")
    delta_w = w_in - w_out
    condensate_kg_s = _q_to_float(m_da, "kg/s") * max(delta_w, 0.0)

    q_total = abs(q_total_raw)
    q_sensible = abs(q_sensible_raw)
    q_latent = abs(q_latent_raw)
    return {
        "coil_total_kW": q_total,
        "coil_sensible_kW": q_sensible,
        "coil_latent_kW": q_latent,
        "coil_total_kW_raw": q_total_raw,
        "coil_sensible_kW_raw": q_sensible_raw,
        "coil_latent_kW_raw": q_latent_raw,
        "coil_SHR": q_sensible / q_total if q_total > 0 else float("nan"),
        "coil_delta_W_g_per_kg": delta_w * 1000.0,
        "coil_condensate_kg_s": condensate_kg_s,
        "coil_condensate_kg_hr": condensate_kg_s * 3600.0,
    }


def calculate_one_stage_design_process(
    outdoor_tdb_C: float,
    outdoor_rh_pct: float,
    room_tdb_C: float,
    room_rh_pct: float,
    room_sensible_kw: float,
    room_latent_kw: float,
    bypass_factor: float,
    outdoor_airflow_value: float,
    return_airflow_value: float,
    airflow_unit: str = "m3/hr",
    pressure_pa: Optional[float] = 101325.0,
    outdoor_air_sensible_kw: Optional[float] = None,
    outdoor_air_latent_kw: Optional[float] = None,
) -> Dict[str, Any]:
    """
    Full one-stage air-conditioning design workflow.

    Inputs:
        Outdoor state, room state, room loads, BF, outdoor/return airflow.

    Outputs:
        O/R/M/ADP/S states, SHF values, required supply airflow,
        coil load, condensate and chart-ready point/line dictionaries.
    """
    outdoor_air = create_air_state(
        "TDB_RH",
        {"Tdb": outdoor_tdb_C, "RH": outdoor_rh_pct},
        pressure_pa=pressure_pa,
    )
    room_air = create_air_state(
        "TDB_RH",
        {"Tdb": room_tdb_C, "RH": room_rh_pct},
        pressure_pa=pressure_pa,
    )

    # Use existing engine mixing workflow if available.
    try:
        from utils.psychrometric_engine import calculate_mixing

        mix_result = calculate_mixing(
            stream1_state={"Tdb": outdoor_tdb_C, "RH": outdoor_rh_pct},
            stream2_state={"Tdb": room_tdb_C, "RH": room_rh_pct},
            flow1_value=outdoor_airflow_value,
            flow2_value=return_airflow_value,
            flow1_unit=airflow_unit,
            flow2_unit=airflow_unit,
            pressure_pa=pressure_pa,
        )
        mixed_props = mix_result["mixed_air"]
        mixed_air = state_from_props_dict(mixed_props, pressure_pa=pressure_pa)
        mixing_summary = mix_result
    except Exception as exc:
        raise PsychrometricDesignError(
            "calculate_mixing from utils.psychrometric_engine is required for full design workflow. "
            f"Original error: {exc}"
        ) from exc

    # Outdoor-air load can be user-specified or estimated from OA -> room process.
    oa_loads = estimate_outdoor_air_loads(
        outdoor_air=outdoor_air,
        room_air=room_air,
        outdoor_airflow_value=outdoor_airflow_value,
        outdoor_airflow_unit=airflow_unit,
    )
    oash = oa_loads["outdoor_air_sensible_kw"] if outdoor_air_sensible_kw is None else _non_negative(outdoor_air_sensible_kw, "Outdoor-air sensible load")
    oalh = oa_loads["outdoor_air_latent_kw"] if outdoor_air_latent_kw is None else _non_negative(outdoor_air_latent_kw, "Outdoor-air latent load")

    shf = calculate_shf_values(
        room_sensible_kw=room_sensible_kw,
        room_latent_kw=room_latent_kw,
        outdoor_air_sensible_kw=oash,
        outdoor_air_latent_kw=oalh,
        bypass_factor=bypass_factor,
    )

    adp_result = find_adp_from_shf(
        room_air=room_air,
        target_shf=shf["ESHF"],
        pressure_pa=pressure_pa,
    )
    supply_result = calculate_supply_from_adp_bf(
        room_air=room_air,
        adp_air=adp_result["adp_air"],
        bypass_factor=bypass_factor,
        pressure_pa=pressure_pa,
    )
    supply_air = supply_result["supply_air"]

    airflow_result = calculate_required_supply_airflow(
        room_air=room_air,
        supply_air=supply_air,
        room_sensible_kw=room_sensible_kw,
    )

    coil_result = calculate_coil_performance(
        mixed_air=mixed_air,
        supply_air=supply_air,
        m_da_kg_s=airflow_result["supply_m_da_kg_s"],
    )

    points = {
        "O Outdoor": get_air_properties(outdoor_air),
        "R Room": get_air_properties(room_air),
        "M Mixed": mixed_props,
        "ADP": adp_result["adp"],
        "S Supply": supply_result["supply"],
    }
    processes = [
        ("O Outdoor", "M Mixed", "Mixing"),
        ("R Room", "M Mixed", "Return"),
        ("M Mixed", "ADP", f"GSHF={shf['GSHF']:.3f}"),
        ("R Room", "ADP", f"ESHF={shf['ESHF']:.3f}"),
        ("M Mixed", "S Supply", "Coil"),
        ("S Supply", "R Room", f"RSHF={shf['RSHF']:.3f}"),
    ]

    warnings = get_design_warnings(
        shf=shf,
        adp_result=adp_result,
        supply_result=supply_result,
        airflow_result=airflow_result,
        coil_result=coil_result,
        room_props=points["R Room"],
    )

    return {
        "outdoor": points["O Outdoor"],
        "room": points["R Room"],
        "mixed": points["M Mixed"],
        "adp": points["ADP"],
        "supply": points["S Supply"],
        "shf": shf,
        "outdoor_air_loads": oa_loads,
        "outdoor_air_sensible_used_kw": oash,
        "outdoor_air_latent_used_kw": oalh,
        "adp_solver": {
            "target_shf": adp_result["target_shf"],
            "solved_shf": adp_result["solved_shf"],
            "shf_error": adp_result["shf_error"],
            "solver_abs_error": adp_result["solver_abs_error"],
        },
        "airflow": airflow_result,
        "coil": coil_result,
        "mixing": mixing_summary,
        "chart_points": points,
        "chart_processes": processes,
        "warnings": warnings,
    }


def get_design_warnings(
    shf: Dict[str, float],
    adp_result: Dict[str, Any],
    supply_result: Dict[str, Any],
    airflow_result: Dict[str, float],
    coil_result: Dict[str, float],
    room_props: Dict[str, float],
) -> List[str]:
    """Generate soft warnings for design process results."""
    warnings: List[str] = []

    for key in ("RSHF", "ESHF", "GSHF"):
        value = shf.get(key)
        if value is not None:
            try:
                if value <= 0 or value >= 1:
                    warnings.append(f"{key} is outside the usual 0–1 range. Review loads.")
            except Exception:
                pass

    if adp_result.get("solver_abs_error", 0.0) > 0.01:
        warnings.append("ADP solver error is relatively high. Review ESHF and room condition.")

    supply = supply_result.get("supply", {})
    room_t = room_props.get("Tdb_C")
    supply_t = supply.get("Tdb_C")
    supply_rh = supply.get("RH_pct")
    if room_t is not None and supply_t is not None:
        delta_t = room_t - supply_t
        if delta_t <= 0:
            warnings.append("Supply air is not colder than room air.")
        elif delta_t > 12:
            warnings.append("Room-to-supply temperature difference is high. Check comfort/draft risk.")

    if supply_rh is not None and supply_rh < 80:
        warnings.append("Supply RH is below 80%. Coil leaving air is often near saturation.")

    if coil_result.get("coil_delta_W_g_per_kg", 0.0) < 0:
        warnings.append("Coil outlet humidity ratio is higher than inlet. Inputs may be inconsistent.")

    if airflow_result.get("supply_volume_flow_at_supply_m3_hr", 0.0) <= 0:
        warnings.append("Supply airflow is not positive.")

    return warnings


def render_design_process_tab() -> None:
    """Optional Streamlit tab for Phase 3 design workflow."""
    import streamlit as st

    st.subheader("🧭 Design Mode: RSHF / ESHF / ADP / Supply Air")
    st.caption(
        "One-stage AC design workflow. Psychrometric properties and process loads are delegated to python-hvac."
    )

    with st.form("design_process_form"):
        st.markdown("#### Outdoor and Room Conditions")
        c1, c2, c3, c4 = st.columns(4)
        with c1:
            outdoor_tdb = st.number_input("Outdoor Tdb [°C]", value=34.2, step=0.5, format="%.2f")
        with c2:
            outdoor_rh = st.number_input("Outdoor RH [%]", min_value=0.0, max_value=100.0, value=73.4, step=1.0, format="%.2f")
        with c3:
            room_tdb = st.number_input("Room Tdb [°C]", value=25.0, step=0.5, format="%.2f")
        with c4:
            room_rh = st.number_input("Room RH [%]", min_value=0.0, max_value=100.0, value=65.0, step=1.0, format="%.2f")

        st.markdown("#### Loads and Coil")
        l1, l2, l3, l4 = st.columns(4)
        with l1:
            rsh = st.number_input("Room Sensible Load RSH [kW]", min_value=0.0, value=25.0, step=1.0, format="%.2f")
        with l2:
            rlh = st.number_input("Room Latent Load RLH [kW]", min_value=0.0, value=5.0, step=0.5, format="%.2f")
        with l3:
            bf = st.number_input("Bypass Factor BF [-]", min_value=0.0, max_value=1.0, value=0.10, step=0.01, format="%.3f")
        with l4:
            pressure = st.number_input("Pressure [Pa]", min_value=50000.0, max_value=120000.0, value=101325.0, step=100.0, format="%.0f")

        st.markdown("#### Air Mixing")
        f1, f2, f3 = st.columns(3)
        with f1:
            outdoor_flow = st.number_input("Outdoor Airflow", min_value=0.0, value=1000.0, step=100.0, format="%.2f")
        with f2:
            return_flow = st.number_input("Return Airflow", min_value=0.0, value=3000.0, step=100.0, format="%.2f")
        with f3:
            airflow_unit = st.selectbox("Airflow Unit", options=["m3/hr", "m3/s", "L/s", "CFM", "kg/hr", "kg/s"], index=0)

        use_manual_oa_load = st.checkbox("Manually enter outdoor-air load components", value=False)
        manual_oash = None
        manual_oalh = None
        if use_manual_oa_load:
            oa1, oa2 = st.columns(2)
            with oa1:
                manual_oash = st.number_input("Outdoor-air Sensible Load [kW]", min_value=0.0, value=8.0, step=0.5, format="%.2f")
            with oa2:
                manual_oalh = st.number_input("Outdoor-air Latent Load [kW]", min_value=0.0, value=10.0, step=0.5, format="%.2f")

        draw_chart = st.checkbox("Draw psychrometric chart", value=True)
        submitted = st.form_submit_button("Run Design Mode", width='stretch')

    if not submitted:
        return

    try:
        result = calculate_one_stage_design_process(
            outdoor_tdb_C=outdoor_tdb,
            outdoor_rh_pct=outdoor_rh,
            room_tdb_C=room_tdb,
            room_rh_pct=room_rh,
            room_sensible_kw=rsh,
            room_latent_kw=rlh,
            bypass_factor=bf,
            outdoor_airflow_value=outdoor_flow,
            return_airflow_value=return_flow,
            airflow_unit=airflow_unit,
            pressure_pa=pressure,
            outdoor_air_sensible_kw=manual_oash,
            outdoor_air_latent_kw=manual_oalh,
        )

        for warning in result.get("warnings", []):
            st.warning(warning)

        st.markdown("### Design Factors")
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("RSHF", f"{result['shf']['RSHF']:.3f}")
        m2.metric("ESHF", f"{result['shf']['ESHF']:.3f}")
        m3.metric("GSHF", f"{result['shf']['GSHF']:.3f}")
        m4.metric("BF", f"{bf:.3f}")

        st.markdown("### Key Results")
        k1, k2, k3, k4 = st.columns(4)
        k1.metric("ADP", f"{result['adp']['Tdb_C']:.2f} °C")
        k2.metric("Supply Tdb", f"{result['supply']['Tdb_C']:.2f} °C")
        k3.metric("Supply RH", f"{result['supply']['RH_pct']:.1f} %")
        k4.metric("Supply Flow", f"{result['airflow']['supply_volume_flow_at_supply_m3_hr']:.0f} m³/hr")

        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Coil Total", f"{result['coil']['coil_total_kW']:.2f} kW")
        c2.metric("Coil Sensible", f"{result['coil']['coil_sensible_kW']:.2f} kW")
        c3.metric("Coil Latent", f"{result['coil']['coil_latent_kW']:.2f} kW")
        c4.metric("Condensate", f"{result['coil']['coil_condensate_kg_hr']:.2f} kg/hr")

        if draw_chart:
            try:
                from utils.psychrometric_chart import plot_psychrometric_chart

                fig = plot_psychrometric_chart(
                    pressure_pa=pressure,
                    t_min_C=0.0,
                    t_max_C=50.0,
                    w_max_g_per_kg=max(35.0, result["outdoor"].get("W_g_per_kg", 0.0) + 5.0),
                    points=result["chart_points"],
                    processes=result["chart_processes"],
                    title="Psychrometric Chart - Design Mode",
                )
                # Add a design summary box on the chart
                shf_txt = (
                    f"<b>RSHF:</b> {result['shf']['RSHF']:.3f}<br>"
                    f"<b>ESHF:</b> {result['shf']['ESHF']:.3f}<br>"
                    f"<b>GSHF:</b> {result['shf']['GSHF']:.3f}<br>"
                    f"<b>BF:</b> {bf:.3f}"
                )
                fig.add_annotation(
                    x=0.02, y=0.98,
                    xref='paper', yref='paper',
                    text=shf_txt,
                    showarrow=False,
                    font=dict(size=11, color="#e2e8f0"),
                    bgcolor="#1e293b",
                    bordercolor="#334155",
                    borderwidth=1,
                    borderpad=8,
                    xanchor='left', yanchor='top',
                    align='left',
                    opacity=0.9
                )
                st.plotly_chart(
                    fig, 
                    use_container_width=True, 
                    config={'scrollZoom': False, 'displayModeBar': True}
                )
            except Exception as exc:
                st.warning("Could not draw chart. Details: " + str(exc))

        with st.expander("State properties"):
            st.json({
                "outdoor": result["outdoor"],
                "room": result["room"],
                "mixed": result["mixed"],
                "adp": result["adp"],
                "supply": result["supply"],
            })

        with st.expander("Raw design result"):
            st.json(result)

    except PsychrometricDesignError as exc:
        st.error(str(exc))
    except Exception as exc:
        st.error("Could not run design mode. Please check the inputs and existing engine files.")
        with st.expander("Error details"):
            st.code(str(exc))
