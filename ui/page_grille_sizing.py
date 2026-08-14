"""
page_grille_sizing.py — Tab Tính Toán Diffuser & Grille
Tích hợp: Kích thước miệng gió + Kiểm tra độ ồn ASHRAE
"""
import streamlit as st
import pandas as pd
from core.terminal_sizing import get_grille_info, TerminalSizer
from core.db_manager import DBManager
from core.size_suggester import TerminalSizeSuggester
from core.noise_checker import (
    ROOM_TYPES, DUCT_MAX_VELOCITY, TERMINAL_MAX_VELOCITY,
    get_multi_terminal_penalty, calc_rc_budget,
    get_vmax_neck, get_vmax_face, get_vmax_duct,
    evaluate_terminal_noise, OK_RATIO, WARNING_RATIO
)


def _rc_color(status: str) -> str:
    return {"ok": "#00c48a", "warning": "#ffcc00", "violation": "#e74c3c"}.get(status, "#aaa")


def render_grille_sizing():
    st.header("🌀 Diffuser & Grille — Tính Toán Miệng Gió")

    tab_size, tab_noise, tab_duct_noise, tab_lookup = st.tabs([
        "📐 Kích Thước & Lưu Lượng",
        "🔊 Kiểm Tra Độ Ồn Miệng Gió",
        "🔇 Kiểm Tra Độ Ồn Ống Gió",
        "📖 Bảng Tra Nhanh Ống Mềm",
    ])

    # ──────────────────────────────────────────────────────────────────
    # TAB 1: KÍCH THƯỚC & LƯU LƯỢNG (giữ nguyên logic cũ từ page_duct_sizing)
    # ──────────────────────────────────────────────────────────────────
    with tab_size:
        all_grilles = DBManager.get_grilles()
        grille_types = list(all_grilles.keys())

        # 1. Gợi ý theo loại trần
        st.markdown("#### 🏗️ Gợi ý loại miệng gió theo Trần")
        ceiling_options = {
            "lapphong_600x600": "Trần laphong thạch cao 600×600",
            "thach_cao_chet": "Trần thạch cao chết (trần chết)",
            "giat_cap": "Trần thạch cao giật cấp",
            "giat_cap_nha_hang": "Trần giật cấp — Nhà hàng",
            "ngoai_troi": "Không có trần giả / Ngoài trời"
        }
        
        ceiling_map_recommendations = {
            "lapphong_600x600": {"supply": "diffuser_4_huong", "return": "mieng_1_lop", "desc": "Cấp: Diffuser 4 hướng | Hồi: Sọt trứng / 1 lớp (KTM 600x600)"},
            "thach_cao_chet": {"supply": "slot_2", "return": "linear_grille_bar", "desc": "Cấp/Hồi: Linear Grille Bar hoặc 2/3 Slot"},
            "giat_cap": {"supply": "linear_grille_bar", "return": "mieng_1_lop", "desc": "Cấp: Linear Grille Bar (L dài) | Hồi: 1 lớp"},
            "giat_cap_nha_hang": {"supply": "slot_3", "return": "mieng_1_lop", "desc": "Cấp: 3 Slot dài | Hồi: 1 lớp"},
            "ngoai_troi": {"supply": "louver", "return": "louver", "desc": "Lấy/thải gió: Louver ngoài trời"},
        }
        
        c_type = st.selectbox("Chọn loại trần", list(ceiling_options.keys()), format_func=lambda x: ceiling_options[x], key="ceiling_type")
        rec = ceiling_map_recommendations[c_type]
        st.info(f"💡 **Khuyến nghị:** {rec['desc']}")
        
        st.markdown("---")
        
        # 2. Chọn loại miệng
        col_left, col_right = st.columns([1, 1.5])
        with col_left:
            default_index = grille_types.index(rec["supply"]) if rec["supply"] in grille_types else 0
            
            g_type = st.selectbox("Loại miệng gió", grille_types, 
                                  format_func=lambda x: all_grilles[x].get("name_vi", x), 
                                  index=default_index, key="gs_type")
            g_info = get_grille_info(g_type)
            
            apps = list(g_info.get("velocity_by_application", {}).keys())
            if not apps:
                apps = ["tuy_chinh"]
                v_min, v_max = 1.0, 3.0
            else:
                app_choice = st.selectbox("Ứng dụng", apps, format_func=lambda x: x.replace("_", " ").title())
                v_min = g_info["velocity_by_application"][app_choice]["min"]
                v_max = g_info["velocity_by_application"][app_choice]["max"]
            
            fa_pct = g_info.get("free_area_percent", 50)
            
            st.markdown(f"""
            <div style="background:#1a1c24;padding:12px;border-radius:6px;border-left:4px solid #00c48a;">
                <b>Free Area:</b> {fa_pct}%<br>
                <b>Vận tốc (V):</b> {v_min} - {v_max} m/s<br>
                <b>Ghi chú:</b> {g_info.get('notes', '')}
            </div>
            """, unsafe_allow_html=True)
            
            st.markdown("#### Kích thước cổ miệng gió (Neck Size)")
            offset_mm = g_info.get("offset_mm", 50)
            rule_text = g_info.get("size_hints", {}).get("neck_rule", f"KTM = KTC + {offset_mm}mm")
            st.caption(f"🔧 Rule: {rule_text} (Offset: {offset_mm}mm)")

            # --- Quick Suggest Button ---
            if st.button("⚡ Gợi ý size nhanh", use_container_width=True):
                # Ensure we have a baseline flow for suggestion
                sug_flow = st.session_state.get("gs_total_val", 0.0)
                sug_unit = st.session_state.get("gs_total_unit", "L/s")
                if sug_unit == "m³/h": sug_flow /= 3.6
                elif sug_unit == "m³/min": sug_flow = sug_flow * 1000 / 60
                
                # Nếu chưa nhập lưu lượng, mặc định gợi ý cho 300 L/s để user thấy nó nhảy số
                if sug_flow <= 0: sug_flow = 300.0 
                
                suggestion = TerminalSizeSuggester.suggest_terminal_size(g_type, sug_flow, v_max, offset_mm, g_info)
                st.session_state["gs_neck_w"] = int(suggestion["neck_w"])
                st.session_state["gs_neck_h"] = int(suggestion["neck_h"])
                st.rerun()

            neck_w, neck_h = 0, 0
            
            if g_type in ["slot_2", "slot_3"]:
                neck_h = int(g_info["slot_neck_h_mm"])
                st.text_input("Neck height H (mm)", value=str(neck_h), disabled=True)
                l_min, l_max = int(g_info["slot_length_range_mm"][0]), int(g_info["slot_length_range_mm"][1])
                # Ensure value in session state is valid for this range
                current_val = st.session_state.get("gs_neck_w", l_min)
                st.session_state["gs_neck_w"] = int(max(l_min, min(l_max, current_val)))
                neck_w = st.number_input(f"Length L ({l_min}-{l_max} mm)", min_value=l_min, max_value=l_max, 
                                        value=st.session_state["gs_neck_w"], step=100, key="gs_neck_w")
            elif g_type == "linear_grille_bar":
                heights = [int(h) for h in g_info["linear_heights_mm"]]
                if st.session_state.get("gs_neck_h") not in heights:
                    st.session_state["gs_neck_h"] = heights[0]
                neck_h = st.selectbox("Neck height H (mm)", heights, key="gs_neck_h")
                l_min, l_max = int(g_info["slot_length_range_mm"][0]), int(g_info["slot_length_range_mm"][1])
                # Ensure value in session state is valid for this range
                current_val = st.session_state.get("gs_neck_w", l_min)
                st.session_state["gs_neck_w"] = int(max(l_min, min(l_max, current_val)))
                neck_w = st.number_input(f"Length L ({l_min}-{l_max} mm)", min_value=l_min, max_value=l_max, 
                                        value=st.session_state["gs_neck_w"], step=100, key="gs_neck_w")
            elif g_type == "tuy_chinh":
                neck_w = st.number_input("Neck width W (mm)", min_value=50, value=int(max(50, st.session_state.get("gs_neck_w", 450))), step=50, key="gs_neck_w")
                neck_h = st.number_input("Neck height H (mm)", min_value=50, value=int(max(50, st.session_state.get("gs_neck_h", 450))), step=50, key="gs_neck_h")
                fa_pct = st.number_input("Free Area (%)", min_value=10, max_value=100, value=50)
            else:
                neck_w = st.number_input("Neck width W (mm)", min_value=50, value=int(max(50, st.session_state.get("gs_neck_w", 450))), step=50, key="gs_neck_w")
                neck_h = st.number_input("Neck height H (mm)", min_value=50, value=int(max(50, st.session_state.get("gs_neck_h", 450))), step=50, key="gs_neck_h")

            # --- Face Size Display ---
            face_w = neck_w + offset_mm
            face_h = neck_h + offset_mm
            st.markdown(f"""
            <div style="background:#0e1117;padding:10px;border-radius:6px;border:1px dashed #555;margin-top:10px;">
                <b style="color:#aaa;">📐 Kích thước mặt (Face Size):</b><br>
                <span style="font-size:1.2rem;color:#00c48a;">{int(face_w)} × {int(face_h)} mm</span>
            </div>
            """, unsafe_allow_html=True)

        with col_right:
            neck_area = (neck_w / 1000.0) * (neck_h / 1000.0)
            std_flow_m3h = v_max * neck_area * (fa_pct / 100.0) * 3600
            std_flow_ls  = std_flow_m3h / 3.6
            std_flow_m3m = std_flow_m3h / 60.0

            st.markdown(f"""
            <div style="background:#1a1c24;padding:16px;border-radius:8px;border:1px solid #00d4ff;margin-bottom:16px;">
                <span style="color:#00d4ff;font-weight:bold;">🎯 Năng suất chuẩn (tại {v_max} m/s):</span><br>
                <span style="font-size:1.4rem;font-weight:bold;">{std_flow_ls:.1f} L/s</span><br>
                <span style="color:#888;">{std_flow_m3h:.0f} m³/h | {std_flow_m3m:.1f} m³/p</span>
            </div>
            """, unsafe_allow_html=True)

            st.markdown("#### ⚡ Chia nhanh số lượng miệng")
            col_tq, col_tu = st.columns([2, 1])
            with col_tq:
                tq_val = st.number_input("Tổng lưu lượng phòng", min_value=0.0, value=0.0, step=10.0, key="gs_total_val")
            with col_tu:
                tq_unit = st.selectbox("Đơn vị", ["L/s", "m³/h", "m³/min"], key="gs_total_unit")

            # Conversion to L/s
            if tq_unit == "L/s":
                total_flow_ls = tq_val
            elif tq_unit == "m³/h":
                total_flow_ls = tq_val / 3.6
            else: # m³/min
                total_flow_ls = tq_val * 1000 / 60

            real_flow_per_unit = 0.0

            if total_flow_ls > 0:
                theo_units = total_flow_ls / std_flow_ls if std_flow_ls > 0 else 0
                actual_units = st.number_input("Số lượng miệng thực tế", min_value=1, value=max(1, round(theo_units)), key="gs_units")
                real_flow_per_unit = total_flow_ls / actual_units
                eff_area = neck_area * (fa_pct / 100.0)
                real_vel = (real_flow_per_unit / 1000.0) / eff_area if eff_area > 0 else 0

                st.success(f"Gợi ý lý thuyết: **{theo_units:.2f}** miệng → Chọn: **{actual_units}** miệng")
                c1, c2 = st.columns(2)
                c1.metric("Lưu lượng thực/miệng", f"{real_flow_per_unit:.1f} L/s")
                c2.metric("Vận tốc thực tế", f"{real_vel:.2f} m/s",
                          delta=f"{real_vel - v_max:.2f}" if real_vel > v_max else None,
                          delta_color="inverse")
                if real_vel > v_max:
                    st.error(f"⚠️ {real_vel:.2f} m/s vượt ngưỡng {v_max} m/s. Tăng số miệng hoặc kích thước!")

                # 🔗 Gợi ý ống mềm (Nhìn phát biết ngay)
                flex_sug = TerminalSizer.get_flex_suggestion(real_flow_per_unit)
                if flex_sug:
                    if flex_sug.get("overflow"):
                        st.error(f"❌ Vượt quá khả năng tải của ống Ø400 (Max 510 L/s). Vui lòng chia thêm miệng gió!")
                    else:
                        st.markdown(f"""
                        <div style="background:#0e1117; padding:15px; border-radius:10px; border:1px solid #ffaa00; margin-top:10px;">
                            <div style="display:flex; align-items:center; gap:10px;">
                                <span style="font-size:1.5rem;">🔗</span>
                                <b style="color:#ffaa00; font-size:1.1rem;">Kết nối ống mềm đề xuất:</b>
                            </div>
                            <p style="margin:10px 0 0 0; font-size:1.3rem; font-weight:bold; color:#00d4ff;">
                                Ø{flex_sug['dia']} mm | L lý tưởng ≤ {flex_sug['l_max']} m
                            </p>
                            <p style="margin:5px 0 0 0; font-size:0.8rem; color:#888;">
                                (Theo tiêu chuẩn thực chiến hvacdesign.vn)
                            </p>
                        </div>
                        """, unsafe_allow_html=True)

                if g_type in ["slot_2", "slot_3"]:
                    st.markdown("#### 🔌 Kiểm Tra Ống Mềm Kết Nối")
                    total_m3h = real_flow_per_unit * 3.6
                    flex_res = TerminalSizer.calc_slot_flex_splits(total_m3h, g_type)
                    
                    if flex_res['n_ducts'] == 1:
                        st.success(f"✅ 1 ống Ø{flex_res['dia_mm']} (≤ Ø{flex_res['max_dia']}), đạt yêu cầu.")
                    else:
                        st.warning(f"⚠️ Lưu lượng {total_m3h:.0f} m³/h → 1 ống sẽ lớn hơn Ø{flex_res['max_dia']}.")
                        st.info(f"👉 Cần **{flex_res['n_ducts']} ống mềm Ø{flex_res['dia_mm']}** "
                                f"({flex_res['q_each']:.0f} m³/h/ống) để tránh đọng sương và ồn.")

        st.divider()
        st.markdown("#### 🔍 Kiểm tra miệng gió đơn lẻ")
        col_q, col_u = st.columns([2, 1])
        with col_q:
            flow_check_val = st.number_input("Airflow Q", min_value=1.0,
                                          value=float(real_flow_per_unit) if real_flow_per_unit > 0 else 275.0,
                                          key="gs_flow_check")
        with col_u:
            flow_check_unit = st.selectbox("Đơn vị", ["L/s", "m³/h", "m³/min"], key="gs_flow_unit")

        # Conversion to L/s for calculation
        if flow_check_unit == "L/s":
            flow_ls_actual = flow_check_val
        elif flow_check_unit == "m³/h":
            flow_ls_actual = flow_check_val / 3.6
        else: # m³/min
            flow_ls_actual = flow_check_val * 1000 / 60

        face_vel = TerminalSizer.calculate_face_velocity(flow_ls_actual, neck_w, neck_h, fa_pct)
        status, msg = TerminalSizer.evaluate_grille(face_vel, v_max)

        st.markdown(f"<h4 style='text-align:center;'>Face Velocity: <span style='color:#00d4ff;'>{face_vel:.2f} m/s</span></h4>",
                    unsafe_allow_html=True)
        if status == "success":
            st.success(msg)
        else:
            st.error(msg)

    # ──────────────────────────────────────────────────────────────────
    # TAB 2: KIỂM TRA ĐỘ ỒN MIỆNG GIÓ (ASHRAE)
    # ──────────────────────────────────────────────────────────────────
    with tab_noise:
        st.markdown("### 🔊 Kiểm Tra Độ Ồn Miệng Gió theo RC — ASHRAE")

        # Nhóm room types
        groups = {}
        for r in ROOM_TYPES:
            groups.setdefault(r["group"], []).append(r)

        col_a, col_b = st.columns([1, 1.5])
        with col_a:
            selected_group = st.selectbox("Nhóm công năng", list(groups.keys()), key="nc_group")
            room_options = {r["label"]: r for r in groups[selected_group]}
            selected_room_label = st.selectbox("Loại phòng", list(room_options.keys()), key="nc_room")
            room_info = room_options[selected_room_label]
            rc_target = room_info["rc"]

            st.markdown(f"""
            <div style="background:#1a1c24;padding:12px;border-radius:6px;border-left:4px solid #00d4ff;margin:8px 0;">
                <b>RC mục tiêu:</b> <span style="color:#00d4ff;font-size:1.2rem;">{rc_target} dB</span>
                &nbsp;|&nbsp; <b>dBA:</b> {room_info['dba']}
            </div>
            """, unsafe_allow_html=True)

            terminal_type = st.radio("Loại miệng gió", ["supply", "return"],
                                      format_func=lambda x: "Cấp gió" if x == "supply" else "Hồi gió",
                                      horizontal=True, key="nc_term_type")
            n_terminals = st.number_input("Số lượng miệng gió trong phòng", min_value=1, value=4, key="nc_n")

            with st.expander("⚙️ Cài đặt nâng cao"):
                delta_obd = st.slider("Tổn thất OBD (dB)", min_value=2.0, max_value=5.0, value=5.0, step=0.5, key="nc_obd",
                                       help="Mặc định 5.0 dB (bảo thủ). ASHRAE range: 2–5 dB")
                interpolate = st.checkbox("Nội suy RC (thay vì làm tròn xuống)", value=False, key="nc_interp",
                                           help="Bảo thủ: làm tròn xuống RC gần nhất. Nội suy: tính chính xác hơn nhưng ít bảo thủ.")
                velocity_basis = st.radio("Cơ sở so sánh vận tốc", ["neck", "face"],
                                           format_func=lambda x: "Vận tốc cổ (Neck)" if x == "neck" else "Vận tốc mặt danh nghĩa (Face)",
                                           horizontal=True, key="nc_basis")

        with col_b:
            # Tính RC budget
            delta_multi = get_multi_terminal_penalty(n_terminals)
            rc_budget = calc_rc_budget(rc_target, n_terminals, delta_obd=delta_obd)
            vmax_neck = get_vmax_neck(rc_budget, terminal_type, interpolate=interpolate)
            vmax_face = get_vmax_face(vmax_neck, fa_pct)

            st.markdown("#### 📊 Kết quả RC Budget")
            calc_col1, calc_col2 = st.columns(2)
            calc_col1.metric("RC mục tiêu", f"{rc_target} dB")
            calc_col1.metric("Phạt đa miệng (Δ)", f"−{delta_multi:.1f} dB")
            calc_col1.metric("Phạt OBD (Δ)", f"−{delta_obd:.1f} dB")
            calc_col1.metric("Phạt nguồn khác (Δ)", f"−5.0 dB")
            calc_col2.metric("**RC Budget**", f"**{rc_budget:.1f} dB**")
            calc_col2.metric("Vmax Neck (Bảng 3)", f"{vmax_neck:.2f} m/s")
            calc_col2.metric("Vmax Face (Free Area)", f"{vmax_face:.2f} m/s")

            st.divider()
            st.markdown("#### ✅ Kiểm Tra Vận Tốc Thực Tế")
            v_actual_check = st.number_input(
                "Vận tốc thực tế (m/s)",
                min_value=0.1, value=round(vmax_neck * 0.8, 2), step=0.05,
                key="nc_v_actual",
                help="Nhập vận tốc cổ nếu chọn 'Neck', hoặc vận tốc mặt nếu chọn 'Face'"
            )

            result = evaluate_terminal_noise(v_actual_check, vmax_neck, velocity_basis, fa_pct)
            color = _rc_color(result["status"])

            st.markdown(f"""
            <div style="background:#1a1c24;padding:16px;border-radius:8px;border-left:6px solid {color};margin-top:10px;">
                <span style="color:{color};font-weight:bold;font-size:1.1rem;">{result['message']}</span><br>
                <span style="color:#aaa;font-size:0.85rem;">Tỷ lệ V/Vmax = {result['ratio']:.2f} | Basis: {'Neck' if velocity_basis=='neck' else 'Face'}</span>
            </div>
            """, unsafe_allow_html=True)

    # ──────────────────────────────────────────────────────────────────
    # TAB 3: KIỂM TRA ĐỘ ỒN ỐNG GIÓ (Bảng 2 ASHRAE)
    # ──────────────────────────────────────────────────────────────────
    with tab_duct_noise:
        st.markdown("### 🔇 Kiểm Tra Vận Tốc Ống Gió theo RC — Bảng 2 ASHRAE")
        st.caption("Ghi chú: Ống nhánh ≤ 80% Vmax | Nhánh cuối → miệng gió ≤ 50% Vmax")

        dc1, dc2 = st.columns(2)
        with dc1:
            groups_duct = {v["label"]: k for k, v in DUCT_MAX_VELOCITY.items()}
            selected_loc_label = st.selectbox("Vị trí lắp đặt ống gió", list(groups_duct.keys()), key="dn_loc")
            loc_key = groups_duct[selected_loc_label]

            rc_duct_target = st.select_slider("RC mục tiêu (dB)", options=[25, 35, 45], value=35, key="dn_rc")
            duct_shape = st.radio("Hình dạng ống", ["rect", "round"],
                                   format_func=lambda x: "Chữ nhật" if x == "rect" else "Tròn",
                                   horizontal=True, key="dn_shape")
            duct_type = st.radio("Loại ống", ["main", "branch", "terminal_branch"],
                                  format_func=lambda x: {"main": "Ống chính", "branch": "Ống nhánh (≤80%)", "terminal_branch": "Nhánh cuối (≤50%)"}[x],
                                  horizontal=False, key="dn_type")

        with dc2:
            vmax_main = get_vmax_duct(rc_duct_target, loc_key, duct_shape)
            factor = {"main": 1.0, "branch": 0.8, "terminal_branch": 0.5}[duct_type]
            vmax_actual = vmax_main * factor

            st.markdown(f"""
            <div style="background:#1a1c24;padding:16px;border-radius:8px;border:1px solid #00d4ff;margin-bottom:16px;">
                <b>Vmax ống chính (RC={rc_duct_target}):</b> <span style="color:#00d4ff;font-size:1.3rem;">{vmax_main:.1f} m/s</span><br>
                <b>Vmax áp dụng ({duct_type}):</b> <span style="color:#00c48a;font-size:1.1rem;">{vmax_actual:.1f} m/s</span>
                <span style="color:#888;"> (× {factor:.0%})</span>
            </div>
            """, unsafe_allow_html=True)

            v_duct_actual = st.number_input("Vận tốc ống thực tế (m/s)", min_value=0.1,
                                             value=round(vmax_actual * 0.8, 1), step=0.1, key="dn_v")
            ratio_duct = v_duct_actual / vmax_actual if vmax_actual > 0 else 0
            if ratio_duct <= OK_RATIO:
                st.success(f"✅ ĐẠT TỐT — {v_duct_actual:.2f} m/s ≤ 85% Vmax ({vmax_actual * OK_RATIO:.2f} m/s)")
            elif ratio_duct <= WARNING_RATIO:
                st.warning(f"⚠️ GẦN GIỚI HẠN — {v_duct_actual:.2f} m/s gần Vmax ({vmax_actual:.2f} m/s)")
            else:
                st.error(f"🔴 VI PHẠM — {v_duct_actual:.2f} m/s > Vmax ({vmax_actual:.2f} m/s)! Phải tăng kích thước ống.")

        st.divider()
        st.markdown("#### 📋 Bảng 2 — Vận tốc ống gió tối đa theo RC & vị trí (ASHRAE)")
        rows = []
        for loc_key_iter, loc_val in DUCT_MAX_VELOCITY.items():
            for rc, shapes in loc_val["data"].items():
                rows.append({
                    "Vị trí": loc_val["label"],
                    "RC (dB)": rc,
                    "Chữ nhật (m/s)": shapes["rect"],
                    "Tròn (m/s)": shapes["round"],
                })
        st.dataframe(pd.DataFrame(rows), width='stretch', hide_index=True)

    # ──────────────────────────────────────────────────────────────────
    # TAB 4: BẢNG TRA NHANH ỐNG MỀM (dữ liệu chuẩn từ hvacdesign.vn)
    # ──────────────────────────────────────────────────────────────────
    with tab_lookup:
        st.markdown("### 📖 Bảng Tra Nhanh Ống Mềm Thực Chiến (hvacdesign.vn)")
        lt1, lt2, lt3, lt4 = st.tabs(["Rectangular Grille", "Linear 2 Slot", "Linear 3 Slot", "Linear Grille Bar"])

        with lt1:
            st.markdown("**Bảng 1 — Ống mềm cho miệng gió vuông / chữ nhật**")
            df1 = pd.DataFrame([
                {"Air Flow (l/s)": "0 – 12",   "Ø Size (mm)": 100},
                {"Air Flow (l/s)": "13 – 36",  "Ø Size (mm)": 150},
                {"Air Flow (l/s)": "37 – 79",  "Ø Size (mm)": 200},
                {"Air Flow (l/s)": "80 – 144", "Ø Size (mm)": 250},
                {"Air Flow (l/s)": "145 – 235","Ø Size (mm)": 300},
                {"Air Flow (l/s)": "236 – 355","Ø Size (mm)": 350},
                {"Air Flow (l/s)": "356 – 510","Ø Size (mm)": 400},
            ])
            st.dataframe(df1, width='stretch', hide_index=True)

        with lt2:
            st.markdown("**Bảng 2 — Ống mềm cho miệng gió khe dài 2 khe (Linear 2 Slot)**")
            df2 = pd.DataFrame([
                {"Air Flow (l/s)": "0 – 12",  "No. Of Flex Duct": 1, "Ø Size (mm)": 100},
                {"Air Flow (l/s)": "13 – 39", "No. Of Flex Duct": 1, "Ø Size (mm)": 150},
                {"Air Flow (l/s)": "40 – 79", "No. Of Flex Duct": 2, "Ø Size (mm)": 150},
                {"Air Flow (l/s)": "80 – 120","No. Of Flex Duct": 3, "Ø Size (mm)": 150},
            ])
            st.dataframe(df2, width='stretch', hide_index=True)

        with lt3:
            st.markdown("**Bảng 3 — Ống mềm cho miệng gió khe dài 3 khe (Linear 3 Slot)**")
            df3 = pd.DataFrame([
                {"Air Flow (l/s)": "0 – 39",   "No. Of Flex Duct": 1, "Ø Size (mm)": 150},
                {"Air Flow (l/s)": "40 – 85",  "No. Of Flex Duct": 1, "Ø Size (mm)": 200},
                {"Air Flow (l/s)": "86 – 165", "No. Of Flex Duct": 2, "Ø Size (mm)": 200},
                {"Air Flow (l/s)": "166 – 240","No. Of Flex Duct": 3, "Ø Size (mm)": 200},
            ])
            st.dataframe(df3, width='stretch', hide_index=True)

        with lt4:
            st.markdown("**Bảng 4 — Ống mềm cho miệng gió dài dạng thanh (Linear Grille Bar)**")
            df4 = pd.DataFrame([
                {"Air Flow (l/s)": "0 – 39",   "No. Of Flex Duct": 1, "Ø Size (mm)": 150, "Width Of Grille (mm)": 150},
                {"Air Flow (l/s)": "40 – 85",  "No. Of Flex Duct": 1, "Ø Size (mm)": 200, "Width Of Grille (mm)": 200},
                {"Air Flow (l/s)": "86 – 165", "No. Of Flex Duct": 2, "Ø Size (mm)": 200, "Width Of Grille (mm)": 200},
                {"Air Flow (l/s)": "166 – 240","No. Of Flex Duct": 3, "Ø Size (mm)": 200, "Width Of Grille (mm)": 200},
                {"Air Flow (l/s)": "80 – 300", "No. Of Flex Duct": 2, "Ø Size (mm)": 250, "Width Of Grille (mm)": 250},
                {"Air Flow (l/s)": "300 – 450","No. Of Flex Duct": 3, "Ø Size (mm)": 250, "Width Of Grille (mm)": 250},
            ])
            st.dataframe(df4, width='stretch', hide_index=True)

        st.caption("*Nguồn: hvacdesign.vn / ASHRAE / SMACNA*")
