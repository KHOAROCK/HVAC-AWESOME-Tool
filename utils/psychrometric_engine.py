from __future__ import annotations
import math
import sys
from pathlib import Path
from typing import Any, Dict, Optional

def _ensure_python_hvac_on_path() -> None:
    """
    Ensure local python-hvac repository can be imported.
    """
    current_file = Path(__file__).resolve()
    # utils -> 01.DUCT_CALCULATOR -> Projects -> 05_MEP
    project_root = current_file.parents[3] 
    hvac_repo = project_root / "Repositories" / "python-hvac"
    
    if hvac_repo.exists() and str(hvac_repo) not in sys.path:
        sys.path.insert(0, str(hvac_repo))

_ensure_python_hvac_on_path()

from hvac import Quantity
from hvac.fluids import HumidAir
from hvac.air_conditioning.core.process import (
    AirStream,
    AdiabaticMixing,
    AirConditioningProcess,
)

Q_ = Quantity

SUPPORTED_STATE_MODES = {
    "TDB_RH": "Dry Bulb + Relative Humidity",
    "TDB_TWB": "Dry Bulb + Wet Bulb",
    "TDB_TDP": "Dry Bulb + Dew Point",
    "TDB_W": "Dry Bulb + Humidity Ratio",
}

SUPPORTED_FLOW_UNITS = [
    "kg/hr",
    "kg/s",
    "m3/hr",
    "m3/s",
    "L/s",
    "CFM",
]

class PsychrometricInputError(ValueError):
    """Raised when psychrometric input values are invalid."""
    pass

def _safe_float(value: Any) -> float:
    try:
        number = float(value)
    except Exception as exc:
        raise PsychrometricInputError(f"Invalid numeric value: {value}") from exc
    if math.isnan(number) or math.isinf(number):
        raise PsychrometricInputError(f"Invalid numeric value: {value}")
    return number

def _quantity_to_float(qty: Any, unit: str, decimals: Optional[int] = None) -> float:
    value = qty.to(unit).m
    value = float(value)
    if decimals is not None:
        value = round(value, decimals)
    return value

def validate_relative_humidity(rh_pct: float) -> None:
    rh_pct = _safe_float(rh_pct)
    if rh_pct < 0 or rh_pct > 100:
        raise PsychrometricInputError("Relative Humidity must be between 0 and 100%.")

def validate_positive(value: float, label: str) -> None:
    value = _safe_float(value)
    if value <= 0:
        raise PsychrometricInputError(f"{label} must be greater than 0.")

def create_air_state(
    mode: str,
    values: Dict[str, float],
    pressure_pa: Optional[float] = None,
) -> HumidAir:
    if mode not in SUPPORTED_STATE_MODES:
        raise PsychrometricInputError(f"Unsupported air state mode: {mode}")
    
    kwargs: Dict[str, Any] = {}
    if pressure_pa is not None:
        validate_positive(pressure_pa, "Atmospheric pressure")
        kwargs["P"] = Q_(_safe_float(pressure_pa), "Pa")

    if mode == "TDB_RH":
        tdb = _safe_float(values.get("Tdb"))
        rh = _safe_float(values.get("RH"))
        validate_relative_humidity(rh)
        kwargs.update({"Tdb": Q_(tdb, "degC"), "RH": Q_(rh, "pct")})
    elif mode == "TDB_TWB":
        tdb = _safe_float(values.get("Tdb"))
        twb = _safe_float(values.get("Twb"))
        kwargs.update({"Tdb": Q_(tdb, "degC"), "Twb": Q_(twb, "degC")})
    elif mode == "TDB_TDP":
        tdb = _safe_float(values.get("Tdb"))
        tdp = _safe_float(values.get("Tdp"))
        kwargs.update({"Tdb": Q_(tdb, "degC"), "Tdp": Q_(tdp, "degC")})
    elif mode == "TDB_W":
        tdb = _safe_float(values.get("Tdb"))
        w = _safe_float(values.get("W"))
        if w < 0:
            raise PsychrometricInputError("Humidity Ratio must be greater than or equal to 0 g/kg.")
        kwargs.update({"Tdb": Q_(tdb, "degC"), "W": Q_(w, "g/kg")})

    air = HumidAir(**kwargs)
    _assert_valid_air_state(air)
    return air

