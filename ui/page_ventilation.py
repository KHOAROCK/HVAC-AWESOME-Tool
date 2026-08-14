"""Streamlit UI for the Ventilation Calculator module."""
from __future__ import annotations

import pandas as pd
import streamlit as st

from core.ventilation_calc import (
    calc_fresh_air_room,
    calc_people_from_density,
    calc_vot_100pct_oa,
    calc_vot_multizone_recirculating,
    calc_exhaust_space,
    ls_to_m3h,
)
from core.ventilation_db import FRESH_AIR_DB, EXHAUST_DB, EXHAUST_DB_TCVN, EZ_OPTIONS, AIR_CLASS_NOTES, AIR_CLASS_RULES


def _fmt(x, nd=2):
    try:
        return f"{float(x):,.{nd}f}"
    except Exception:
        return "-"


def _result_metric_block(prefix: str, result: dict):
    c1, c2, c3 = st.columns(3)
    c1.metric(f"{prefix} L/s", _fmt(result.get(f"{prefix.lower()}_ls", result.get("q_ls", result.get("vot_ls")))))
    c2.metric(f"{prefix} m³/h", _fmt(result.get(f"{prefix.lower()}_m3h", result.get("q_m3h", result.get("vot_m3h")))))
    if "ez" in result:
        c3.metric("Ez", _fmt(result["ez"]))


