"""
page_duct_sizing.py — Thiết kế ống gió (Duct Sizing)
Tính toán đường kính/kích thước ống, trở lực ma sát, phụ kiện
và quản lý mạng lưới theo nhánh để xuất BOM/BOQ.
"""
import streamlit as st
import pandas as pd
from core.solver import DuctSolver
from core.db_manager import DBManager
from core.terminal_sizing import TerminalSizer
from core.fitting_loss import calc_fitting_loss, calc_flex_duct_loss, calc_branch_pressure
from data.experience_tables import (
    SUPPLY_FITTING_PA, RETURN_FITTING_PA,
    FITTING_DISPLAY_NAMES, FIXED_LOSSES, SAFETY_FACTOR, SYSTEM_FITTING_MAP
)

from ui.components.size_suggest_panel import render_size_suggest_panel

# ─────────────────────────────────────────────────────────────
# HELPERS
# ─────────────────────────────────────────────────────────────

def _init_state():
    """Khởi tạo session state nếu chưa có."""
    if "network" not in st.session_state:
        # Dict of {branch_name: [segment_dict, ...]}
        st.session_state.network = {}
    if "active_branch" not in st.session_state:
        st.session_state.active_branch = "Main Duct"


def _get_fittings_for_system(system: str) -> dict:
    return SYSTEM_FITTING_PA if system in ["supply", "fresh"] else RETURN_FITTING_PA


def _status_box(label: str, value: str, unit: str = "", color: str = "#00d4ff"):
    return f"""<div style="background:#1a1c24;padding:10px 14px;border-radius:8px;
border-left:4px solid {color};margin-bottom:8px;">
<span style="color:#aaa;font-size:0.8rem">{label}</span><br/>
<span style="color:{color};font-size:1.3rem;font-weight:bold">{value}</span>
<span style="color:#888;font-size:0.85rem"> {unit}</span></div>"""


# ─────────────────────────────────────────────────────────────
# MAIN RENDER
# ─────────────────────────────────────────────────────────────

