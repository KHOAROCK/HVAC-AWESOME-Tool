from __future__ import annotations
import streamlit as st
from utils.psychrometric_engine import (
    SUPPORTED_FLOW_UNITS,
    calculate_single_state,
    calculate_mixing,
    calculate_cooling_coil,
    get_state_warnings,
    get_cooling_coil_warnings,
    PsychrometricInputError,
)
from utils.psychrometric_chart import render_psychrometric_chart_tab
from utils.psychrometric_design import render_design_process_tab

INPUT_MODE_OPTIONS = {
    "Dry Bulb + Relative Humidity": "TDB_RH",
    "Dry Bulb + Wet Bulb": "TDB_TWB",
    "Dry Bulb + Dew Point": "TDB_TDP",
    "Dry Bulb + Humidity Ratio": "TDB_W",
}

def fmt_num(value, decimals: int = 2) -> str:
    try:
        return f"{float(value):.{decimals}f}"
    except:
        return "-"

def fmt_unit(value, unit: str, decimals: int = 2) -> str:
    try:
        return f"{float(value):.{decimals}f} {unit}"
    except:
        return f"- {unit}"

def inject_psychrometric_css() -> None:
    st.markdown("""
    <style>
    .psy-hero {
        padding: 1.5rem;
        border-radius: 15px;
        background: linear-gradient(135deg, #1e293b 0%, #0f172a 100%);
        border: 1px solid #334155;
        margin-bottom: 2rem;
    }
    .psy-hero-title {
        font-size: 1.8rem;
        font-weight: 700;
        color: #38bdf8;
        margin-bottom: 0.5rem;
    }
    .psy-hero-subtitle {
        font-size: 1rem;
        color: #94a3b8;
    }
    .stMetric {
        background: #1e293b;
        padding: 15px;
        border-radius: 10px;
        border: 1px solid #334155;
    }
    </style>
    """, unsafe_allow_html=True)

def render_hero() -> None:
    st.markdown("""
    <div class="psy-hero">
        <div class="psy-hero-title">🍃 Psychrometric Calculator</div>
        <div class="psy-hero-subtitle">
            Tính toán thông số không khí ẩm, hòa trộn gió và năng lượng Coil dựa trên thư viện <b>python-hvac</b> chuyên nghiệp.
        </div>
    </div>
    """, unsafe_allow_html=True)

def render_air_property_metrics(props: dict, title: str = "Thông số Không khí") -> None:
    st.markdown(f"#### {title}")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Nhiệt độ Khô (DB)", fmt_unit(props.get("Tdb_C"), "°C"))
    c2.metric("Nhiệt độ Ướt (WB)", fmt_unit(props.get("Twb_C"), "°C"))
    c3.metric("Điểm Sương (DP)", fmt_unit(props.get("Tdp_C"), "°C"))
    c4.metric("Độ ẩm Tương đối (RH)", fmt_unit(props.get("RH_pct"), "%", 1))

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Độ ẩm Tuyệt đối (W)", fmt_unit(props.get("W_g_per_kg"), "g/kg"))
    c2.metric("Enthalpy (h)", fmt_unit(props.get("h_kJ_per_kg"), "kJ/kg"))
    c3.metric("Khối lượng riêng (ρ)", fmt_unit(props.get("rho_kg_per_m3"), "kg/m³", 3))
    c4.metric("Thể tích riêng (v)", fmt_unit(props.get("v_m3_per_kg"), "m³/kg", 3))

def render_state_input_fields(mode_code: str, prefix: str = "") -> dict:
    values = {}
    col1, col2 = st.columns(2)
    if mode_code == "TDB_RH":
        values["Tdb"] = col1.number_input(f"Nhiệt độ Khô [°C]", value=35.0, key=f"{prefix}_tdb")
        values["RH"] = col2.number_input(f"Độ ẩm Tương đối [%]", min_value=0.0, max_value=100.0, value=50.0, key=f"{prefix}_rh")
    elif mode_code == "TDB_TWB":
        values["Tdb"] = col1.number_input(f"Nhiệt độ Khô [°C]", value=35.0, key=f"{prefix}_tdb")
        values["Twb"] = col2.number_input(f"Nhiệt độ Ướt [°C]", value=26.0, key=f"{prefix}_twb")
    elif mode_code == "TDB_TDP":
        values["Tdb"] = col1.number_input(f"Nhiệt độ Khô [°C]", value=35.0, key=f"{prefix}_tdb")
        values["Tdp"] = col2.number_input(f"Điểm Sương [°C]", value=23.0, key=f"{prefix}_tdp")
    elif mode_code == "TDB_W":
        values["Tdb"] = col1.number_input(f"Nhiệt độ Khô [°C]", value=35.0, key=f"{prefix}_tdb")
        values["W"] = col2.number_input(f"Độ ẩm Tuyệt đối [g/kg]", value=18.0, key=f"{prefix}_w")
    return values

