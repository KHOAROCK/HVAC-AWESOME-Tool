"""
Psychrometric chart plotting utilities for Streamlit / HVAC design workflow using Plotly.

This module intentionally DOES NOT re-implement psychrometric physics.
All humid-air properties used for plotting are delegated to the local
python-hvac library:

    - hvac.fluids.HumidAir
    - hvac.Quantity
"""

from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

import plotly.graph_objects as go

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

Q_ = Quantity


class PsychrometricChartError(ValueError):
    """Raised when the chart cannot be generated from given inputs."""


def _safe_float(value: Any, label: str = "value") -> float:
    try:
        number = float(value)
    except Exception as exc:
        raise PsychrometricChartError(f"Invalid numeric {label}: {value}") from exc
    if math.isnan(number) or math.isinf(number):
        raise PsychrometricChartError(f"Invalid numeric {label}: {value}")
    return number


def _q_to_float(qty: Any, unit: str) -> float:
    return float(qty.to(unit).m)


def create_air_state_tdb_rh(
    tdb_C: float,
    rh_pct: float,
    pressure_pa: Optional[float] = None,
) -> HumidAir:
    """Create a HumidAir state from dry-bulb temperature and RH."""
    tdb_C = _safe_float(tdb_C, "Tdb_C")
    rh_pct = _safe_float(rh_pct, "RH_pct")
    if rh_pct < 0 or rh_pct > 100:
        raise PsychrometricChartError("Relative humidity must be between 0 and 100%.")

    kwargs: Dict[str, Any] = {
        "Tdb": Q_(tdb_C, "degC"),
        "RH": Q_(rh_pct, "pct"),
    }
    if pressure_pa is not None:
        pressure_pa = _safe_float(pressure_pa, "pressure_pa")
        if pressure_pa <= 0:
            raise PsychrometricChartError("Atmospheric pressure must be positive.")
        kwargs["P"] = Q_(pressure_pa, "Pa")

    air = HumidAir(**kwargs)
    # Force early evaluation so invalid states fail here.
    _ = air.W.to("g/kg").m
    _ = air.h.to("kJ/kg").m
    return air


def air_to_props(air: HumidAir) -> Dict[str, float]:
    """Convert HumidAir object to primitive dict for plotting / UI."""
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


def state_props_from_tdb_rh(
    tdb_C: float,
    rh_pct: float,
    pressure_pa: Optional[float] = None,
) -> Dict[str, float]:
    """Convenience helper: Tdb/RH -> properties dict."""
    return air_to_props(create_air_state_tdb_rh(tdb_C, rh_pct, pressure_pa))


def _linspace(start: float, stop: float, count: int) -> List[float]:
    if count <= 1:
        return [float(start)]
    step = (stop - start) / (count - 1)
    return [start + i * step for i in range(count)]


def generate_rh_curve(
    rh_pct: float,
    t_min_C: float = 0.0,
    t_max_C: float = 50.0,
    pressure_pa: Optional[float] = None,
    n_points: int = 151,
    w_max_g_per_kg: Optional[float] = 35.0,
) -> Tuple[List[float], List[float]]:
    """
    Generate one RH curve by repeatedly calling HumidAir.

    Returns:
        x_tdb_C, y_W_g_per_kg
    """
    xs: List[float] = []
    ys: List[float] = []
    for tdb in _linspace(t_min_C, t_max_C, n_points):
        try:
            air = create_air_state_tdb_rh(tdb, rh_pct, pressure_pa)
            w = _q_to_float(air.W, "g/kg")
            if w_max_g_per_kg is None or w <= w_max_g_per_kg:
                xs.append(float(tdb))
                ys.append(float(w))
        except Exception:
            # Skip points outside valid humid-air region.
            continue
    return xs, ys


def _extract_point_xy(props: Dict[str, Any]) -> Tuple[float, float]:
    """Extract chart x/y from a property dict."""
    if "Tdb_C" not in props or "W_g_per_kg" not in props:
        raise PsychrometricChartError(
            "Each point must contain 'Tdb_C' and 'W_g_per_kg'. "
            "Use get_air_properties(...) or state_props_from_tdb_rh(...)."
        )
    return _safe_float(props["Tdb_C"], "Tdb_C"), _safe_float(props["W_g_per_kg"], "W_g_per_kg")