def _assert_valid_air_state(air: HumidAir) -> None:
    try:
        props_to_check = [
            air.Tdb.to("degC").m,
            air.Twb.to("degC").m,
            air.Tdp.to("degC").m,
            air.RH.to("pct").m,
            air.W.to("g/kg").m,
            air.h.to("kJ/kg").m,
            air.rho.to("kg/m**3").m,
        ]
        for value in props_to_check:
            if math.isnan(float(value)) or math.isinf(float(value)):
                raise PsychrometricInputError("Humid air state cannot be determined from the given inputs.")
    except Exception as exc:
        raise PsychrometricInputError(f"Psychrometric calculation error: {str(exc)}")

def get_air_properties(air: HumidAir) -> Dict[str, float]:
    _assert_valid_air_state(air)
    return {
        "Tdb_C": _quantity_to_float(air.Tdb, "degC"),
        "Twb_C": _quantity_to_float(air.Twb, "degC"),
        "Tdp_C": _quantity_to_float(air.Tdp, "degC"),
        "RH_pct": _quantity_to_float(air.RH, "pct"),
        "W_g_per_kg": _quantity_to_float(air.W, "g/kg"),
        "W_kg_per_kg": _quantity_to_float(air.W, "kg/kg"),
        "h_kJ_per_kg": _quantity_to_float(air.h, "kJ/kg"),
        "rho_kg_per_m3": _quantity_to_float(air.rho, "kg/m**3"),
        "v_m3_per_kg": _quantity_to_float(air.v, "m**3/kg"),
        "cp_kJ_per_kgK": _quantity_to_float(air.cp, "kJ/kg/K"),
        "Pw_Pa": _quantity_to_float(air.Pw, "Pa"),
        "mu_Pa_s": _quantity_to_float(air.mu, "Pa*s"),
        "k_W_per_mK": _quantity_to_float(air.k, "W/m/K"),
        "P_Pa": _quantity_to_float(air.P, "Pa"),
    }

def calculate_single_state(mode: str, values: Dict[str, float], pressure_pa: Optional[float] = None) -> Dict[str, float]:
    air = create_air_state(mode=mode, values=values, pressure_pa=pressure_pa)
    return get_air_properties(air)

def airflow_to_mass_flow(air: HumidAir, value: float, unit: str) -> Quantity:
    value = _safe_float(value)
    validate_positive(value, "Airflow")
    if unit == "kg/hr": return Q_(value, "kg/hr")
    if unit == "kg/s": return Q_(value, "kg/s")
    if unit == "m3/hr": return Q_(value, "m**3/hr") * air.rho
    if unit == "m3/s": return Q_(value, "m**3/s") * air.rho
    if unit == "L/s": return Q_(value, "liter/second") * air.rho
    if unit == "CFM": return Q_(value, "ft**3/min") * air.rho
    raise PsychrometricInputError(f"Unsupported airflow unit: {unit}")

