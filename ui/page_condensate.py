import streamlit as st
import pandas as pd
from core.condensate_sizer import CondensateSizer, DRAIN_PIPE_CAPACITY

def render_condensate():
    st.header("💧 Condensate & Drain Sizing")
    
    ctab1, ctab2, ctab3, ctab4 = st.tabs([
        "📊 Sơ bộ (HP)", 
        "🔬 Tâm ẩm (Chính xác)", 
        "📅 Tích lũy tháng", 
        "📏 Tra bảng ống"
    ])
    
    with ctab1:
        st.subheader("Tính nhanh theo công suất máy")
        col1, col2 = st.columns(2)
        with col1:
            cap_kw = st.number_input("Tổng công suất lạnh (kW)", min_value=1.0, value=11.2, step=0.1)
            is_inv = st.checkbox("Máy Inverter", value=True)
        with col2:
            qty = st.number_input("Số lượng máy", min_value=1, value=1)
            sf = st.slider("Hệ số an toàn ống (%)", 50, 100, 80) / 100.0
            
        flow_hp = CondensateSizer.calculate_by_hp(cap_kw, qty, is_inv)
        pipe_size = CondensateSizer.get_pipe_size(flow_hp, sf)
        
        st.markdown(f"""
        <div style="background-color: #1a1c24; padding: 20px; border-radius: 10px; border-left: 5px solid #00d4ff;">
            <h3>Kết quả sơ bộ:</h3>
            <p>Lưu lượng nước ngưng: <span style="color: #00d4ff; font-size: 24px; font-weight: bold;">{flow_hp:.2f} L/h</span></p>
            <p>Ống xả khuyến nghị: <span style="color: #00d4ff; font-size: 24px; font-weight: bold;">Φ{pipe_size}</span></p>
        </div>
        """, unsafe_allow_html=True)

    with ctab2:
        st.subheader("Tính toán chính xác theo Psychrometric")
        st.info("Công thức: Gnn = 3600 × m × ρ × (d1 - d2)")
        
        c21, c22 = st.columns(2)
        with c21:
            st.markdown("**Trạng thái không khí vào Coil**")
            t_in = st.number_input("Nhiệt độ (Tdb) [°C]", value=27.0, key="c_tin")
            rh_in = st.number_input("Độ ẩm (RH) [%]", value=70.0, key="c_rhin")
            airflow = st.number_input("Lưu lượng gió [m³/h]", value=2000.0)
        with c22:
            st.markdown("**Trạng thái không khí ra Coil**")
            t_out = st.number_input("Nhiệt độ (Tdb) [°C]", value=14.0, key="c_tout")
            rh_out = st.number_input("Độ ẩm (RH) [%]", value=95.0, key="c_rhout")
            sf_exact = st.slider("Hệ số an toàn ống (%)", 50, 100, 80, key="sf_exact") / 100.0
            
        flow_ex, q_cool = CondensateSizer.calculate_psychrometric(airflow, t_in, rh_in, t_out, rh_out)
        pipe_ex = CondensateSizer.get_pipe_size(flow_ex, sf_exact)
        
        st.divider()
        res1, res2, res3 = st.columns(3)
        res1.metric("Nước ngưng (L/h)", f"{flow_ex:.2f}")
        res2.metric("Công suất lạnh (kW)", f"{q_cool:.2f}")
        res3.metric("Size ống xả", f"Φ{pipe_ex}")

    with ctab3:
        st.subheader("Dự toán tích lũy nước ngưng theo năm")
        st.caption("Dữ liệu khí hậu mặc định: TP.HCM. Tính toán dựa trên hòa trộn Gió tươi + Gió hồi.")
        
        col_m1, col_m2 = st.columns(2)
        with col_m1:
            v_supply = st.number_input("Tổng lưu lượng gió cấp [m³/h]", value=20000.0)
            fresh_pct = st.slider("Tỉ lệ gió tươi (%)", 0, 100, 15) / 100.0
        with col_m2:
            t_room = st.number_input("Nhiệt độ phòng (°C)", value=25.0)
            rh_room = st.number_input("Độ ẩm phòng (%)", value=50.0)
            
        # Logic: Recalculate only if inputs change, otherwise allow manual edits to persist
        input_hash = f"{v_supply}_{fresh_pct}_{t_room}_{rh_room}"
        if 'last_condensate_hash' not in st.session_state or st.session_state.last_condensate_hash != input_hash:
            st.session_state.last_condensate_hash = input_hash
            monthly_flows = CondensateSizer.calculate_monthly_accumulation(v_supply, fresh_pct, t_room, rh_room)
            st.session_state.df_monthly = pd.DataFrame({
                "Tháng": [str(m) for m in monthly_flows.keys()],
                "Nước ngưng (L/h)": list(monthly_flows.values())
            })

        st.markdown("💡 *Ông có thể click vào bảng bên dưới để **tinh chỉnh** lại số liệu nếu thấy chưa chuẩn:*")
        
        # Edit Table
        edited_df = st.data_editor(
            st.session_state.df_monthly,
            column_config={
                "Tháng": st.column_config.TextColumn(disabled=True),
                "Nước ngưng (L/h)": st.column_config.NumberColumn(format="%.2f")
            },
            hide_index=True,
            width='stretch',
            key="condensate_editor"
        )
        # Update session state with edited values
        st.session_state.df_monthly = edited_df
        
        # Display Chart using edited values
        st.bar_chart(edited_df.set_index("Tháng"))
        
        total_year_m3 = edited_df["Nước ngưng (L/h)"].sum() * 24 * 30 / 1000.0
        st.success(f"**Tổng lượng nước ngưng ước tính (chạy 24/7):** ~{total_year_m3:.1f} m³/năm")

    with ctab4:
        st.subheader("Bảng tra cứu công suất ống thoát nước")
        st.markdown("""
        Bảng tra dựa trên công thức Manning cho ống thoát nước ngang (Horizontal) tại độ dốc 1%.
        """)
        
        data = []
        for size, cap in DRAIN_PIPE_CAPACITY.items():
            data.append({
                "Đường kính (mm)": f"Φ{size}",
                "Công suất 100% (L/h)": f"{cap:.1f}",
                "Đề xuất (80% SF) [L/h]": f"{cap * 0.8:.1f}",
                "Loại": "Ống ngang (1%)"
            })
        
        st.table(pd.DataFrame(data))
        st.warning("⚠️ Lưu ý: Tuyệt đối không dùng ống Φ49 cho tuyến thoát nước ngang, hãy dùng Φ42 thay thế.")
