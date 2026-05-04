import streamlit as st

def render_converter():
    st.header("🔄 HVAC Unit Converter")
    st.info("💡 Nhập giá trị vào bất kỳ ô nào, các đơn vị khác trong cùng nhóm sẽ tự động quy đổi.")

    # CSS for compact inputs
    st.markdown("""
        <style>
        .converter-card {
            background-color: #1a1c24;
            padding: 15px;
            border-radius: 10px;
            border-left: 5px solid #00d4ff;
            margin-bottom: 20px;
        }
        </style>
    """, unsafe_allow_html=True)

    # --- Group 1: Airflow (Lưu lượng) ---
    st.subheader("💨 Lưu lượng gió (Airflow)")
    with st.container():
        c1, c2, c3 = st.columns(3)
        
        # We use a trick with session state to make it bidirectional
        if 'conv_lps' not in st.session_state: st.session_state.conv_lps = 100.0
        
        def update_airflow(source):
            if source == 'lps':
                st.session_state.conv_cmh = st.session_state.conv_lps * 3.6
                st.session_state.conv_m3min = st.session_state.conv_lps * 60 / 1000
            elif source == 'cmh':
                st.session_state.conv_lps = st.session_state.conv_cmh / 3.6
                st.session_state.conv_m3min = st.session_state.conv_cmh / 60
            elif source == 'm3min':
                st.session_state.conv_lps = st.session_state.conv_m3min * 1000 / 60
                st.session_state.conv_cmh = st.session_state.conv_m3min * 60

        # Initialize derived values if not exist
        if 'conv_cmh' not in st.session_state: update_airflow('lps')
        if 'conv_m3min' not in st.session_state: update_airflow('lps')

        with c1:
            st.number_input("L/s (LPS)", key="conv_lps", on_change=update_airflow, args=('lps',), step=1.0)
        with c2:
            st.number_input("m³/h (CMH)", key="conv_cmh", on_change=update_airflow, args=('cmh',), step=1.0)
        with c3:
            st.number_input("m³/min", key="conv_m3min", on_change=update_airflow, args=('m3min',), step=0.1)

    st.markdown("---")

    # --- Group 2: Power & Cooling (Công suất Lạnh) ---
    st.subheader("❄️ Công suất lạnh & Điện (Cooling Power)")
    
    col_type, col_val = st.columns([1, 3])
    with col_type:
        machine_type = st.radio("Loại máy", ["Máy thường (Non-Inverter)", "Biến tần (Inverter)"], horizontal=False)
    
    with col_val:
        p1, p2, p3, p4 = st.columns(4)
        
        if 'conv_btu' not in st.session_state: st.session_state.conv_btu = 9000.0
        
        def update_power(source):
            # Conversion factors based on user image
            btu_per_hp = 9000.0 if machine_type == "Máy thường (Non-Inverter)" else 9700.0 # using mid value 9700 for inverter
            kw_per_hp = 2.5 if machine_type == "Máy thường (Non-Inverter)" else 2.8
            
            if source == 'btu':
                st.session_state.conv_hp = st.session_state.conv_btu / btu_per_hp
                st.session_state.conv_kw_cool = st.session_state.conv_hp * kw_per_hp
                st.session_state.conv_ton = st.session_state.conv_btu / 12000
            elif source == 'hp':
                st.session_state.conv_btu = st.session_state.conv_hp * btu_per_hp
                st.session_state.conv_kw_cool = st.session_state.conv_hp * kw_per_hp
                st.session_state.conv_ton = (st.session_state.conv_hp * btu_per_hp) / 12000
            elif source == 'kw_cool':
                st.session_state.conv_hp = st.session_state.conv_kw_cool / kw_per_hp
                st.session_state.conv_btu = st.session_state.conv_hp * btu_per_hp
                st.session_state.conv_ton = st.session_state.conv_btu / 12000
            elif source == 'ton':
                st.session_state.conv_btu = st.session_state.conv_ton * 12000
                st.session_state.conv_hp = st.session_state.conv_btu / btu_per_hp
                st.session_state.conv_kw_cool = st.session_state.conv_hp * kw_per_hp

        if 'conv_hp' not in st.session_state: update_power('btu')
        if 'conv_kw_cool' not in st.session_state: update_power('btu')
        if 'conv_ton' not in st.session_state: update_power('btu')

        with p1:
            st.number_input("BTU/h", key="conv_btu", on_change=update_power, args=('btu',), step=100.0)
        with p2:
            st.number_input("HP (Ngựa)", key="conv_hp", on_change=update_power, args=('hp',), step=0.25)
        with p3:
            st.number_input("kW Lạnh", key="conv_kw_cool", on_change=update_power, args=('kw_cool',), step=0.1)
        with p4:
            st.number_input("Tons (RT)", key="conv_ton", on_change=update_power, args=('ton',), step=0.1)
            
    # Electric power note
    elec_kw = st.session_state.conv_hp * 0.75
    st.caption(f"⚡ **Ước tính công suất điện:** ~{elec_kw:.2f} kW điện (Dựa trên 1 HP ≈ 0.75 kW điện)")

    st.markdown("---")

    # --- Group 3: Pressure (Áp suất) ---
    st.subheader("⚖️ Áp suất (Pressure)")
    with st.container():
        pr1, pr2, pr3, pr4, pr5 = st.columns(5)
        
        if 'conv_pa' not in st.session_state: st.session_state.conv_pa = 100.0
        
        def update_pressure(source):
            # 1 Bar = 100,000 Pa = 10.2 mH2O = 100 kPa = 1.02 kgf/cm2
            if source == 'pa':
                st.session_state.conv_kpa = st.session_state.conv_pa / 1000
                st.session_state.conv_bar = st.session_state.conv_pa / 100000
                st.session_state.conv_mh2o = st.session_state.conv_bar * 10.2
                st.session_state.conv_kgf = st.session_state.conv_bar * 1.02
            elif source == 'kpa':
                st.session_state.conv_pa = st.session_state.conv_kpa * 1000
                update_pressure('pa')
            elif source == 'bar':
                st.session_state.conv_pa = st.session_state.conv_bar * 100000
                update_pressure('pa')
            elif source == 'mh2o':
                st.session_state.conv_bar = st.session_state.conv_mh2o / 10.2
                update_pressure('bar')
            elif source == 'kgf':
                st.session_state.conv_bar = st.session_state.conv_kgf / 1.02
                update_pressure('bar')

        if 'conv_kpa' not in st.session_state: update_pressure('pa')
        if 'conv_bar' not in st.session_state: update_pressure('pa')
        if 'conv_mh2o' not in st.session_state: update_pressure('pa')
        if 'conv_kgf' not in st.session_state: update_pressure('pa')

        with pr1:
            st.number_input("Pa", key="conv_pa", on_change=update_pressure, args=('pa',), step=1.0)
        with pr2:
            st.number_input("kPa", key="conv_kpa", on_change=update_pressure, args=('kpa',), step=0.1)
        with pr3:
            st.number_input("Bar", key="conv_bar", on_change=update_pressure, args=('bar',), step=0.01)
        with pr4:
            st.number_input("mH2O", key="conv_mh2o", on_change=update_pressure, args=('mh2o',), step=0.1)
        with pr5:
            st.number_input("kgf/cm²", key="conv_kgf", on_change=update_pressure, args=('kgf',), step=0.01)

    st.markdown("---")
    
    # --- Group 4: Velocity (Vận tốc) ---
    st.subheader("🏃 Vận tốc (Velocity)")
    v1, v2 = st.columns(2)
    if 'conv_ms' not in st.session_state: st.session_state.conv_ms = 5.0
    def update_velocity(source):
        if source == 'ms':
            st.session_state.conv_fpm = st.session_state.conv_ms * 196.85
        else:
            st.session_state.conv_ms = st.session_state.conv_fpm / 196.85
            
    if 'conv_fpm' not in st.session_state: update_velocity('ms')
    
    with v1:
        st.number_input("m/s", key="conv_ms", on_change=update_velocity, args=('ms',), step=0.5)
    with v2:
        st.number_input("FPM (ft/min)", key="conv_fpm", on_change=update_velocity, args=('fpm',), step=10.0)

    # Tip for new engineers
    with st.expander("📚 Gợi ý chọn thiết bị cho Kỹ sư mới"):
        st.write("""
        - **Phòng ngủ/Nhà ở:** Ưu tiên máy Inverter để chạy êm và tiết kiệm điện. Định mức thường là 1 HP cho 12-15m².
        - **Văn phòng/Showroom:** 1 HP cho 10-12m². Nếu có nhiều vách kính hoặc người ra vào, nên chọn 1 HP cho 8-10m².
        - **Máy Inverter:** Có dải công suất linh hoạt, nên 1 HP thường được định mức cao hơn một chút (~2.8 kW lạnh) so với máy thường (~2.5 kW lạnh).
        """)
