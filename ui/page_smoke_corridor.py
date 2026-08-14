import streamlit as st
import pandas as pd
from core.smoke_corridor import calculate_smoke_corridor
from utils.helpers import fmt_m3h, fmt_kgh, fmt_pa, fmt_n

def render_smoke_corridor():
    st.header("🌫️ Hút khói Hành lang")
    st.markdown("---")
    
    with st.sidebar.expander("ℹ️ Hướng dẫn & Tiêu chuẩn", expanded=False):
        st.markdown("""
            **Tiêu chuẩn áp dụng:** 
            - TCVN 5687:2024
            - QCVN 06:2022/BXD
            
            **Ghi chú:**
            - Chiều cao khói $H$ tính từ sàn đến mép dưới màn ngăn khói hoặc trần.
            - Nếu trần phẳng, $H$ lấy từ 2.0m - 2.5m.
        """)

    col1, col2 = st.columns([1, 1.2])
    
    with col1:
        st.markdown("### ⚙️ Thông số nhập")
        btype = st.selectbox("Loại công trình", ["Nhà ở", "Nhà công cộng"], key="sc_type")
        B = st.number_input("Chiều rộng hành lang B (m)", min_value=0.1, value=2.0, step=0.1, key="sc_B")
        H = st.number_input("Chiều cao lớp khói H (m)", min_value=1.0, value=2.2, step=0.1, key="sc_H")
        
        with st.expander("Thông số nâng cao", expanded=False):
            Kd = st.number_input("Hệ số Kd (Dành cho Nhà CC)", value=1.0, step=0.1, key="sc_Kd")
            Av = st.number_input("Diện tích van chặn lửa Av (m²)", value=0.315, format="%.3f", key="sc_Av")
            dpv = st.number_input("Tổn thất qua van (Pa)", value=200.0, step=10.0, key="sc_dpv")
            n_closed = st.number_input("Số van đóng (Leakage)", value=0, min_value=0, key="sc_nclosed")

    try:
        res = calculate_smoke_corridor(btype, B, H, Kd, Av, dpv, n_closed)
        
        with col2:
            st.markdown("### 📊 Kết quả tính toán")
            
            st.metric("Lưu lượng khói G1", fmt_kgh(res.G1_kgh))
            st.metric("Lưu lượng quạt (Gồm 10% rò rỉ)", fmt_m3h(res.Q_fan_m3h))
            st.metric("Lưu lượng gió tươi (Makeup - 90%)", fmt_m3h(res.Q_makeup_m3h))
            
            if res.h_was_clamped:
                st.warning(f"⚠️ Chiều cao H đã được giới hạn về {res.H_used}m theo tiêu chuẩn.")
            
            with st.expander("Chi tiết thông số nội suy", expanded=True):
                st.write(f"- Hệ số nội suy n: `{fmt_n(res.n)}`")
                st.write(f"- Thể tích khói thực tế: `{fmt_m3h(res.Q1_m3h)}`")
                st.write(f"- Rò rỉ qua van đóng: `{fmt_m3h(res.G_valve_m3h)}`")

            st.markdown("---")
            if st.button("📤 Đưa vào Export", key="export_smoke_corridor", type="secondary"):
                if 'export_mgr' in st.session_state:
                    export_data = {
                        "Loại công trình": btype,
                        "Chiều rộng hành lang B (m)": B,
                        "Chiều cao lớp khói H (m)": res.H_used,
                        "Lưu lượng khói G1 (kg/h)": res.G1_kgh,
                        "Lưu lượng quạt Qf (m3/h)": res.Q_fan_m3h,
                        "Lưu lượng gió bù (m3/h)": res.Q_makeup_m3h
                    }
                    st.session_state.export_mgr.add_item("smoke_corridor", export_data)
                    st.toast("Đã thêm vào bộ đệm Export (Hút khói hành lang)")

    except Exception as e:
        st.error(f"Lỗi: {e}")
