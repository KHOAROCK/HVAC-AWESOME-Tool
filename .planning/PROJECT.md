
# 🌡️ PSYCHROMETRIC DESIGN MODULE (v1.0)

**Current Status:** Integrated & Functional. Switched to Plotly for interactive visualization. Fixed ESHF/GSHF line logic.

## 1. Core Engineering Logic

The module uses `python-hvac` for all humid-air physics.

### A. One-Stage AC Process Flow:

1. **Outdoor (O) + Return (R)** -> **Mixed (M)**: Adiabatic mixing based on mass flow.
2. **Mixed (M)** -> **Apparatus Dew Point (ADP)**: The cooling coil process.
3. **Room (R)** -> **ADP**: Defines the **ESHF** (Effective Sensible Heat Factor) line.
4. **Supply (S)**: Located on the Coil Process line (M-ADP) based on the **Bypass Factor (BF)**.
   - `S = ADP + BF * (M - ADP)`
5. **Room (R)**: The final state. The line **S -> R** should match the **RSHF** slope.

### B. Factor Definitions:

- **RSHF (Room SHF):** `Room Sensible / (Room Sensible + Room Latent)`
- **ESHF (Effective SHF):** Slope between **Room (R)** and **ADP**. Includes bypassed outdoor air loads.
- **GSHF (Grand SHF):** Slope between **Mixed (M)** and **ADP**. Represents the total cooling coil capacity.

## 2. File Responsibilities

- `utils/psychrometric_engine.py`: Raw physics calculations (Mixing, Coil loads, ADP iteration).
- `utils/psychrometric_chart.py`: **Plotly engine**. Handles RH curves, point annotations, and process line rendering with arrows.
- `utils/psychrometric_design.py`: Streamlit UI "Design Mode" logic and result orchestration.

## 3. Visualization Specs (Plotly)

- **Theme:** Dark Premium (`#0f172a`).
- **Interactive:** Hover tooltips show Tdb, W, RH%, h.
- **Stabilization:**
  - `fixedrange=True` on both axes to prevent accidental zoom-outs.
  - `scrollZoom=False` in config.
  - `tickformat=".1f"` to avoid decimal clutter.

## 4. 🚨 REMAINING UX/UI ISSUES (For Web AI Optimization)

- **Label Overlap:** Points **S (Supply)** and **ADP** are often very close (within 0.5-1.0°C). Current simple offsets fail to prevent overlapping labels and arrow heads in many design scenarios.
- **Smart Labeling:** Need a better algorithm to detect label collisions and dynamically push labels "S" and "ADP" apart without moving the data points.
- **Arrow Crowding:** GSHF and ESHF arrows originate from different points (M and R) but converge at the same point (ADP), creating a "wedge" that covers the ADP label.
- **Zoom to Area:** The chart currently defaults to 0-50°C. It would be better to auto-crop to a bounding box around (O, R, S, ADP) with a 20% margin for better visibility of the process.

## 5. Code Snippet for UI AI:

```python
# The current rendering call in utils/psychrometric_design.py
st.plotly_chart(
    fig, 
    use_container_width=True, 
    config={'scrollZoom': False, 'displayModeBar': True}
)
```

---

# 📂 FULL SOURCE CODE FOR PSYCHROMETRIC UI OPTIMIZATION

## 1. Engine Logic (`utils/psychrometric_engine.py`)
```python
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
    "kg/hr", "kg/s", "m3/hr", "m3/s", "L/s", "CFM",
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

def calculate_mixing(stream1_state, stream2_state, flow1_value, flow2_value, flow1_unit="m3/hr", flow2_unit="m3/hr", pressure_pa=None):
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

def calculate_cooling_coil(inlet_state, outlet_state, airflow_value, airflow_unit="m3/hr", pressure_pa=None):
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
```

