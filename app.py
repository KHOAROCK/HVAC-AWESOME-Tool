import streamlit as st
import os
import pandas as pd
import sys
import warnings

# Add python-hvac to path
current_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.abspath(os.path.join(current_dir, "../.."))
repo_path = os.path.join(project_root, "Repositories", "python-hvac")

if repo_path not in sys.path:
    sys.path.append(repo_path)

# Suppress CoolProp surface tension warnings for single-phase air
from hvac.fluids.exceptions import CoolPropWarning
warnings.simplefilter('ignore', CoolPropWarning)

# Page config
st.set_page_config(page_title="MEP Awesome Tools", page_icon="🚀", layout="wide")

# Custom CSS for Premium Look
st.markdown("""
    <style>
    .main { background-color: #0e1117; }
    .stApp { color: #e0e0e0; }
    div[data-testid="column"] {
        background-color: #1a1c24;
        border-radius: 8px;
        padding: 20px;
        border: 1px solid #30333d;
        box-shadow: 0 4px 6px rgba(0,0,0,0.3);
    }
    div[data-testid="column"] > div[data-testid="column"] {
        background-color: transparent;
        border: none;
        padding: 0;
        box-shadow: none;
    }
    .stTabs [data-baseweb="tab-list"] { gap: 20px; }
    .stTabs [data-baseweb="tab"] {
        height: 50px;
        white-space: pre-wrap;
        background-color: #1a1c24;
        border-radius: 4px 4px 0px 0px;
        padding: 10px;
    }
    .stTabs [aria-selected="true"] {
        background-color: #262730 !important;
        border-bottom: 2px solid #00d4ff !important;
    }
    div[data-testid="stMetricValue"] { color: #00d4ff; }
    </style>
    """, unsafe_allow_html=True)

# Session State Initialization
if 'network_data' not in st.session_state: st.session_state.network_data = None
if 'results' not in st.session_state: st.session_state.results = {}
if 'manual_segments' not in st.session_state: st.session_state.manual_segments = []

def main():
    st.sidebar.title("🚀 MEP Awesome Tools")
    st.sidebar.markdown("---")

    # Category Selection
    category = st.sidebar.selectbox("📂 Phân loại hệ thống", [
        "📐 THIẾT KẾ ỐNG GIÓ",
        "🚒 HỆ THỐNG PCCC (Phase 2)",
        "🍃 THÔNG GIÓ & TIỆN ÍCH",
        "⚙️ CÀI ĐẶT & CÔNG CỤ"
    ])

    st.sidebar.markdown("---")

    if category == "📐 THIẾT KẾ ỐNG GIÓ":
        tool = st.sidebar.radio("📌 Chọn công cụ", [
            "📐 Sizing & Network",
            "🧊 Hộp Box Gió (Plenum)"
        ])
        
        if tool == "📐 Sizing & Network":
            from ui.page_duct_sizing import render_duct_sizing
            render_duct_sizing()
        elif tool == "🧊 Hộp Box Gió (Plenum)":
            from ui.page_duct_plenum import render_duct_plenum
            render_duct_plenum()

    elif category == "🚒 HỆ THỐNG PCCC (Phase 2)":
        tool = st.sidebar.radio("📌 Chọn công cụ", [
            "🌫️ Hút khói Hành lang",
            "🆘 Hút khói Phòng",
            "🛡️ Tạo áp Chống khói"
        ])
        
        if tool == "🌫️ Hút khói Hành lang":
            from ui.page_smoke_corridor import render_smoke_corridor
            render_smoke_corridor()
        elif tool == "🆘 Hút khói Phòng":
            from ui.page_smoke_room import render_smoke_room
            render_smoke_room()
        elif tool == "🛡️ Tạo áp Chống khói":
            from ui.page_smoke_pressurization import render_smoke_pressurization
            render_smoke_pressurization()

    elif category == "🍃 THÔNG GIÓ & TIỆN ÍCH":
        tool = st.sidebar.radio("📌 Chọn công cụ", [
            "🚗 Thông gió Hầm xe",
            "🍃 Thông Gió (ASHRAE/TCVN)",
            "💧 Nước ngưng (Condensate)"
        ])
        
        if tool == "🚗 Thông gió Hầm xe":
            from ui.page_smoke_carpark import render_smoke_carpark
            render_smoke_carpark()
        elif tool == "🍃 Thông Gió (ASHRAE/TCVN)":
            from ui.page_ventilation import render_ventilation
            render_ventilation()
        elif tool == "💧 Nước ngưng (Condensate)":
            from ui.page_condensate import render_condensate
            render_condensate()

    elif category == "⚙️ CÀI ĐẶT & CÔNG CỤ":
        tool = st.sidebar.radio("📌 Chọn công cụ", [
            "🔄 Quy đổi đơn vị",
            "🔧 Cài đặt hệ thống"
        ])
        
        if tool == "🔄 Quy đổi đơn vị":
            from ui.page_converter import render_converter
            render_converter()
        elif tool == "🔧 Cài đặt hệ thống":
            from ui.page_duct_settings import render_duct_settings
            render_duct_settings()

    st.sidebar.markdown("---")
    st.sidebar.caption("Antigravity - AI HVAC Assistant v2.0")

if __name__ == "__main__":
    main()
