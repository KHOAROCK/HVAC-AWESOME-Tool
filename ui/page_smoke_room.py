import streamlit as st
import pandas as pd
from core.smoke_room import calculate_smoke_room
from utils.helpers import fmt_m3h, fmt_kgh, fmt_pa, fmt_n

def render_smoke_room():
    st.header("🆘 Hút khói Phòng")
    st.markdown("---")
    
    with st.sidebar.expander("ℹ️ Ghi chú tính toán", expanded=False):
        st.markdown("""
            **Logic tính toán:**
            - Nếu có Sprinkler: Chu vi cháy $P_f$ cố định 12m.
            - Nếu không có Sprinkler: $P_f = 0.38 \times \sqrt{A}$.
            - Giới hạn $P_f$ trong dải [4m - 12m].
        """)

    col1, col2 = st.columns([1, 1.2])
    
    with col1:
        st.markdown("### ⚙️ Thông số nhập")
        has_spr = st.checkbox("Phòng có hệ thống Sprinkler", value=True, key="sr_spr")
        
        A = None
        if not has_spr:
            A = st.number_input("Diện tích phòng A (m²)", min_value=1.0, value=100.0, step=10.0, key="sr_A")
        
        y = st.number_input("Khoảng cách sàn - khói y (m)", min_value=0.5, value=2.5, step=0.1, key="sr_y")
        Ks = st.number_input("Hệ số Ks", value=1.0, step=0.1, key="sr_Ks")

    try:
        res = calculate_smoke_room(A, has_spr, y, Ks)
        
        with col2:
            st.markdown("### 📊 Kết quả tính toán")
            
            st.metric("Chu vi cháy Pf", f"{res.Pf_used:.1f} m")
            st.metric("Lưu lượng quạt Qf", fmt_m3h(res.Q_fan_m3h))
            st.metric("Lưu lượng bù Qmakeup", fmt_m3h(res.Q_makeup_m3h))
            
            if res.requires_H5_warning:
                if y > 4:
                    st.warning("⚠️ Chiều cao y > 4m. Theo TCVN 5687, nên chia thành các vùng khói nhỏ hơn.")
                if res.Pf_calc and res.Pf_calc > 12:
                    st.info("ℹ️ Chu vi cháy tính toán > 12m, đã giới hạn về 12m theo tiêu chuẩn.")

            with st.expander("Chi tiết công thức", expanded=False):
                st.write(f"- Thể tích khói phòng: `{fmt_m3h(res.Q_room_m3h)}`")
                st.write(f"- Khối lượng khói G: `{fmt_kgh(res.G_kgh)}`")
                st.write(f"- 10% rò rỉ ống: `{fmt_m3h(res.G_duct_m3h)}`")
                
            st.markdown("---")
            if st.button("📤 Đưa vào Export", key="export_smoke_room", type="secondary"):
                if 'export_mgr' in st.session_state:
                    export_data = {
                        "Diện tích A (m2)": A if A else "N/A (Có Sprinkler)",
                        "Có Sprinkler": "Có" if has_spr else "Không",
                        "Khoảng cách sàn-khói y (m)": y,
                        "Hệ số Ks": Ks,
                        "Chu vi cháy Pf (m)": res.Pf_used,
                        "Lưu lượng quạt Qf (m3/h)": res.Q_fan_m3h,
                        "Lưu lượng bù Qmakeup (m3/h)": res.Q_makeup_m3h
                    }
                    st.session_state.export_mgr.add_item("smoke_room", export_data)
                    st.toast("Đã thêm vào bộ đệm Export (Hút khói phòng)")

    except Exception as e:
        st.error(f"Lỗi: {e}")