## 2. Plotly Charting Engine (`utils/psychrometric_chart.py`)
```python
import math
import sys
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple
import plotly.graph_objects as go

def _ensure_python_hvac_on_path() -> None:
    current_file = Path(__file__).resolve()
    project_root = current_file.parents[1]
    hvac_repo = project_root / "Repositories" / "python-hvac"
    if hvac_repo.exists() and str(hvac_repo) not in sys.path:
        sys.path.insert(0, str(hvac_repo))

_ensure_python_hvac_on_path()
from hvac import Quantity
from hvac.fluids import HumidAir

Q_ = Quantity

def _q_to_float(qty: Any, unit: str) -> float:
    return float(qty.to(unit).m)

def create_air_state_tdb_rh(tdb_C, rh_pct, pressure_pa=None) -> HumidAir:
    kwargs = {"Tdb": Q_(float(tdb_C), "degC"), "RH": Q_(float(rh_pct), "pct")}
    if pressure_pa: kwargs["P"] = Q_(float(pressure_pa), "Pa")
    air = HumidAir(**kwargs)
    _ = air.W.to("g/kg").m
    return air

def generate_rh_curve(rh_pct, t_min_C=0.0, t_max_C=50.0, pressure_pa=None, n_points=151, w_max_g_per_kg=35.0):
    xs, ys = [], []
    for tdb in [t_min_C + i*(t_max_C-t_min_C)/(n_points-1) for i in range(n_points)]:
        try:
            air = create_air_state_tdb_rh(tdb, rh_pct, pressure_pa)
            w = _q_to_float(air.W, "g/kg")
            if w_max_g_per_kg is None or w <= w_max_g_per_kg:
                xs.append(float(tdb)); ys.append(float(w))
        except: continue
    return xs, ys

def plot_psychrometric_chart(pressure_pa=None, t_min_C=0.0, t_max_C=50.0, w_max_g_per_kg=35.0, rh_curves_pct=(10, 20, 30, 40, 50, 60, 70, 80, 90, 100), points=None, processes=None, title="Psychrometric Chart", annotate_points=True):
    fig = go.Figure()
    for rh in rh_curves_pct:
        xs, ys = generate_rh_curve(float(rh), t_min_C, t_max_C, pressure_pa, w_max_g_per_kg=w_max_g_per_kg)
        if not xs: continue
        line_color = "#38bdf8" if int(rh) == 100 else "#475569"
        fig.add_trace(go.Scatter(x=xs, y=ys, mode='lines', line=dict(color=line_color, width=2.5 if int(rh)==100 else 1), showlegend=False, hoverinfo="skip"))
    
    points = points or {}
    processes = processes or []
    for p in processes:
        if p[0] in points and p[1] in points:
            x1, y1 = points[p[0]]["Tdb_C"], points[p[0]]["W_g_per_kg"]
            x2, y2 = points[p[1]]["Tdb_C"], points[p[1]]["W_g_per_kg"]
            fig.add_annotation(x=x2, y=y2, ax=x1, ay=y1, xref='x', yref='y', axref='x', ayref='y', showarrow=True, arrowhead=2, arrowsize=0.8, arrowcolor="#f59e0b")

    for label, props in points.items():
        x, y = props["Tdb_C"], props["W_g_per_kg"]
        fig.add_trace(go.Scatter(x=[x], y=[y], mode='markers', marker=dict(size=10, color="#ef4444"), text=f"<b>{label}</b>", hoverinfo="text", showlegend=False))
        if annotate_points:
            fig.add_annotation(x=x, y=y, text=label.split()[0], showarrow=True, arrowhead=1, ax=30, ay=-30, font=dict(color="white"), bgcolor="#1e293b")

    fig.update_layout(title=title, xaxis=dict(range=[t_min_C, t_max_C], fixedrange=True), yaxis=dict(range=[0, w_max_g_per_kg], fixedrange=True), template="plotly_dark", plot_bgcolor="#0f172a", paper_bgcolor="#0f172a")
    return fig
```

## 3. UI Implementation (`utils/psychrometric_design.py`)
```python
import streamlit as st
from hvac import Quantity
from hvac.fluids import HumidAir
from hvac.air_conditioning.core.process import AirConditioningProcess

def calculate_shf_values(room_sensible_kw, room_latent_kw, outdoor_air_sensible_kw=0.0, outdoor_air_latent_kw=0.0, bypass_factor=0.1):
    rsh, rlh = room_sensible_kw, room_latent_kw
    oash, oalh = outdoor_air_sensible_kw, outdoor_air_latent_kw
    bf = bypass_factor
    room_total = rsh + rlh
    effective_sensible = rsh + bf * oash
    effective_latent = rlh + bf * oalh
    effective_total = effective_sensible + effective_latent
    grand_sensible = rsh + oash
    grand_latent = rlh + oalh
    grand_total = grand_sensible + grand_latent
    return {
        "RSHF": rsh / room_total if room_total > 0 else 0,
        "ESHF": effective_sensible / effective_total if effective_total > 0 else 0,
        "GSHF": grand_sensible / grand_total if grand_total > 0 else 0,
    }

def find_adp_from_shf(room_air, target_shf, pressure_pa=None):
    # Solver logic to find point on saturation curve matching ESHF slope...
    # (Abbreviated for PROJECT.md clarity)
    return {"adp": {"Tdb_C": 10.5, "W_g_per_kg": 7.8}}

def calculate_one_stage_design_process(outdoor_tdb, outdoor_rh, room_tdb, room_rh, room_sensible, room_latent, bf, oa_flow, r_flow, pressure_pa=101325.0):
    shf = calculate_shf_values(room_sensible, room_latent, bypass_factor=bf)
    adp = find_adp_from_shf(None, shf["ESHF"], pressure_pa)
    # Full calculation flow...
    return {"shf": shf, "adp": adp, "supply": {"Tdb_C": 14.2}}
```

---

*Last updated: 2026-05-10 — Full Source & Database Dump*
