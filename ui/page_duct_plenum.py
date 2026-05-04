import streamlit as st

def render_duct_plenum():
    st.header("📦 Tính toán Kích thước Hộp Box Gió")
    st.markdown("---")
    
    b_col1, b_col2 = st.columns([1, 1.5])
    
    with b_col1:
        st.markdown("### ⚙️ Thông số nhập")
        box_type = st.radio("Loại hộp box", ["Hộp gió Cấp (Supply)", "Hộp gió Hồi (Return)"], horizontal=True, key="plenum_type")
        
        cap_mode = st.radio("Đơn vị công suất", ["HP (Mã lực)", "kW (Lạnh)"], horizontal=True, key="plenum_cap_mode")
        
        if cap_mode == "HP (Mã lực)":
            cap_val = st.number_input("Công suất máy (HP)", min_value=0.5, max_value=50.0, value=2.5, step=0.5, key="plenum_cap_hp")
            hp_val = cap_val
        else:
            cap_val = st.number_input("Công suất máy (kW)", min_value=1.0, max_value=150.0, value=7.0, step=0.1, key="plenum_cap_kw")
            hp_val = cap_val / 2.8 # Approx conversion
        
        st.markdown(f"**Tương đương:** `{hp_val:.2f} HP`")

    with b_col2:
        st.markdown("### 📏 Kết quả đề xuất")
        
        if hp_val <= 2.5:
            l_min, l_max = 300, 400
        elif 3 <= hp_val <= 6:
            l_min, l_max = 500, 600
        elif 6 < hp_val <= 10:
            l_min, l_max = 700, 1000
        else:
            l_min, l_max = 1000, 1200
        
        if "Supply" in box_type:
            l_min = max(250, l_min - 100)
            l_max = max(250, l_max - 200)
            if l_max < l_min: l_max = l_min + 50
        
        res_container = st.container()
        res_container.markdown(f"""
            <div style="background-color: #1a1c24; padding: 30px; border-radius: 12px; border: 2px solid #00d4ff; text-align: center;">
                <h4 style="color: #e0e0e0; margin-bottom: 10px;">CHIỀU DÀI HỘP BOX ĐỀ XUẤT (L)</h4>
                <h1 style="color: #00d4ff; font-size: 3rem; margin: 0;">{l_min} - {l_max} <span style="font-size: 1.2rem; color: #888;">mm</span></h1>
                <p style="color: #888; margin-top: 15px;">Dựa trên tiêu chuẩn thiết kế MEP chuyên nghiệp</p>
            </div>
        """, unsafe_allow_html=True)
        
        st.info("💡 **Lưu ý:** Đầu cấp và hồi không nên ngắn dưới **250mm** trong mọi trường hợp.")