def render_duct_sizing():
    _init_state()
    st.markdown("""
    <h2 style="margin-bottom:0">🧮 Thiết Kế Ống Gió</h2>
    <p style="color:#888;margin-top:4px;font-size:0.9rem">
        Sizing | Phụ kiện | Quản lý Mạng lưới | Xuất BOM/BOQ
    </p>""", unsafe_allow_html=True)

    tab_size, tab_network = st.tabs(["⚙️ Tính toán & Thêm vào Nhánh", "📊 Mạng lưới & BOM"])

    # ══════════════════════════════════════════════════════════
    # TAB 1: TÍNH TOÁN + ADD TO BRANCH
    # ══════════════════════════════════════════════════════════
    with tab_size:
        col_env, col_calc = st.columns([1, 2.2])

        # ── LEFT: Environment & Settings ──
        with col_env:
            st.markdown("#### 🌍 Môi chất & Vật liệu")
            temp = st.number_input("Nhiệt độ gió (°C)", value=20, key="sizing_temp")
            all_materials = DBManager.get_materials()
            mat_key = st.selectbox(
                "Vật liệu ống",
                options=list(all_materials.keys()),
                format_func=lambda x: all_materials[x].get("name", x),
                key="sizing_mat"
            )
            target_fric = st.number_input(
                "Ma sát mục tiêu (Pa/m)", value=1.0, step=0.1, key="sizing_fric"
            )
            st.caption("💡 Thương mại: 0.7–1.0 | Khói/Công nghiệp: 1.5–3.0")

            solver = DuctSolver(temp_c=temp)
            rho = solver.fluid.rho.to("kg/m**3").magnitude
            mu  = solver.fluid.mu.to("Pa*s").magnitude
            st.caption(f"ρ = `{rho:.4f} kg/m³` | μ = `{mu:.2e} Pa·s`")

            st.markdown("---")
            st.markdown("#### 🏷️ Loại hệ thống")
            system_type = st.radio(
                "Hệ", ["supply", "return", "exhaust", "fresh"],
                format_func=lambda x: {
                    "supply": "🔵 Cấp gió",
                    "return": "🟡 Hồi gió",
                    "exhaust": "🔴 Thải gió",
                    "fresh": "🟢 Cấp gió tươi"
                }[x],
                key="sizing_system"
            )

        # ── RIGHT: Calculation ──
        with col_calc:
            shape = st.radio(
                "Hình dạng ống",
                ["Rectangular Duct", "Round Duct"],
                horizontal=True, key="sizing_shape"
            )

            col_q, col_u, col_w, col_h = st.columns([1.5, 1, 1, 1])
            with col_q:
                q_val = st.number_input("Lưu lượng Q", min_value=0.0, value=300.0, step=10.0, key="duct_q_input")
            with col_u:
                q_unit = st.selectbox("Đơn vị", ["L/s", "m³/h", "m³/min"], key="duct_q_unit")
            
            # Conversion logic
            if q_unit == "L/s":
                flow_ls = q_val
            elif q_unit == "m³/h":
                flow_ls = q_val / 3.6
            else: # m³/min
                flow_ls = q_val * 1000 / 60
            
            flow_m3h = flow_ls * 3.6

            # ── Quick Size Suggester ──────────────────────────────────────
            _suggest_shape = "round" if shape == "Round Duct" else "rect"
            render_size_suggest_panel(
                shape=_suggest_shape,
                flow_ls=float(flow_ls),
                target_pa_m=target_fric,
                material=mat_key,
                temp_c=float(temp),
                key_w="duct_w",
                key_h_man="duct_h_man",
                key_auto_h="duct_auto_h",
                key_d_man="duct_d_man",
                key_auto_d="duct_auto_d",
            )
            # ─────────────────────────────────────────────────────────────

            if shape == "Rectangular Duct":
                with col_w:
                    width = st.number_input("Width W (mm)", min_value=50, value=300, step=50, key="duct_w")
                with col_h:
                    auto_h = st.checkbox("Tính H tự động", value=True, key="duct_auto_h")
                    if auto_h:
                        tmp = solver.size_rectangular(flow_ls, target_fric, width_mm=width, material=mat_key)
                        height = st.number_input("Height H (mm)", value=int(tmp["height_mm"]), disabled=True, key="duct_h_auto")
                    else:
                        height = st.number_input("Height H (mm)", min_value=50, value=250, step=50, key="duct_h_man")

                res = solver.size_rectangular(flow_ls, 0, width_mm=width, height_mm=height, material=mat_key)

                # Aspect ratio check
                if width > 0 and height > 0:
                    ar = max(width, height) / min(width, height)
                    if ar > 4.0:
                        st.warning(f"⚠️ Aspect Ratio {ar:.1f}:1 vượt chuẩn SMACNA (4:1) — cân nhắc tăng H hoặc chia nhánh!")
            else:
                with col_w:
                    is_flex = "flexible" in mat_key.lower()
                    auto_d = st.checkbox("Tính D tự động", value=True, key="duct_auto_d")
                    flex_sizes = [100, 150, 200, 250, 300, 350]
                    if auto_d:
                        tmp = solver.size_circular(flow_ls, target_fric, material=mat_key)
                        calc_d = int(tmp["diameter_mm"])
                        if is_flex:
                            diameter = next((s for s in flex_sizes if s >= calc_d), flex_sizes[-1])
                            st.number_input("Diameter D (mm)", value=diameter, disabled=True, key="duct_d_auto_flex")
                        else:
                            diameter = st.number_input("Diameter D (mm)", value=calc_d, disabled=True, key="duct_d_auto")
                    else:
                        if is_flex:
                            diameter = st.selectbox("Diameter D (mm)", flex_sizes, index=2, key="duct_d_man_flex")
                        else:
                            diameter = st.number_input("Diameter D (mm)", min_value=50, value=250, step=50, key="duct_d_man")

                from core.fitting_db import get_material_roughness
                from hvac.fluid_flow import Duct, Circular
                from hvac import Quantity as Q_
                roughness = get_material_roughness(mat_key)
                duct = Duct.create(
                    length=Q_(1, "m"), fluid=solver.fluid,
                    cross_section=Circular.create(internal_diameter=Q_(diameter, "mm")),
                    volume_flow_rate=Q_(flow_ls, "L/s"),
                    wall_roughness=Q_(roughness, "mm")
                )
                height = diameter
                res = {
                    "velocity_m_s":       duct.velocity.to("m/s").magnitude,
                    "friction_pa_m":      duct.specific_pressure_drop.to("Pa/m").magnitude,
                    "equiv_diameter_mm":  diameter,
                }

            # ── Results ──
            vel  = res["velocity_m_s"]
            fric = res["friction_pa_m"]
            pv   = 0.602 * vel ** 2  # Áp suất động Pa

            st.markdown("---")
            r1, r2, r3, r4 = st.columns(4)
            r1.markdown(_status_box("Vận tốc V", f"{vel:.2f}", "m/s",
                                    "#e74c3c" if vel > 8 else "#00c48a" if vel < 6 else "#ffcc00"),
                        unsafe_allow_html=True)
            r2.markdown(_status_box("Equiv Dia De", f"{res['equiv_diameter_mm']:.0f}", "mm"), unsafe_allow_html=True)
            r3.markdown(_status_box("Trở lực ma sát", f"{fric:.2f}", "Pa/m"), unsafe_allow_html=True)
            r4.markdown(_status_box("Áp suất động Pv", f"{pv:.1f}", "Pa", "#9b59b6"), unsafe_allow_html=True)

            if vel > 8 or fric > 1.2:
                st.error("⚠️ **Tiếng ồn & Tổn thất cao** — Phù hợp hệ Khói/Công nghiệp.")
            elif vel < 6 and fric <= 1.0:
                st.success("✅ **Điều kiện tiện nghi** — Tối ưu cho văn phòng/căn hộ.")
            else:
                st.info("ℹ️ Chấp nhận được — Khu vực không yêu cầu độ ồn thấp.")

            # 🛠️ Gợi ý ống mềm (Nhìn phát biết ngay)
            if mat_key == "flexible_duct" and shape == "Round Duct":
                flex_info = TerminalSizer.get_flex_suggestion(flow_ls)
                if flex_info and not flex_info.get("overflow"):
                    st.warning(f"💡 **Thiết kế ống mềm Ø{diameter}:** Chiều dài lắp đặt lý tưởng nên **L ≤ {flex_info['l_max']} m** để tránh đọng sương & ồn.")

            # ── Fitting Quick Loss ──
            st.markdown("---")
            st.markdown("#### 🔩 Phụ kiện trong đoạn ống này (Quick Loss)")
            st.caption("Chọn số lượng từng loại phụ kiện. Tool sẽ tra bảng KS. Vương Cam → tính Pa tự động.")

            fitting_table = SYSTEM_FITTING_MAP.get(system_type, SUPPLY_FITTING_PA)
            fitting_keys = list(fitting_table.keys())
            fittings_input: dict[str, int] = {}

            with st.expander("🔩 Mở danh sách phụ kiện", expanded=False):
                n_cols = 2
                rows = [fitting_keys[i:i+n_cols] for i in range(0, len(fitting_keys), n_cols)]
                for row in rows:
                    cols = st.columns(n_cols)
                    for col, fk in zip(cols, row):
                        qty = col.number_input(
                            FITTING_DISPLAY_NAMES.get(fk, fk),
                            min_value=0, value=0, step=1,
                            key=f"fit_{fk}"
                        )
                        if qty > 0:
                            fittings_input[fk] = qty

            # Ống mềm
            col_flex, col_term = st.columns(2)
            with col_flex:
                flex_l = st.number_input("Chiều dài ống mềm (m)", min_value=0.0, value=0.0, step=0.5, key="flex_l")
            with col_term:
                n_term = st.number_input("Số miệng gió cuối nhánh", min_value=0, value=0, key="n_term")

            fit_result = calc_fitting_loss(flow_m3h, fittings_input, system_type)
            dp_flex    = calc_flex_duct_loss(flex_l)
            dp_term    = n_term * FIXED_LOSSES["mieng_gio_obd"]
            dp_local_total = fit_result["total_pa"] + dp_flex + dp_term

            if fittings_input or flex_l > 0 or n_term > 0:
                st.markdown("**📋 Kết quả trở lực cục bộ:**")
                if fit_result["breakdown"]:
                    df_fit = pd.DataFrame(fit_result["breakdown"])[["name", "qty", "pa_each", "pa_total"]]
                    df_fit.columns = ["Phụ kiện", "SL", "Pa/cái", "Tổng Pa"]
                    st.dataframe(df_fit, width='stretch', hide_index=True)
                if flex_l > 0:
                    st.caption(f"Ống mềm: {flex_l:.1f} m × {FIXED_LOSSES['ong_mem_pa_per_m']} Pa/m = **{dp_flex:.1f} Pa**")
                if n_term > 0:
                    st.caption(f"Miệng gió + OBD: {n_term} cái × 25 Pa = **{dp_term:.1f} Pa**")
                if fit_result["clamped"]:
                    st.warning("⚠️ Lưu lượng ngoài vùng bảng tra (250–6000 m³/h) — kết quả đã clamp, kiểm tra lại!")
                st.success(f"Tổng trở lực cục bộ đoạn này: **{dp_local_total:.1f} Pa**")

            # ── Add to Branch ──
            st.markdown("---")
            st.markdown("#### ➕ Thêm đoạn ống này vào Nhánh")

            col_b1, col_b2 = st.columns([2, 1])
            with col_b1:
                existing_branches = list(st.session_state.network.keys())
                branch_options = existing_branches + ["+ Tạo nhánh mới..."]
                sel_branch = st.selectbox("Chọn nhánh", branch_options, key="sel_branch")
                if sel_branch == "+ Tạo nhánh mới...":
                    new_branch_name = st.text_input("Tên nhánh mới", value="Branch A", key="new_branch")
                    branch_name = new_branch_name
                else:
                    branch_name = sel_branch

            with col_b2:
                seg_id = st.text_input("ID đoạn ống", value=f"S{sum(len(v) for v in st.session_state.network.values())+1}", key="seg_id")
                length_m = st.number_input("Chiều dài L (m)", min_value=0.1, value=5.0, step=0.5, key="seg_l")

            if st.button("➕ Thêm vào Nhánh", type="primary", width='stretch'):
                if not branch_name:
                    st.error("Hãy nhập tên nhánh!")
                else:
                    seg_data = {
                        "id":           seg_id,
                        "system":       system_type,
                        "shape":        "rect" if shape == "Rectangular Duct" else "round",
                        "material":     mat_key,
                        "q_ls":         flow_ls,
                        "q_m3h":        round(flow_m3h, 1),
                        "length_m":     length_m,
                        "velocity_ms":  round(vel, 2),
                        "friction_pa_m":round(fric, 3),
                        "dp_friction":  round(fric * length_m, 2),
                        "dp_local":     round(dp_local_total, 2),
                        "fittings":     fittings_input.copy(),
                        "flex_length_m":flex_l,
                        "n_terminals":  n_term,
                    }
                    if shape == "Rectangular Duct":
                        seg_data["size"] = f"{width}×{height} mm"
                    else:
                        seg_data["size"] = f"Ø{height} mm"

                    if branch_name not in st.session_state.network:
                        st.session_state.network[branch_name] = []
                    st.session_state.network[branch_name].append(seg_data)
                    st.success(f"✅ Đã thêm **{seg_id}** vào nhánh **{branch_name}**!")
                    st.rerun()

    # ══════════════════════════════════════════════════════════
    # TAB 2: MẠNG LƯỚI & BOM
    # ══════════════════════════════════════════════════════════
    with tab_network:
        if not st.session_state.network:
            st.info("⬅️ Chưa có dữ liệu. Vui lòng thêm đoạn ống ở tab **Tính toán**.")
            return

        # ── Summary per branch ──
        st.markdown("### 📋 Tổng hợp Mạng lưới theo Nhánh")
        summary_rows = []
        max_dp = 0.0

        for branch, segs in st.session_state.network.items():
            if not segs:
                continue
            dp = calc_branch_pressure(segs, segs[0].get("system", "supply"))
            row = {
                "Tên nhánh":        branch,
                "Hệ":               segs[0].get("system", "—"),
                "Số đoạn":          len(segs),
                "ΔP friction (Pa)": dp["dp_friction_pa"],
                "ΔP local (Pa)":    dp["dp_local_pa"],
                "ΔP fixed (Pa)":    dp["dp_fixed_pa"],
                "ΔP subtotal (Pa)": dp["dp_subtotal_pa"],
                "Safety":           dp["safety_factor"],
                "ΔP thiết kế (Pa)": dp["dp_design_pa"],
            }
            if dp["dp_design_pa"] > max_dp:
                max_dp = dp["dp_design_pa"]
            summary_rows.append(row)

        df_sum = pd.DataFrame(summary_rows)

        def _highlight_critical(row):
            return ["background-color:#3d1a1a;color:#ff6b6b" if row["ΔP thiết kế (Pa)"] == max_dp else "" for _ in row]

        # Use data_editor for summary (read-only for computed fields but allows selection/copy)
        st.data_editor(
            df_sum.style.apply(_highlight_critical, axis=1),
            width='stretch', hide_index=True, disabled=True,
            key="summary_editor"
        )
        st.caption(f"🔴 **Critical path**: ΔP thiết kế lớn nhất = **{max_dp:.1f} Pa** → dùng để chọn quạt.")

        # ── Detail per branch ──
        st.markdown("---")
        st.markdown("### 🔍 Chi tiết từng nhánh")
        for branch, segs in st.session_state.network.items():
            with st.expander(f"📌 {branch} ({len(segs)} đoạn)", expanded=False):
                df_detail = pd.DataFrame([{
                    "ID":           s["id"],
                    "Kích thước":   s.get("size","—"),
                    "Q (m³/h)":     s["q_m3h"],
                    "L (m)":        s["length_m"],
                    "V (m/s)":      s["velocity_ms"],
                    "ΔP f (Pa)":    s["dp_friction"],
                    "ΔP local (Pa)":s["dp_local"],
                } for s in segs])
                
                # Interactive editor for segment details
                edited_df = st.data_editor(
                    df_detail, 
                    width='stretch', 
                    hide_index=True,
                    num_rows="dynamic",
                    key=f"editor_{branch}"
                )
                
                # Update logic if edited (simple version: sync length and ID)
                if len(edited_df) != len(df_detail):
                    # Handle row deletion
                    new_segs = []
                    for _, row in edited_df.iterrows():
                        orig = next((s for s in segs if s["id"] == row["ID"]), None)
                        if orig:
                            orig["length_m"] = row["L (m)"]
                            new_segs.append(orig)
                    st.session_state.network[branch] = new_segs
                    st.rerun()

                if st.button(f"🗑️ Xóa nhánh {branch}", key=f"del_{branch}"):
                    del st.session_state.network[branch]
                    st.rerun()

        # ── Material Takeoff ──
        st.markdown("---")
        st.markdown("### 📦 Thống kê Vật tư (Material Takeoff)")
        bom_rows = []
        size_lengths: dict[str, float] = {}
        fitting_counts: dict[str, int] = {}
        total_flex = 0.0
        total_terminals = 0

        for branch, segs in st.session_state.network.items():
            for s in segs:
                size_key = s.get("size", "Unknown")
                size_lengths[size_key] = size_lengths.get(size_key, 0) + s["length_m"]
                total_flex += s.get("flex_length_m", 0)
                total_terminals += s.get("n_terminals", 0)
                for fk, qty in s.get("fittings", {}).items():
                    fitting_counts[fk] = fitting_counts.get(fk, 0) + qty

        for size, length in size_lengths.items():
            bom_rows.append({"Hạng mục": f"Ống tôn {size}", "Đơn vị": "m", "Số lượng": round(length, 2)})
        if total_flex > 0:
            bom_rows.append({"Hạng mục": "Ống gió mềm (Flex Duct)", "Đơn vị": "m", "Số lượng": round(total_flex, 2)})
        if total_terminals > 0:
            bom_rows.append({"Hạng mục": "Miệng gió", "Đơn vị": "cái", "Số lượng": total_terminals})
        for fk, qty in fitting_counts.items():
            bom_rows.append({"Hạng mục": FITTING_DISPLAY_NAMES.get(fk, fk), "Đơn vị": "cái", "Số lượng": qty})

        if bom_rows:
            # Editor for BOM (allows manual quantity adjustments before final export)
            st.data_editor(
                pd.DataFrame(bom_rows), 
                width='stretch', 
                hide_index=True,
                key="bom_editor"
            )


        # ── Export ──
        st.markdown("---")
        if st.button("📥 Xuất Excel BOM (2 Sheet)", type="primary", width='stretch'):
            import io
            from openpyxl import Workbook
            from openpyxl.styles import Font, PatternFill, Alignment

            wb = Workbook()

            # Sheet 1: Pressure Drop
            ws1 = wb.active
            ws1.title = "Pressure Drop"
            headers1 = ["Tên nhánh","Hệ","Số đoạn","ΔP friction (Pa)","ΔP local (Pa)","ΔP fixed (Pa)","ΔP subtotal (Pa)","Safety","ΔP thiết kế (Pa)","Critical?"]
            ws1.append(headers1)
            for row in summary_rows:
                is_crit = row["ΔP thiết kế (Pa)"] == max_dp
                ws1.append([
                    row["Tên nhánh"], row["Hệ"], row["Số đoạn"],
                    row["ΔP friction (Pa)"], row["ΔP local (Pa)"], row["ΔP fixed (Pa)"],
                    row["ΔP subtotal (Pa)"], row["Safety"], row["ΔP thiết kế (Pa)"],
                    "✓ CRITICAL" if is_crit else ""
                ])

            # Sheet 2: Material Takeoff
            ws2 = wb.create_sheet("Material Takeoff")
            ws2.append(["Hạng mục", "Đơn vị", "Số lượng"])
            for r in bom_rows:
                ws2.append([r["Hạng mục"], r["Đơn vị"], r["Số lượng"]])

            buf = io.BytesIO()
            wb.save(buf)
            buf.seek(0)
            st.download_button(
                "⬇️ Tải xuống file Excel",
                data=buf,
                file_name="duct_bom.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            )

        if st.button("🗑️ Xóa toàn bộ mạng lưới", type="secondary"):
            st.session_state.network = {}
            st.rerun()