def render_psychrometrics():
    inject_psychrometric_css()
    render_hero()

    tab1, tab2, tab3, tab4, tab5 = st.tabs(["🌡️ Tra cứu Thông số", "🔀 Hòa trộn Gió", "❄️ Tính toán Coil", "📊 Biểu đồ Psychrometric", "🧭 Design Mode"])

    with tab1:
        st.subheader("🌡️ Tra cứu Thông số Không khí")
        mode_label = st.selectbox("Chọn cặp thông số đầu vào", list(INPUT_MODE_OPTIONS.keys()))
        mode_code = INPUT_MODE_OPTIONS[mode_label]
        
        col_p1, col_p2 = st.columns([1, 2])
        use_custom_p = col_p1.checkbox("Áp suất tùy chỉnh", value=False)
        p_pa = 101325.0
        if use_custom_p:
            p_pa = col_p2.number_input("Áp suất khí quyển [Pa]", value=101325.0)
        
        inputs = render_state_input_fields(mode_code, "single")
        if st.button("Tính toán thông số", width='stretch'):
            try:
                res = calculate_single_state(mode_code, inputs, p_pa if use_custom_p else None)
                render_air_property_metrics(res)
                for w in get_state_warnings(res): st.warning(w)
            except PsychrometricInputError as e: st.error(str(e))

    with tab2:
        st.subheader("🔀 Hòa trộn luồng gió (Mixing)")
        st.markdown("#### Luồng gió 1 (Gió tươi / OA)")
        c1, c2, c3, c4 = st.columns(4)
        s1_tdb = c1.number_input("Tdb 1 [°C]", value=35.0, key="mix_s1_tdb")
        s1_rh = c2.number_input("RH 1 [%]", value=60.0, key="mix_s1_rh")
        s1_flow = c3.number_input("Lưu lượng 1", value=1000.0, key="mix_s1_flow")
        s1_unit = c4.selectbox("Đơn vị 1", SUPPORTED_FLOW_UNITS, index=2, key="mix_s1_unit")

        st.markdown("#### Luồng gió 2 (Gió hồi / RA)")
        c1, c2, c3, c4 = st.columns(4)
        s2_tdb = c1.number_input("Tdb 2 [°C]", value=25.0, key="mix_s2_tdb")
        s2_rh = c2.number_input("RH 2 [%]", value=50.0, key="mix_s2_rh")
        s2_flow = c3.number_input("Lưu lượng 2", value=3000.0, key="mix_s2_flow")
        s2_unit = c4.selectbox("Đơn vị 2", SUPPORTED_FLOW_UNITS, index=2, key="mix_s2_unit")

        if st.button("Tính hòa trộn", width='stretch'):
            try:
                res = calculate_mixing({"Tdb": s1_tdb, "RH": s1_rh}, {"Tdb": s2_tdb, "RH": s2_rh}, s1_flow, s2_flow, s1_unit, s2_unit)
                st.success("Hòa trộn thành công!")
                render_air_property_metrics(res["mixed_air"], "Thông số Gió sau Hòa trộn (MA)")
                
                st.markdown("#### Phân bổ Lưu lượng")
                cc1, cc2, cc3 = st.columns(3)
                cc1.metric("Tỉ lệ Gió 1", fmt_unit(res["ratio_1_pct"], "%"))
                cc2.metric("Tỉ lệ Gió 2", fmt_unit(res["ratio_2_pct"], "%"))
                cc3.metric("Tổng khối lượng gió", fmt_unit(res["m_da_total_kg_hr"], "kg/hr"))
            except Exception as e: st.error(f"Lỗi tính toán: {e}")

    with tab3:
        st.subheader("❄️ Tính toán công suất Coil")
        col1, col2 = st.columns(2)
        with col1:
            st.markdown("#### Trạng thái Đầu vào (Inlet)")
            in_tdb = st.number_input("Inlet Tdb [°C]", value=28.0)
            in_rh = st.number_input("Inlet RH [%]", value=60.0)
        with col2:
            st.markdown("#### Trạng thái Đầu ra (Outlet)")
            out_tdb = st.number_input("Outlet Tdb [°C]", value=14.0)
            out_rh = st.number_input("Outlet RH [%]", value=95.0)
        
        st.markdown("#### Lưu lượng Gió")
        cf1, cf2 = st.columns(2)
        flow_v = cf1.number_input("Lưu lượng gió", value=5000.0)
        flow_u = cf2.selectbox("Đơn vị lưu lượng", SUPPORTED_FLOW_UNITS, index=2, key="coil_unit")

        if st.button("Tính công suất Coil", width='stretch'):
            try:
                res = calculate_cooling_coil({"Tdb": in_tdb, "RH": in_rh}, {"Tdb": out_tdb, "RH": out_rh}, flow_v, flow_u)
                st.success("Tính toán hoàn tất!")
                
                st.markdown("#### Kết quả Năng lượng")
                r1, r2, r3, r4 = st.columns(4)
                r1.metric("Tổng công suất", fmt_unit(res["q_total_kW"], "kW"))
                r2.metric("Nhiệt hiện", fmt_unit(res["q_sensible_kW"], "kW"))
                r3.metric("Nhiệt ẩn", fmt_unit(res["q_latent_kW"], "kW"))
                r4.metric("Hệ số SHR", fmt_num(res["shr"], 3))
                
                r1, r2, r3, r4 = st.columns(4)
                r1.metric("Nước ngưng", fmt_unit(res["condensate_kg_hr"], "kg/hr"))
                r2.metric("Lưu lượng gió khô", fmt_unit(res["m_da_kg_hr"], "kg/hr"))
                r3.metric("Chênh lệch ẩm ΔW", fmt_unit(res["delta_w_g_per_kg"], "g/kg"))
                
                for w in get_cooling_coil_warnings(res): st.warning(w)
            except Exception as e: st.error(f"Lỗi: {e}")

    with tab4:
        render_psychrometric_chart_tab()

    with tab5:
        render_design_process_tab()

def render():
    render_psychrometrics()