def _format_point_label(label: str, props: Dict[str, Any]) -> str:
    t, w = _extract_point_xy(props)
    rh = props.get("RH_pct")
    h = props.get("h_kJ_per_kg")
    
    # HTML formatting for Plotly hover tooltips
    res = f"<b>{label}</b><br>Tdb: {t:.1f} °C<br>W: {w:.1f} g/kg"
    if rh is not None:
        res += f"<br>RH: {float(rh):.1f}%"
    if h is not None:
        res += f"<br>Enthalpy: {float(h):.1f} kJ/kg"
    return res


def plot_psychrometric_chart(
    pressure_pa: Optional[float] = None,
    t_min_C: float = 0.0,
    t_max_C: float = 50.0,
    w_max_g_per_kg: float = 35.0,
    rh_curves_pct: Sequence[int] = (10, 20, 30, 40, 50, 60, 70, 80, 90, 100),
    points: Optional[Dict[str, Dict[str, Any]]] = None,
    processes: Optional[Sequence[Tuple[str, str, str]]] = None,
    title: str = "Psychrometric Chart",
    annotate_points: bool = True,
):
    """
    Plot psychrometric chart and optional process points/lines using Plotly.

    Returns:
        plotly.graph_objects.Figure
    """
    t_min_C = _safe_float(t_min_C, "t_min_C")
    t_max_C = _safe_float(t_max_C, "t_max_C")
    w_max_g_per_kg = _safe_float(w_max_g_per_kg, "w_max_g_per_kg")
    if t_max_C <= t_min_C:
        raise PsychrometricChartError("t_max_C must be greater than t_min_C.")
    if w_max_g_per_kg <= 0:
        raise PsychrometricChartError("w_max_g_per_kg must be positive.")

    fig = go.Figure()

    # Draw RH Curves
    for rh in rh_curves_pct:
        xs, ys = generate_rh_curve(
            rh_pct=float(rh),
            t_min_C=t_min_C,
            t_max_C=t_max_C,
            pressure_pa=pressure_pa,
            w_max_g_per_kg=w_max_g_per_kg,
        )
        if not xs:
            continue
        
        # Style logic: 100% RH is highlighted, others are subtle
        line_color = "#38bdf8" if int(rh) == 100 else "#475569"
        line_width = 2.5 if int(rh) == 100 else 1.0

        fig.add_trace(go.Scatter(
            x=xs, y=ys, mode='lines',
            line=dict(color=line_color, width=line_width),
            name=f"RH {int(rh)}%",
            hoverinfo="skip",
            showlegend=False
        ))
        
        # Annotation for the curve at its end
        if len(xs) > 3:
            fig.add_annotation(
                x=xs[-1], y=ys[-1],
                text=f"{int(rh)}%",
                showarrow=False,
                font=dict(size=10, color="#94a3b8"),
                xanchor="left", yanchor="middle"
            )

    points = points or {}
    
    # Optional process lines with arrows
    processes = processes or []
    for p in processes:
        start_label, end_label = p[0], p[1]
        line_name = p[2] if len(p) > 2 else None
        
        if start_label not in points or end_label not in points:
            continue
            
        x1, y1 = _extract_point_xy(points[start_label])
        x2, y2 = _extract_point_xy(points[end_label])
        
        # Add arrow annotation directly (shows line + arrow)
        fig.add_annotation(
            x=x2, y=y2,
            ax=x1, ay=y1,
            xref='x', yref='y', axref='x', ayref='y',
            showarrow=True,
            arrowhead=2, arrowsize=0.8, arrowwidth=1.5, # Thu nhỏ mũi tên lại
            arrowcolor="#f59e0b",
        )
        
        # Add line name at midpoint
        if line_name and line_name != "none":
            mx, my = (x1 + x2) / 2, (y1 + y2) / 2
            
            # Offset the line label slightly to not sit right on the line
            fig.add_annotation(
                x=mx, y=my,
                text=f"<b>{line_name}</b>",
                showarrow=False,
                font=dict(size=9, color="#fcd34d"),
                bgcolor="#1e293b", bordercolor="#f59e0b", borderwidth=1, borderpad=2,
                opacity=0.8,
                yshift=10 # Đẩy label lên trên đường kẻ một chút
            )

    # Optional scatter points
    if points:
        pt_x, pt_y, pt_text = [], [], []
        for label, props in points.items():
            x, y = _extract_point_xy(props)
            pt_x.append(x)
            pt_y.append(y)
            pt_text.append(_format_point_label(label, props))
            
            if annotate_points:
                # Dynamic positioning logic to prevent S and ADP overlap
                ax, ay = 30, -40
                if "Supply" in label:
                    ax, ay = -40, -50 # Đẩy S xuống dưới bên trái
                elif "ADP" in label:
                    ax, ay = 40, -20  # Đẩy ADP sang phải
                elif "Mixed" in label:
                    ax, ay = -40, 40
                elif "Outdoor" in label:
                    ax, ay = 30, 30
                
                fig.add_annotation(
                    x=x, y=y,
                    text=f"<b>{label.split()[0]}</b>", 
                    showarrow=True,
                    arrowhead=1,
                    arrowsize=0.8,
                    arrowwidth=1,
                    arrowcolor="#94a3b8",
                    ax=ax, ay=ay,
                    font=dict(size=11, color="#e2e8f0"),
                    bgcolor="#1e293b",
                    bordercolor="#334155",
                    borderwidth=1,
                    borderpad=3
                )

        # Plot all points as a single scatter trace
        fig.add_trace(go.Scatter(
            x=pt_x, y=pt_y, mode='markers',
            marker=dict(size=10, color="#ef4444", line=dict(width=2, color="white")),
            text=pt_text,
            hoverinfo="text",
            name="State Points",
            showlegend=False
        ))

    fig.update_layout(
        title=dict(text=title, font=dict(size=18, color="#e2e8f0")),
        xaxis=dict(
            title="Dry-bulb temperature, Tdb [°C]", 
            range=[t_min_C, t_max_C], 
            gridcolor="#334155",
            fixedrange=True,
            tickformat=".1f"
        ),
        yaxis=dict(
            title="Humidity ratio, W [g/kg dry air]", 
            range=[0, w_max_g_per_kg], 
            gridcolor="#334155",
            fixedrange=True,
            tickformat=".1f"
        ),
        plot_bgcolor="#0f172a",
        paper_bgcolor="#0f172a",
        font=dict(color="#e2e8f0"),
        margin=dict(l=40, r=40, t=60, b=40),
        hovermode="closest",
    )

    return fig