def calculate_mixing(stream1_state: Dict[str, float], stream2_state: Dict[str, float], flow1_value: float, flow2_value: float, flow1_unit: str = "m3/hr", flow2_unit: str = "m3/hr", pressure_pa: Optional[float] = None) -> Dict[str, Any]:
    air1 = create_air_state(mode="TDB_RH", values={"Tdb": stream1_state["Tdb"], "RH": stream1_state["RH"]}, pressure_pa=pressure_pa)
    air2 = create_air_state(mode="TDB_RH", values={"Tdb": stream2_state["Tdb"], "RH": stream2_state["RH"]}, pressure_pa=pressure_pa)
    m_da_1 = airflow_to_mass_flow(air1, flow1_value, flow1_unit)
    m_da_2 = airflow_to_mass_flow(air2, flow2_value, flow2_unit)
    
    stream1 = AirStream(state=air1, m_da=m_da_1)
    stream2 = AirStream(state=air2, m_da=m_da_2)
    mixing = AdiabaticMixing(in1=stream1, in2=stream2)
    mixed_air = mixing.stream_out.state
    
    m1_kg_hr = _quantity_to_float(m_da_1, "kg/hr")
    m2_kg_hr = _quantity_to_float(m_da_2, "kg/hr")
    m_total_kg_hr = m1_kg_hr + m2_kg_hr
    
    return {
        "stream_1": get_air_properties(air1),
        "stream_2": get_air_properties(air2),
        "mixed_air": get_air_properties(mixed_air),
        "m_da_1_kg_hr": m1_kg_hr,
        "m_da_2_kg_hr": m2_kg_hr,
        "m_da_total_kg_hr": m_total_kg_hr,
        "m_da_total_kg_s": _quantity_to_float(m_da_1 + m_da_2, "kg/s"),
        "ratio_1_pct": (m1_kg_hr / m_total_kg_hr * 100.0) if m_total_kg_hr > 0 else 0,
        "ratio_2_pct": (m2_kg_hr / m_total_kg_hr * 100.0) if m_total_kg_hr > 0 else 0,
    }

def calculate_cooling_coil(inlet_state: Dict[str, float], outlet_state: Dict[str, float], airflow_value: float, airflow_unit: str = "m3/hr", pressure_pa: Optional[float] = None) -> Dict[str, Any]:
    air_in = create_air_state(mode="TDB_RH", values={"Tdb": inlet_state["Tdb"], "RH": inlet_state["RH"]}, pressure_pa=pressure_pa)
    air_out = create_air_state(mode="TDB_RH", values={"Tdb": outlet_state["Tdb"], "RH": outlet_state["RH"]}, pressure_pa=pressure_pa)
    m_da = airflow_to_mass_flow(air=air_in, value=airflow_value, unit=airflow_unit)
    
    process = AirConditioningProcess(air_in=air_in, air_out=air_out, m_da=m_da)
    q_total_kw = abs(_quantity_to_float(process.Q, "kW"))
    q_sensible_kw = abs(_quantity_to_float(process.Q_sen, "kW"))
    q_latent_kw = max(q_total_kw - q_sensible_kw, 0.0)
    
    try:
        shr = float(process.SHR.m)
    except:
        shr = q_sensible_kw / q_total_kw if q_total_kw > 0 else 0.0
        
    w_in = _quantity_to_float(air_in.W, "kg/kg")
    w_out = _quantity_to_float(air_out.W, "kg/kg")
    m_da_kg_s = _quantity_to_float(m_da, "kg/s")
    condensate_kg_hr = m_da_kg_s * max(w_in - w_out, 0.0) * 3600.0
    
    return {
        "q_total_kW": q_total_kw,
        "q_sensible_kW": q_sensible_kw,
        "q_latent_kW": q_latent_kw,
        "shr": shr,
        "condensate_kg_hr": condensate_kg_hr,
        "m_da_kg_hr": _quantity_to_float(m_da, "kg/hr"),
        "m_da_kg_s": m_da_kg_s,
        "delta_w_g_per_kg": (w_in - w_out) * 1000.0,
        "air_in": get_air_properties(air_in),
        "air_out": get_air_properties(air_out),
    }

def get_state_warnings(props: Dict[str, float]) -> list[str]:
    warnings_list = []
    rh = props.get("RH_pct", 50)
    if rh < 0 or rh > 100: warnings_list.append(f"Relative humidity ({rh:.1f}%) is outside physical limits.")
    return warnings_list

def get_cooling_coil_warnings(result: Dict[str, Any]) -> list[str]:
    warnings_list = []
    t_in = result["air_in"]["Tdb_C"]
    t_out = result["air_out"]["Tdb_C"]
    if t_out >= t_in: warnings_list.append("Outlet temperature is not lower than inlet. This is not a cooling process.")
    if result["air_out"]["RH_pct"] < 80: warnings_list.append("Outlet RH is low. Cooling coils usually produce air at 85-95% RH.")
    return warnings_list
