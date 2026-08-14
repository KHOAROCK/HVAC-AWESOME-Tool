import streamlit as st
import pandas as pd
from data.lookup_tables import PRESSURIZATION_SUBTYPES
from core.pressurization import calculate_pressurization, DoorGroup
from utils.helpers import fmt_m3h, fmt_m3s, fmt_mm, fmt_m2

def render_smoke_pressurization():
    st.header("🛡️ Tạo áp Chống khói")
    st.markdown("---")
    
    subtype = st.selectbox("Đối tượng tạo áp", list(PRESSURIZATION_SUBTYPES.keys()), key="sp_subtype")
    dft = PRESSURIZATION_SUBTYPES[subtype]
    st.info(f"💡 {dft['note']}")

    col1, col2 = st.columns([1, 1.2])
    
    with col1:
        st.markdown("### ⚙️ Thông số cửa & Áp suất")
        W = st.number_input("Chiều rộng cửa W (mm)", value=900.0, step=50.0, key="sp_W")
        H = st.number_input("Chiều cao cửa H (mm)", value=2200.0, step=50.0, key="sp_H")
        dp = st.number_input("ΔP thiết kế (Pa)", value=float(dft['delta_p']), step=5.0, key="sp_dp")
        
        st.markdown("### 🚪 Nhóm cửa & Tòa nhà")
        floors = st.number_input("Số tầng / Số miệng gió", value=10, min_value=1, key="sp_floors")
        n_open = st.number_input("Số cửa mở đồng thời (n_open)", value=int(dft['n_open']), min_value=1, key="sp_nopen")
        
        with st.expander("Chi tiết rò rỉ cửa đóng", expanded=False):
            nv = st.number_input("Tổng cửa vào đơn", value=max(int(floors)-int(n_open), 0), key="sp_nv")
            ov = st.number_input("Cửa vào đang mở", value=0, max_value=int(nv), key="sp_ov")
            
            ntm = st.number_input("Tổng cửa thang máy", value=0, key="sp_ntm")
            otm = st.number_input("Cửa TM đang mở", value=0, max_value=int(ntm), key="sp_otm")
            
            nd = st.number_input("Tổng cửa đôi", value=0, key="sp_nd")
            od = st.number_input("Cửa đôi đang mở", value=0, max_value=int(nd), key="sp_od")

    try:
        groups = [
            DoorGroup('vao_don', int(nv), int(ov)),
            DoorGroup('thang_may', int(ntm), int(otm)),
            DoorGroup('doi', int(nd), int(od))
        ]
        
        res = calculate_pressurization(subtype, W/1000, H/1000, groups, dp, int(n_open), int(floors))
        
        with col2:
            st.markdown("### 📊 Kết quả tính toán")
            
            st.metric("Lưu lượng quạt Qf", fmt_m3h(res.Q_fan_m3h))
            st.metric("Lực mở cửa", f"{res.door_force_N:.1f} N")
            
            if res.door_force_N > 100:
                st.error(f"🔴 {res.door_force_status}")
            elif res.door_force_N > 80:
                st.warning(f"🟡 {res.door_force_status}")
            else:
                st.success(f"🟢 {res.door_force_status}")

            st.write(f"- Thể tích rò rỉ Q1: `{fmt_m3h(res.Q1_m3s * 3600)}`")
            st.write(f"- Thể tích qua cửa mở Q2: `{fmt_m3h(res.Q2_m3s * 3600)}`")
            
            with st.expander("Thông số Van Xả Áp (PRD)", expanded=True):
                st.write(f"- Lưu lượng PRD: `{fmt_m3s(res.Q_prd_m3s)}`")
                st.write(f"- Kích thước PRD vuông: `{res.prd_square_size_mm:,.0f} x {res.prd_square_size_mm:,.0f} mm`")

            st.markdown("---")
            if st.button("📤 Đưa vào Export", key="export_smoke_pressurization", type="secondary"):
                if 'export_mgr' in st.session_state:
                    export_data = {
                        "Đối tượng tạo áp": subtype,
                        "Cửa WxH (m)": f"{W/1000} x {H/1000}",
                        "ΔP (Pa)": dp,
                        "Số cửa mở đồng thời": n_open,
                        "Lưu lượng quạt Qf (m3/h)": res.Q_fan_m3h,
                        "Lực mở cửa (N)": res.door_force_N,
                        "Kích thước PRD (mm)": f"{res.prd_square_size_mm:,.0f} x {res.prd_square_size_mm:,.0f}"
                    }
                    st.session_state.export_mgr.add_item("pressurization", export_data)
                    st.toast("Đã thêm vào bộ đệm Export (Tạo áp)")

    except Exception as e:
        st.error(f"Lỗi: {e}")