def build_manual_process_points(
    outdoor_tdb_C: float,
    outdoor_rh_pct: float,
    room_tdb_C: float,
    room_rh_pct: float,
    supply_tdb_C: float,
    supply_rh_pct: float,
    pressure_pa: Optional[float] = None,
    mixed_props: Optional[Dict[str, float]] = None,
) -> Dict[str, Dict[str, float]]:
    """
    Build common process points for a manual AC process chart.

    If mixed_props is supplied, it will be inserted as point M.
    Otherwise only O/R/S are created.
    """
    points = {
        "O Outdoor": state_props_from_tdb_rh(outdoor_tdb_C, outdoor_rh_pct, pressure_pa),
        "R Room": state_props_from_tdb_rh(room_tdb_C, room_rh_pct, pressure_pa),
        "S Supply": state_props_from_tdb_rh(supply_tdb_C, supply_rh_pct, pressure_pa),
    }
    if mixed_props is not None:
        points["M Mixed"] = mixed_props
    return points


def default_process_lines(points: Dict[str, Dict[str, Any]]) -> List[Tuple[str, str, str]]:
    """Create default AC process lines based on available point labels."""
    labels = set(points.keys())
    lines: List[Tuple[str, str, str]] = []
    if "O Outdoor" in labels and "M Mixed" in labels:
        lines.append(("O Outdoor", "M Mixed", "Mixing"))
    if "R Room" in labels and "M Mixed" in labels:
        lines.append(("R Room", "M Mixed", "Return"))
    if "M Mixed" in labels and "S Supply" in labels:
        lines.append(("M Mixed", "S Supply", "Coil"))
    if "S Supply" in labels and "R Room" in labels:
        lines.append(("S Supply", "R Room", "Supply to Room"))
    return lines


