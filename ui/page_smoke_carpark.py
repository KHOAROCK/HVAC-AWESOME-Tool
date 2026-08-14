import streamlit as st
import pandas as pd
from core.car_park import calculate_car_park
from utils.helpers import fmt_m3h, fmt_pa

def render_smoke_carpark():
    st.header("🚗 Thông gió Hầm xe")
    st.markdown("---")
    
    with st.sidebar.expander("ℹ️ Tiêu chuẩn thiết kế", expanded=False):
        st.markdown("""
            **TCVN 5687:2024:**
            - Chế độ thường: 6 ACH.
            - Chế độ sự cố: 9 ACH.
            - Nếu hầm có Ram dốc hở thỏa mãn điều kiện, có thể tính toán giảm bớt hệ thống cấp gió tươi.
        """)

    col1, col2 = st.columns([1, 1.2])
    
    with col1:
        st.markdown("### ⚙️ Thông số chung")
        h_opening = st.number_input("Chiều cao thông thủy cửa (m)", value=2.2, min_value=0.1, key="cp_h")
        a_opening = st.number_input("Tổng diện tích cửa hở (m²)", value=0.0, key="cp_a")
        d_farthest = st.number_input("Khoảng cách xa nhất (m)", value=15.0, key="cp_d")
        p1 = st.number_input("Áp suất P1 tại 6 ACH (Pa)", value=50.0, key="cp_p1")
        
        st.markdown("### 🗺️ Phân vùng (Zones)")
        if 'cp_zones' not in st.session_state:
            st.session_state.cp_zones = [{'name': 'Zone 1', 'S': 1500.0, 'H': 3.0}]
        
        def add_zone(): st.session_state.cp_zones.append({'name': f'Zone {len(st.session_state.cp_zones)+1}', 'S': 1000.0, 'H': 3.0})

        for i, z in enumerate(st.session_state.cp_zones):
            with st.expander(f"📍 {z['name']}", expanded=True):
                z['S'] = st.number_input(f"Diện tích (m²)", value=z['S'], key=f"cp_s_{i}")
                z['H'] = st.number_input(f"Chiều cao (m)", value=z['H'], key=f"cp_h_{i}")
                if len(st.session_state.cp_zones) > 1:
                    if st.button("🗑️ Xóa vùng này", key=f"cp_del_{i}"):
                        st.session_state.cp_zones.pop(i)
                        st.rerun()

        st.button("➕ Thêm vùng", on_click=add_zone)

    try:
        zones_data = [{'S_m2': z['S'], 'H_m': z['H'], 'zone_name': z['name']} for z in st.session_state.cp_zones]
        res = calculate_car_park(zones_data, h_opening, a_opening, d_farthest, p1)
        
        with col2:
            st.markdown("### 📊 Kết quả tổng hợp")
            st.info(f"🏷️ Phân loại: **{res.classification}**")
            
            st.write(f"- Tổng diện tích: `{res.S_total_m2:,.1f} m²`")
            st.write(f"- Số vùng tối thiểu: `{res.n_zone_min}`")
            st.write(f"- Áp suất P2 (tại 9 ACH): `{fmt_pa(res.P2_pa)}`")

            # Table display
            table_data = []
            for z in res.zones:
                table_data.append({
                    "Vùng": z.zone_name,
                    "Lưu lượng 6 ACH": fmt_m3h(z.Q_exhaust_6ach_m3h),
                    "Lưu lượng 9 ACH": fmt_m3h(z.Q_exhaust_9ach_m3h),
                    "Số cảm biến CO": z.n_co_sensors
                })
            st.table(pd.DataFrame(table_data))

            if res.emergency_required:
                st.warning("⚠️ Điều kiện thông gió tự nhiên không đủ. Cần hệ thống hút khói sự cố 9 ACH.")
            else:
                st.success("✅ Đủ điều kiện thông gió tự nhiên qua cửa hở.")

            st.markdown("---")
            if st.button("📤 Đưa vào Export", key="export_smoke_carpark", type="secondary"):
                if 'export_mgr' in st.session_state:
                    # Export the overall car park summary, or each zone. Let's do each zone.
                    for z in res.zones:
                        export_data = {
                            "Phân loại": res.classification,
                            "Tên Vùng": z.zone_name,
                            "Diện tích S (m2)": z.S_m2,
                            "Chiều cao H (m)": z.H_m,
                            "Lưu lượng 6 ACH (m3/h)": z.Q_exhaust_6ach_m3h,
                            "Lưu lượng 9 ACH (m3/h)": z.Q_exhaust_9ach_m3h,
                            "Cảm biến CO": z.n_co_sensors,
                            "Áp suất P2 (Pa)": res.P2_pa
                        }
                        st.session_state.export_mgr.add_item("car_park", export_data)
                    st.toast("Đã thêm vào bộ đệm Export (Hầm xe)")

    except Exception as e:
        st.error(f"Lỗi: {e}")