def render_ventilation():
    st.title("🌬️ Thông Gió (Ventilation Calculator)")
    st.caption("Tính gió tươi và gió thải theo dữ liệu TCVN 5687:2024 / ASHRAE 62.1 đã cấu hình.")

    if "vent_fresh_zones" not in st.session_state:
        st.session_state.vent_fresh_zones = []
    if "vent_exhaust_spaces" not in st.session_state:
        st.session_state.vent_exhaust_spaces = []

    tab_fresh, tab_exhaust, tab_info = st.tabs(["🌬️ Gió Tươi", "🔴 Gió Thải", "📚 Tra cứu Air Class"])

    with tab_fresh:
        st.subheader("Gió tươi cho không gian có người")
        standards = ["ASHRAE 62.1", "TCVN 5687", "Tất cả"]
        standard = st.selectbox("Tiêu chuẩn", standards, key="vent_standard")
        room_options = [k for k, v in FRESH_AIR_DB.items() if standard == "Tất cả" or v["std"] == standard]
        room_type = st.selectbox("Loại phòng", room_options, key="vent_room_type")
        data = FRESH_AIR_DB[room_type]

        c1, c2, c3 = st.columns(3)
        with c1:
            area = st.number_input("Diện tích Az (m²)", min_value=0.0, value=100.0, step=5.0, key="vent_area")
        with c2:
            default_people = calc_people_from_density(area, data["density"])
            use_density = st.checkbox("Tự tính người theo mật độ", value=True, key="vent_use_density")
            people = default_people if use_density else st.number_input("Số người Pz", min_value=0.0, value=float(max(round(default_people), 1)), step=1.0, key="vent_people")
        with c3:
            ez_mode = st.selectbox("Ez", ["Theo loại phòng"] + list(EZ_OPTIONS.keys()) + ["Nhập tay"], key="vent_ez_mode")
            if ez_mode == "Theo loại phòng":
                ez = data["ez"]
            elif ez_mode == "Nhập tay":
                ez = st.number_input("Nhập Ez", min_value=0.1, value=float(data["ez"]), step=0.1, key="vent_ez_manual")
            else:
                ez = EZ_OPTIONS[ez_mode]

        result = calc_fresh_air_room(room_type, area, people, ez)
        st.markdown("### Kết quả Single Zone")
        c1, c2, c3 = st.columns(3)
        c1.metric("Vbz", f"{_fmt(result['vbz_ls'])} L/s", f"{_fmt(result['vbz_m3h'])} m³/h")
        c2.metric("Voz", f"{_fmt(result['voz_ls'])} L/s", f"{_fmt(result['voz_m3h'])} m³/h")
        c3.metric("Vot", f"{_fmt(result['vot_ls'])} L/s", f"{_fmt(result['vot_m3h'])} m³/h")

        st.info(f"Rp = {data['rp']} L/s/người | Ra = {data['ra']} L/s/m² | Mật độ = {data['density']} người/100m² | Std = {data['std']}")
        
        # --- Air Class & Exhaust Advisory ---
        rec = result["rec_exhaust"]
        ac_val = result["air_class"]
        
        with st.container():
            st.markdown(f"""
            <div style="background-color: #1a1c24; padding: 15px; border-radius: 8px; border-left: 5px solid #ffaa00; margin-top: 10px;">
                <div style="display: flex; justify-content: space-between; align-items: center;">
                    <span style="color: #ffaa00; font-weight: bold; font-size: 1.1rem;">🛡️ Air Class {ac_val}</span>
                    <span style="background-color: #333; padding: 2px 10px; border-radius: 15px; font-size: 0.8rem;">Áp suất: {rec['pressure']}</span>
                </div>
                <p style="color: #ccc; font-size: 0.9rem; margin-top: 10px; margin-bottom: 5px;">
                    💡 <b>Gợi ý thiết kế Gió Thải (EA):</b> {rec['design_note']}
                </p>
                <p style="color: #00d4ff; font-weight: bold; margin: 0;">
                    Lưu lượng EA đề xuất: {_fmt(rec['ea_min_m3h'])} - {_fmt(rec['ea_max_m3h'])} m³/h
                </p>
            </div>
            """, unsafe_allow_html=True)

        if st.button("➕ Thêm phòng vào danh sách", key="add_fresh_zone"):
            st.session_state.vent_fresh_zones.append(result)
            st.success("Đã thêm phòng vào danh sách gió tươi.")
            
        if st.button("📤 Đưa vào Export", key="export_fresh_zone", type="secondary"):
            if 'export_mgr' in st.session_state:
                st.session_state.export_mgr.add_item("vent_fresh", result)
                st.toast("Đã thêm vào bộ đệm Export (Gió tươi)")

        if st.session_state.vent_fresh_zones:
            st.markdown("### Tổng hợp multi-zone")
            df = pd.DataFrame(st.session_state.vent_fresh_zones)
            show_cols = ["room_type", "standard", "area_m2", "people", "ez", "vbz_ls", "voz_ls", "vot_ls", "vot_m3h"]
            
            st.caption("💡 Chọn hàng bên trái và nhấn **Delete** (hoặc icon thùng rác) để xóa.")
            edited_df = st.data_editor(
                df[show_cols], 
                width='stretch', 
                num_rows="dynamic",
                disabled=show_cols,
                key="editor_fresh_zones"
            )
            
            if len(edited_df) != len(df):
                valid_indices = edited_df.index.tolist()
                st.session_state.vent_fresh_zones = [st.session_state.vent_fresh_zones[i] for i in valid_indices if i < len(st.session_state.vent_fresh_zones)]
                st.rerun()

            total_100 = calc_vot_100pct_oa(st.session_state.vent_fresh_zones)
            c1, c2 = st.columns(2)
            c1.metric("Tổng Vot — 100% OA", f"{_fmt(total_100)} L/s", f"{_fmt(ls_to_m3h(total_100))} m³/h")

            with c2:
                ev = st.number_input("Ev hệ thống", min_value=0.1, max_value=1.0, value=1.0, step=0.05, key="vent_ev")
                ps = st.number_input("Ps — dân số hệ thống đồng thời", min_value=0.0, value=float(df["people"].sum()), step=1.0, key="vent_ps")
            mz_input = [{"room_type": r["room_type"], "area_m2": r["area_m2"], "people": r["people"]} for r in st.session_state.vent_fresh_zones]
            mz = calc_vot_multizone_recirculating(mz_input, system_population_ps=ps, ev=ev)
            st.metric("Vot — Multi-zone recirculating", f"{_fmt(mz['vot_ls'])} L/s", f"{_fmt(mz['vot_m3h'])} m³/h | D={_fmt(mz['diversity'])}")

            if st.button("🧹 Xóa danh sách gió tươi", key="clear_fresh_zones"):
                st.session_state.vent_fresh_zones = []
                st.rerun()

    with tab_exhaust:
        st.subheader("Gió thải cho khu phụ trợ / không gian service")
        
        c1, c2 = st.columns(2)
        with c1:
            ex_std = st.selectbox("Tiêu chuẩn hút thải", ["ASHRAE 62.1", "TCVN 5687:2024"], key="vent_ex_std")
        with c2:
            is_basement = st.checkbox("Phòng nằm trong tầng hầm (+50% flow)", value=False, key="vent_is_basement") if ex_std == "TCVN 5687:2024" else False

        db_to_use = EXHAUST_DB if ex_std == "ASHRAE 62.1" else EXHAUST_DB_TCVN
        space_type = st.selectbox("Loại không gian", list(db_to_use.keys()), key="vent_space_type")
        ex_data = db_to_use[space_type]
        
        c1, c2, c3 = st.columns(3)
        with c1:
            ex_area = st.number_input("Diện tích S/Az (m²)", min_value=0.0, value=20.0, step=1.0, key="vent_ex_area")
        with c2:
            ex_height = st.number_input("Chiều cao H (m)", min_value=0.0, value=3.0, step=0.1, key="vent_ex_height")
        with c3:
            units_count = st.number_input("Số lượng thiết bị/đơn vị", min_value=1.0, value=1.0, step=1.0, key="vent_ex_units") if ex_std == "ASHRAE 62.1" and ex_data.get("method") == "UNIT" else 1.0

        ex_result = calc_exhaust_space(
            space_type=space_type, 
            area_m2=ex_area, 
            height_m=ex_height, 
            is_basement=is_basement, 
            standard="TCVN" if ex_std == "TCVN 5687:2024" else "ASHRAE",
            units_count=units_count
        )
        
        st.markdown("### Kết quả hút thải")
        cols = st.columns(3)
        cols[0].metric("Q hút thải", f"{_fmt(ex_result['q_ls'])} L/s", f"{_fmt(ex_result['q_m3h'])} m³/h")
        cols[1].metric("Quạt đề xuất (+10%)", f"{_fmt(ex_result['qfan_m3h'])} m³/h", f"{_fmt(ex_result['qfan_ls'])} L/s")
        cols[2].metric("Air Class", str(ex_result["air_class"]))

        # --- Dynamic Info & Notes ---
        if ex_std == "TCVN 5687:2024":
            st.info(f"Phương pháp TCVN: Q = ACH ({ex_data['ach']}) × S × H" + (" × 1.5 (Tầng hầm)" if is_basement else ""))
            if ex_result.get("note"):
                st.warning(f"📝 Ghi chú: {ex_result['note']}")
        else:
            method_desc = ex_result["method"]
            rate = ex_data["rate"]
            unit = ex_data["unit"]
            st.info(f"Phương pháp {method_desc}: Rate = {rate} {unit}")

        # Air Class Warnings
        note_ac = AIR_CLASS_NOTES.get(ex_result["air_class"], "")
        if ex_result["air_class"] >= 3:
            st.error(f"☢️ {note_ac}")
        else:
            st.caption(f"🛡️ {note_ac}")

        if st.button("➕ Thêm không gian hút thải", key="add_exhaust_space"):
            st.session_state.vent_exhaust_spaces.append(ex_result)
            st.success("Đã thêm không gian vào danh sách hút thải.")
            
        if st.button("📤 Đưa vào Export", key="export_exhaust_space", type="secondary"):
            if 'export_mgr' in st.session_state:
                st.session_state.export_mgr.add_item("vent_exhaust", ex_result)
                st.toast("Đã thêm vào bộ đệm Export (Gió thải)")

        if st.session_state.vent_exhaust_spaces:
            st.markdown("### Tổng hợp hút thải")
            exdf = pd.DataFrame(st.session_state.vent_exhaust_spaces)
            show_cols = ["space_type", "standard", "method", "area_m2", "height_m", "air_class", "q_m3h", "qfan_m3h"]
            
            st.caption("💡 Chọn hàng bên trái và nhấn **Delete** (hoặc icon thùng rác) để xóa.")
            edited_exdf = st.data_editor(
                exdf[show_cols], 
                width='stretch', 
                num_rows="dynamic",
                disabled=show_cols,
                key="editor_exhaust_spaces"
            )
            
            if len(edited_exdf) != len(exdf):
                valid_indices = edited_exdf.index.tolist()
                st.session_state.vent_exhaust_spaces = [st.session_state.vent_exhaust_spaces[i] for i in valid_indices if i < len(st.session_state.vent_exhaust_spaces)]
                st.rerun()
            st.metric("Tổng lưu lượng hút thải", f"{_fmt(exdf['q_ls'].sum())} L/s", f"{_fmt(exdf['q_m3h'].sum())} m³/h")
            st.metric("Tổng quạt đề xuất (+10%)", f"{_fmt(exdf['qfan_m3h'].sum())} m³/h")

            if st.button("🧹 Xóa danh sách hút thải", key="clear_exhaust_spaces"):
                st.session_state.vent_exhaust_spaces = []
                st.rerun()

    with tab_info:
        st.subheader("📚 Tra cứu tiêu chuẩn Air Class (ASHRAE 62.1)")
        st.write("Phân loại hạng không khí để kiểm soát tuần hoàn và áp suất giữa các khu vực.")
        
        cols = st.columns(2)
        for i, (cls, info) in enumerate(AIR_CLASS_RULES.items()):
            with cols[i % 2]:
                with st.container():
                    st.markdown(f"#### Class {cls}")
                    st.info(info["description"])
                    st.markdown(f"**Thiết kế:** {info['design']}")
                    st.markdown(f"**Tuần hoàn:** {info['recirculation']}")
                    st.markdown(f"**Áp suất mục tiêu:** `{info['pressure']}`")
                    st.markdown("---")