def render_psychrometric_chart_tab() -> None:
    """
    Optional Streamlit renderer.
    """
    import streamlit as st

    st.subheader("📈 Psychrometric Chart Visualizer")
    st.caption(
        "Interactive Plotly chart. Humid-air properties are calculated by python-hvac HumidAir."
    )

    with st.form("psychrometric_chart_form"):
        st.markdown("#### Chart Range")
        c1, c2, c3, c4 = st.columns(4)
        with c1:
            t_min = st.number_input("Tdb min [°C]", value=0.0, step=1.0, format="%.1f")
        with c2:
            t_max = st.number_input("Tdb max [°C]", value=50.0, step=1.0, format="%.1f")
        with c3:
            w_max = st.number_input("W max [g/kg]", value=35.0, step=1.0, format="%.1f")
        with c4:
            pressure = st.number_input("Pressure [Pa]", value=101325.0, step=100.0, format="%.0f")

        st.markdown("#### Process Points")
        st.caption("Manual mode: enter Outdoor, Room/Return, and Supply air states.")

        o1, o2 = st.columns(2)
        with o1:
            outdoor_tdb = st.number_input("Outdoor Tdb [°C]", value=34.2, step=0.5, format="%.2f")
        with o2:
            outdoor_rh = st.number_input("Outdoor RH [%]", min_value=0.0, max_value=100.0, value=73.4, step=1.0, format="%.2f")

        r1, r2 = st.columns(2)
        with r1:
            room_tdb = st.number_input("Room/Return Tdb [°C]", value=25.0, step=0.5, format="%.2f")
        with r2:
            room_rh = st.number_input("Room/Return RH [%]", min_value=0.0, max_value=100.0, value=65.0, step=1.0, format="%.2f")

        s1, s2 = st.columns(2)
        with s1:
            supply_tdb = st.number_input("Supply Tdb [°C]", value=14.0, step=0.5, format="%.2f")
        with s2:
            supply_rh = st.number_input("Supply RH [%]", min_value=0.0, max_value=100.0, value=95.0, step=1.0, format="%.2f")

        show_mixing = st.checkbox("Calculate and show mixed air point", value=True)
        if show_mixing:
            m1, m2, m3, m4 = st.columns(4)
            with m1:
                outdoor_flow = st.number_input("Outdoor flow [m³/hr]", min_value=0.0, value=1000.0, step=100.0, format="%.1f")
            with m2:
                return_flow = st.number_input("Return flow [m³/hr]", min_value=0.0, value=3000.0, step=100.0, format="%.1f")
            with m3:
                st.write("")
            with m4:
                st.write("")

        submitted = st.form_submit_button("Draw Chart", width='stretch')

    if not submitted:
        return

    try:
        mixed_props = None
        if show_mixing:
            try:
                from utils.psychrometric_engine import calculate_mixing

                mix_result = calculate_mixing(
                    stream1_state={"Tdb": outdoor_tdb, "RH": outdoor_rh},
                    stream2_state={"Tdb": room_tdb, "RH": room_rh},
                    flow1_value=outdoor_flow,
                    flow2_value=return_flow,
                    flow1_unit="m3/hr",
                    flow2_unit="m3/hr",
                    pressure_pa=pressure,
                )
                mixed_props = mix_result["mixed_air"]
            except Exception as exc:
                st.warning(
                    "Could not call utils.psychrometric_engine.calculate_mixing. "
                    "Chart will be drawn without mixed air point. Details: " + str(exc)
                )

        points = build_manual_process_points(
            outdoor_tdb_C=outdoor_tdb,
            outdoor_rh_pct=outdoor_rh,
            room_tdb_C=room_tdb,
            room_rh_pct=room_rh,
            supply_tdb_C=supply_tdb,
            supply_rh_pct=supply_rh,
            pressure_pa=pressure,
            mixed_props=mixed_props,
        )
        lines = default_process_lines(points)

        fig = plot_psychrometric_chart(
            pressure_pa=pressure,
            t_min_C=t_min,
            t_max_C=t_max,
            w_max_g_per_kg=w_max,
            points=points,
            processes=lines,
            title="Psychrometric Chart - Manual AC Process",
        )
        
        st.plotly_chart(
            fig, 
            use_container_width=True, 
            config={'scrollZoom': False, 'displayModeBar': True}
        )

        with st.expander("Point properties"):
            st.json(points)

    except PsychrometricChartError as exc:
        st.error(str(exc))
    except Exception as exc:
        st.error("Could not draw psychrometric chart. Please check the inputs.")
        with st.expander("Error details"):
            st.code(str(exc))
