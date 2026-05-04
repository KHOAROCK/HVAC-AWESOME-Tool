import streamlit as st
import pandas as pd
from core.solver import DuctSolver
from core.network_builder import NetworkBuilder
from core.db_manager import DBManager
from core.terminal_sizing import get_grille_info, TerminalSizer
from ui.page_tree import render_tree

def render_duct_sizing():
    st.header("🧮 HVAC Calculator & Builder")

    # Initialize Manual Storage in session state if not exists
    if 'manual_segments' not in st.session_state:
        st.session_state.manual_segments = []
    if 'results' not in st.session_state:
        st.session_state.results = []
    if 'network_data' not in st.session_state:
        st.session_state.network_data = None

    tab_input, tab_tree, tab_results = st.tabs([
        "📥 Nhập liệu & Tính toán", 
        "🌳 Sơ đồ cây (Tree View)", 
        "📊 Kết quả (Results)"
    ])

    with tab_input:
        # --- UI LAYOUT: 2 Columns ---
        col_env, col_calc = st.columns([1.2, 2])
    
        # ==========================================
        # LEFT COLUMN: ENVIRONMENT & SETTINGS
        # ==========================================
        with col_env:
            st.markdown("### ⚙️ Môi chất & Vật liệu")
        
            temp = st.number_input("Nhiệt độ gió trong ống (°C)", value=20, key="sizing_temp")
        
            all_materials = DBManager.get_materials()
            mat_display = st.selectbox(
                "Vật liệu ống", 
                options=list(all_materials.keys()),
                format_func=lambda x: all_materials[x].get('name', x),
                key="sizing_mat"
            )
            mat_key = mat_display
        
            target_fric = st.number_input("Ma sát mục tiêu (Pa/m) - Dùng cho Auto", value=0.8, step=0.1, key="sizing_fric")
        
            # Init Solver to get fluid properties
            solver = DuctSolver(temp_c=temp)
            rho = solver.fluid.rho.to('kg/m**3').magnitude
            mu = solver.fluid.mu.to('Pa*s').magnitude
        
            st.markdown("---")
            st.markdown(f"**Density (ρ):** `{rho:.4f} kg/m³`")
            st.markdown(f"**Dynamic Viscosity (μ):** `{mu:.2e} Pa·s`")
    
        # ==========================================
        # RIGHT COLUMN: CALCULATOR & ADD NODE
        # ==========================================
        with col_calc:
            calc_mode = st.radio("Chế độ tính toán", ["Ống gió (Duct)", "Miệng gió (Air Terminal)"], horizontal=True, key="sizing_mode")
            st.markdown("---")
        
            if calc_mode == "Ống gió (Duct)":
                st.markdown("### 📐 Thông số ống dẫn")
            
                shape = st.radio("Hình dạng ống", ["Rectangular Duct", "Round Duct"], horizontal=True, key="sizing_shape")
            
                col_q, col_w, col_h = st.columns(3)
                with col_q:
                    flow = st.number_input("Air flow (Q) [l/s]", min_value=1, value=300, key="duct_flow")
            
                if shape == "Rectangular Duct":
                    with col_w:
                        width = st.number_input("Width (W) [mm]", min_value=50, value=300, step=50, key="duct_w")
                    with col_h:
                        auto_h = st.checkbox("Tính H tự động", value=True, key="duct_auto_h")
                        if auto_h:
                            temp_res = solver.size_rectangular(flow, target_fric, width_mm=width, material=mat_key)
                            height = st.number_input("Height (H) [mm]", value=int(temp_res['height_mm']), disabled=True, key="duct_h_auto")
                        else:
                            height = st.number_input("Height (H) [mm]", min_value=50, value=250, step=50, key="duct_h_man")
                
                    res = solver.size_rectangular(flow, target_friction_pa_m=0, width_mm=width, height_mm=height, material=mat_key)
                
                else:
                    with col_w:
                        is_flex = mat_key.lower() == "flexible_duct" or "flexible" in mat_key.lower()
                        auto_d = st.checkbox("Tính D tự động", value=True, key="duct_auto_d")
                        flex_sizes = [100, 150, 200, 250, 300, 350]
                        
                        if auto_d:
                            temp_res = solver.size_circular(flow, target_fric, material=mat_key)
                            calc_d = int(temp_res['diameter_mm'])
                            if is_flex:
                                diameter = next((s for s in flex_sizes if s >= calc_d), flex_sizes[-1])
                                st.number_input("Diameter (D) [mm]", value=diameter, disabled=True, key="duct_d_auto_flex")
                            else:
                                diameter = st.number_input("Diameter (D) [mm]", value=calc_d, disabled=True, key="duct_d_auto")
                        else:
                            if is_flex:
                                diameter = st.selectbox("Diameter (D) [mm]", flex_sizes, index=2, key="duct_d_man_flex")
                            else:
                                diameter = st.number_input("Diameter (D) [mm]", min_value=50, value=250, step=50, key="duct_d_man")
                    
                    if is_flex:
                        st.markdown("""
                            <div style="background-color: #1a1c24; padding: 15px; border-radius: 8px; border-left: 5px solid #00d4ff; margin-bottom: 20px;">
                                <h5 style="color: #00d4ff; margin-top: 0;">📜 HƯỚNG DẪN THIẾT KẾ ỐNG MỀM</h5>
                                <table style="width: 100%; color: #e0e0e0; font-size: 0.9rem;">
                                    <tr><td>Ø100</td><td>➔</td><td><b>L ≤ 1.0 m</b></td></tr>
                                    <tr><td>Ø150</td><td>➔</td><td><b>L ≤ 1.5 m</b></td></tr>
                                    <tr><td>Ø200</td><td>➔</td><td><b>L ≤ 2.0 m</b></td></tr>
                                    <tr><td>Ø250 - Ø350</td><td>➔</td><td><b>L ≤ 3.0 m</b></td></tr>
                                </table>
                            </div>
                        """, unsafe_allow_html=True)
                
                    from core.fitting_db import get_material_roughness
                    from hvac.fluid_flow import Duct, Circular
                    from hvac import Quantity as Q_
                    roughness = get_material_roughness(mat_key)
                    duct = Duct.create(
                        length=Q_(1, 'm'),
                        fluid=solver.fluid,
                        cross_section=Circular.create(internal_diameter=Q_(diameter, 'mm')),
                        volume_flow_rate=Q_(flow, 'L/s'),
                        wall_roughness=Q_(roughness, 'mm')
                    )
                    res = {
                        'velocity_m_s': duct.velocity.to('m/s').magnitude,
                        'friction_pa_m': duct.specific_pressure_drop.to('Pa/m').magnitude,
                        'equiv_diameter_mm': diameter
                    }

                st.markdown("---")
                o1, o2, o3 = st.columns(3)
                vel = res['velocity_m_s']
                fric = res['friction_pa_m']
                o1.metric("Velocity (V)", f"{vel:.3f} m/s")
                o2.metric("Equivalent Dia (De)", f"{res['equiv_diameter_mm']:.1f} mm")
                o3.metric("Friction loss", f"{fric:.3f} Pa/m")
            
                if vel > 8 or fric > 1.2:
                    st.warning("⚠️ Ồn, tổn thất áp cao phù hợp thông gió sự cố, công nghiệp")
                elif vel < 6 and fric <= 1.0:
                    st.success("✅ Phù hợp điều kiện tiện nghi")
                else:
                    st.info("ℹ️ Chấp nhận được ở một số khu vực")

                st.markdown("### ➕ Thêm vào mạng lưới")
                with st.form("add_segment_form", clear_on_submit=False):
                    col_f1, col_f2, col_f3 = st.columns(3)
                    with col_f1:
                        id_seg = st.text_input("ID", value=f"S{len(st.session_state.manual_segments)+1}")
                    with col_f2:
                        from_n = st.text_input("Từ Node", value="AHU" if not st.session_state.manual_segments else st.session_state.manual_segments[-1]['to_node'])
                    with col_f3:
                        to_n = st.text_input("Đến Node")
                    length = st.number_input("Chiều dài đoạn ống (m)", min_value=0.1, value=5.0)
                    if st.form_submit_button("Thêm đoạn ống"):
                        if id_seg and from_n and to_n:
                            seg_data = {
                                'segment_id': id_seg, 'from_node': from_n, 'to_node': to_n,
                                'flow_l_s': flow, 'length_m': length,
                                'shape': "rectangular" if shape == "Rectangular Duct" else "circular",
                                'material': mat_key, 'type': 'duct'
                            }
                            if shape == "Rectangular Duct": seg_data['width_mm'] = width
                            else: seg_data['width_mm'] = diameter
                            st.session_state.manual_segments.append(seg_data)
                            st.success(f"Đã thêm {id_seg} vào hệ thống!")
                            st.rerun()
        
            else:
                # AIR TERMINAL MODE
                st.markdown("### 🌀 Thông số miệng gió")
                all_grilles = DBManager.get_grilles()
                grille_types = list(all_grilles.keys())
                g_type = st.selectbox("Grille type", grille_types, key="term_type")
                g_info = get_grille_info(g_type)
                
                v_max = g_info['v_face_max']
                fa_pct = g_info['free_area_percent']
                
                st.info(f"**Thông số chuẩn:** Vmax = {v_max} m/s | Free Area = {fa_pct}%")
            
                st.markdown("**Kích thước cổ miệng gió (Neck Size)**")
                col_n1, col_n2 = st.columns(2)
                with col_n1:
                    neck_w = st.number_input("Neck width W (mm)", min_value=50, value=450, step=50, key="term_w")
                with col_n2:
                    neck_h = st.number_input("Neck height H (mm)", min_value=50, value=450, step=50, key="term_h")
                
                # --- NEW: QUICK SIZING (STANDARD FLOW) ---
                neck_area = (neck_w / 1000.0) * (neck_h / 1000.0)
                std_flow_m3h = v_max * neck_area * (fa_pct / 100.0) * 3600
                std_flow_ls = std_flow_m3h / 3.6
                
                real_flow_per_unit = 0.0 # Initialize to avoid NameError
                
                st.markdown(f"""
                    <div style="background-color: #1a1c24; padding: 15px; border-radius: 8px; border: 1px solid #00d4ff; margin-bottom: 20px;">
                        <span style="color: #00d4ff; font-weight: bold;">🎯 Năng suất chuẩn (tại {v_max} m/s):</span><br>
                        <span style="font-size: 1.2rem; font-weight: bold;">{std_flow_ls:.1f} L/s</span> 
                        <span style="color: #888;">({std_flow_m3h:.0f} m³/h)</span>
                    </div>
                """, unsafe_allow_html=True)
                
                st.markdown("#### ⚡ Chia nhanh số lượng miệng")
                qc1, qc2 = st.columns(2)
                with qc1:
                    total_room_flow = st.number_input("Tổng lưu lượng phòng (L/s)", min_value=0.0, value=0.0, step=10.0, key="quick_total_flow")
                
                if total_room_flow > 0:
                    theo_units = total_room_flow / std_flow_ls
                    with qc2:
                        actual_units = st.number_input("Số lượng miệng thực tế", min_value=1, value=max(1, round(theo_units)), key="quick_units")
                    
                    real_flow_per_unit = total_room_flow / actual_units
                    real_vel = (real_flow_per_unit / 1000.0) / (neck_area * (fa_pct / 100.0))
                    
                    st.success(f"Gợi ý lý thuyết: **{theo_units:.2f}** miệng. Ông chọn: **{actual_units}** miệng.")
                    
                    c_r1, c_r2 = st.columns(2)
                    c_r1.metric("Lưu lượng thực/miệng", f"{real_flow_per_unit:.1f} L/s")
                    c_r2.metric("Vận tốc thực tế", f"{real_vel:.2f} m/s", delta=f"{real_vel - v_max:.2f}" if real_vel > v_max else None, delta_color="inverse")
                    
                    if real_vel > v_max:
                        st.error(f"⚠️ Vận tốc {real_vel:.2f} m/s vượt ngưỡng {v_max} m/s. Nên tăng số lượng miệng hoặc kích thước!")
                    else:
                        st.info("✅ Vận tốc nằm trong ngưỡng cho phép.")
                
                st.markdown("---")
                st.markdown("#### 🔍 Kiểm tra miệng gió đơn lẻ")
                flow_term = st.number_input("Airflow Q (Check đơn lẻ) [l/s]", min_value=1, value=int(real_flow_per_unit) if total_room_flow > 0 else 275, key="term_flow_input")
            
                face_vel = TerminalSizer.calculate_face_velocity(flow_term, neck_w, neck_h, fa_pct)
                status, msg = TerminalSizer.evaluate_grille(g_type, face_vel)
            
                st.markdown(f"<h4 style='text-align: center;'>Face Velocity: <span style='color: #00d4ff;'>{face_vel:.2f} m/s</span></h4>", unsafe_allow_html=True)
                if status == "success":
                    st.success(msg)
                else:
                    st.error(msg)

                st.markdown("### ➕ Thêm vào mạng lưới")
                with st.form("add_terminal_form", clear_on_submit=False):
                    col_f1, col_f2 = st.columns(2)
                    with col_f1:
                        id_seg = st.text_input("ID (Tên Terminal)", value=f"Diffuser_{len(st.session_state.manual_segments)+1}")
                    with col_f2:
                        from_n = st.text_input("Gắn vào Node", value="branchA" if not st.session_state.manual_segments else st.session_state.manual_segments[-1]['to_node'])
                    if st.form_submit_button("Thêm Miệng Gió"):
                        if id_seg and from_n:
                            seg_data = {
                                'segment_id': id_seg, 'from_node': from_n, 'to_node': id_seg,
                                'flow_l_s': flow_term, 'length_m': 0.1, 'shape': "rectangular",
                                'material': mat_key, 'width_mm': neck_w, 'type': 'terminal', 'grille_type': g_type
                            }
                            st.session_state.manual_segments.append(seg_data)
                            st.success(f"Đã thêm miệng gió {id_seg} vào hệ thống!")
                            st.rerun()

        st.divider()
        col_list, col_calc_btn = st.columns([3, 1])
        with col_list:
            st.markdown("### 📋 Danh sách đoạn ống trong hệ thống")
            if st.session_state.manual_segments:
                st.dataframe(pd.DataFrame(st.session_state.manual_segments), use_container_width=True)
                if st.button("🗑️ Xóa hệ thống"):
                    st.session_state.manual_segments = []
                    st.rerun()
    
        with col_calc_btn:
            st.markdown("### 🚀 Tính toán Tree View")
            if st.button("BUILD NETWORK", use_container_width=True, type="primary"):
                with st.spinner("Đang tính toán toàn bộ hệ thống..."):
                    try:
                        builder = NetworkBuilder(temp_c=temp)
                        if st.session_state.manual_segments:
                            network, results = builder.from_data(st.session_state.manual_segments, target_friction=target_fric)
                            st.session_state.network_data = network
                            st.session_state.results = results
                            st.success("Hoàn tất! Sang Tab Tree View để xem.")
                        else:
                            st.warning("Hệ thống chưa có đoạn ống nào.")
                    except Exception as e:
                        st.error(f"Lỗi: {e}")

    with tab_tree:
        st.header("Sơ đồ mạng lưới ống gió")
        if st.session_state.results:
            render_tree(st.session_state.results)
        else:
            st.warning("Vui lòng nhập liệu để xem sơ đồ.")

    with tab_results:
        st.header("Bảng kết quả tính toán")
        if st.session_state.results:
            df = pd.DataFrame(st.session_state.results)
            st.dataframe(df.style.applymap(
                lambda x: 'color: #E74C3C' if isinstance(x, float) and x > 8 else '',
                subset=['velocity']
            ), use_container_width=True)
            csv = df.to_csv(index=False).encode('utf-8')
            st.download_button("📥 Tải bảng Excel (CSV)", csv, "results.csv", "text/csv")
        else:
            st.info("Chưa có dữ liệu tính toán.")
