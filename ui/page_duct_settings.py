import streamlit as st
from core.db_manager import DBManager

def render_duct_settings():
    st.header("⚙️ Cài đặt hệ thống")

    # Section 1: Standard Settings
    with st.expander("📝 Thông số môi chất & Tiêu chuẩn", expanded=True):
        col1, col2 = st.columns(2)
        with col1:
            st.number_input("Nhiệt độ khí (°C)", value=20, key="set_temp_input")
            all_mats = list(DBManager.get_materials().keys())
            st.selectbox("Vật liệu mặc định", all_mats, key="set_mat_default")
        with col2:
            st.number_input("Ma sát mục tiêu (Pa/m)", value=0.8, step=0.1, key="set_fric_input")
            st.number_input("Tỉ lệ cạnh tối đa (Aspect Ratio)", value=4.0, key="set_aspect_ratio")

    # Section 2: Material Database
    with st.expander("🏗️ Quản lý Vật liệu (Material DB)"):
        st.markdown("#### Thêm vật liệu mới")
        col_m1, col_m2, col_m3 = st.columns([2, 1, 1])
        with col_m1:
            new_mat_name = st.text_input("Tên vật liệu", placeholder="e.g. PVC Pipe", key="set_new_mat_name")
        with col_m2:
            new_mat_rough = st.number_input("Độ nhám (mm)", value=0.15, format="%.3f", key="set_new_mat_rough")
        with col_m3:
            st.markdown("<br>", unsafe_allow_html=True)
            if st.button("Thêm", key="btn_add_mat_set"):
                if new_mat_name:
                    DBManager.add_material(new_mat_name, new_mat_rough)
                    st.success(f"Đã thêm {new_mat_name}")
                    st.rerun()

        st.markdown("---")
        st.markdown("#### Danh sách hiện có")
        curr_mats = DBManager.get_materials()
        for m_name, m_data in curr_mats.items():
            m_col1, m_col2 = st.columns([4, 1])
            m_col1.write(f"**{m_name}** — Roughness: `{m_data['roughness_mm']} mm`")
            if m_col2.button("Xóa", key=f"del_mat_set_{m_name}"):
                DBManager.delete_material(m_name)
                st.rerun()
    
        if st.button("🔄 Reset Vật liệu về mặc định", key="btn_reset_mats"):
            DBManager.reset_materials()
            st.rerun()

    # Section 3: Grille Database
    with st.expander("🌀 Quản lý Miệng gió (Grille DB)"):
        st.markdown("#### Thêm loại miệng gió mới")
        with st.form("add_grille_form_set"):
            g_col1, g_col2 = st.columns(2)
            with g_col1:
                new_g_name = st.text_input("Tên kiểu miệng gió", placeholder="e.g. 4-way Diffuser")
                new_g_app = st.text_input("Ứng dụng", value="Cấp/Hồi gió")
            with g_col2:
                new_g_fa = st.number_input("Free Area (%)", value=70, min_value=1, max_value=100)
                new_g_vmax = st.number_input("Vận tốc tối đa (m/s)", value=2.5, step=0.1)
        
            if st.form_submit_button("Lưu Miệng Gió"):
                if new_g_name:
                    new_g_data = {
                        "name_vi": new_g_name,
                        "name_en": new_g_name,
                        "offset_mm": 50,
                        "free_area_percent": new_g_fa,
                        "velocity_by_application": {
                            "mac_dinh": {"min": 1.0, "max": new_g_vmax}
                        },
                        "ceiling_types": [],
                        "size_hints": {"neck_rule": "User defined"},
                        "notes": f"Ứng dụng: {new_g_app}"
                    }
                    DBManager.add_grille(new_g_name, new_g_data)
                    st.success(f"Đã lưu {new_g_name}")
                    st.rerun()

        st.markdown("---")
        st.markdown("#### Danh sách hiện có")
        curr_grilles = DBManager.get_grilles()
        for g_name, g_data in curr_grilles.items():
            gc1, gc2 = st.columns([4, 1])
            # Lấy thông tin vận tốc từ cấu trúc mới
            v_info = g_data.get("velocity_by_application", {})
            v_desc = ", ".join([f"{k}: {v['max']}m/s" for k, v in v_info.items()]) if v_info else "N/A"
            
            gc1.write(f"**{g_data.get('name_vi', g_name)}** — FA: `{g_data['free_area_percent']}%`, Vmax: `{v_desc}`")
            if gc2.button("Xóa", key=f"del_g_set_{g_name}"):
                DBManager.delete_grille(g_name)
                st.rerun()

    if st.button("🔄 Reset Miệng gió về mặc định", key="btn_reset_grilles"):
        DBManager.reset_grilles()
        st.rerun()
