"""
experience_tables.py — Bảng tra tổn thất cục bộ kinh nghiệm
Nguồn: KS. Vương Cam — NNC HVAC Technical Solutions (7/2021)
       ASHRAE Duct Fitting Database v6.0 (tham khảo)
"""

# ─────────────────────────────────────────────
# Điểm lưu lượng dùng để nội suy (m³/h)
# ─────────────────────────────────────────────
Q_POINTS = [250, 500, 750, 1000, 1500, 2000, 3000, 4000, 6000]

# ─────────────────────────────────────────────
# HỆ CẤP GIÓ (Supply) — tổn thất Pa mỗi cấu kiện
# ─────────────────────────────────────────────
SUPPLY_FITTING_PA: dict[str, list] = {
    "giam_size": [2, 1, 1, 1, 1, 1, 1, 1, 1],
    "got_giay_nhanh": [4, 5, 5, 8, 10, 12, 14, 17, 18],
    "got_giay_chinh": [1, 1, 1, 1, 1, 1, 1, 1, 1],
    "ba_nga_nhanh": [2, 3, 3, 4, 5, 6, 8, 10, 11],
    "ba_nga_chinh": [0, 0, 0, 0, 0, 0, 0, 0, 0],
    "chac_ba": [7, 8, 9, 12, 17, 19, 21, 25, 30],
    "co_90_bk_cong": [1, 1, 1, 2, 3, 3, 3, 4, 5],
    "vcd_vuong_100": [None, 1, 1, 2, 2, 3, 3, 4, 4],
    "vcd_vuong_80": [None, 2, 2, 3, 3, 5, 5, 6, 6],
    "vcd_tron_80": [9, 12, None, None, None, None, None, None, None],
    "tieu_am_chuan_05m": [None, 5.0, 6.5, 8.0, 10.0, 12.0, 13.0, 15.0, 18.0],
    "tieu_am_thuong_05m": [16.0, 9.0, 6.0, 8.0, 9.0, 8.0, 7.0, None, None],
}

# ─────────────────────────────────────────────
# HỆ HỒI / THẢI GIÓ (Return / Exhaust)
# ─────────────────────────────────────────────
RETURN_FITTING_PA: dict[str, list] = {
    "giam_size": [1, 2, 2, 2, 2, 2, 2, 2, 2],
    "got_giay_nhanh_duoi_30pct": [3, 3, 3, 4, 6, 7, 8, 10, 11],
    "got_giay_nhanh_30_50pct": [5, 6, 7, 8, 11, 13, 14, 18, 23],
    "ba_nga_nhanh": [3, 2, 2, 3, 3, 5, 5, 6, 6],
    "ba_nga_chinh": [3, 2, 2, 3, 3, 4, 4, 4, 5],
    "chac_ba": [6, 8, 8, 11, 15, 18, 19, 24, 28],
    "co_90_bk_cong": [1, 1, 1, 2, 3, 3, 3, 4, 5],
    "vcd_vuong_100": [None, 1, 1, 2, 2, 3, 3, 4, 4],
    "vcd_vuong_80": [None, 2, 2, 3, 3, 5, 5, 6, 6],
    "vcd_tron_80": [9, 12, None, None, None, None, None, None, None],
    "tieu_am_chuan_05m": [None, 5.0, 6.5, 8.0, 10.0, 12.0, 13.0, 15.0, 18.0],
    "tieu_am_thuong_05m": [16.0, 9.0, 6.0, 8.0, 9.0, 8.0, 7.0, None, None],
}

# ─────────────────────────────────────────────
# Tên hiển thị tiếng Việt (cho UI Streamlit)
# ─────────────────────────────────────────────
FITTING_DISPLAY_NAMES: dict[str, str] = {
    "giam_size": " Giảm size",
    "got_giay_nhanh": "↳ Gót giày — hướng ống nhánh",
    "got_giay_chinh": "→ Gót giày — hướng ống chính",
    "ba_nga_nhanh": "⑂ Ba ngã — hướng ống nhánh",
    "ba_nga_chinh": "⑂ Ba ngã — hướng ống chính",
    "chac_ba": "⑃ Chạc ba",
    "co_90_bk_cong": "↩ Co 90° bán kính cong",
    "vcd_vuong_100": "🔲 VCD vuông — mở 100%",
    "vcd_vuong_80": "🔲 VCD vuông — mở 80%",
    "vcd_tron_80": "⭕ VCD tròn — mở 80%",
    "got_giay_nhanh_duoi_30pct": "↳ Gót giày — LL nhánh < 30%",
    "got_giay_nhanh_30_50pct": "↳ Gót giày — LL nhánh 30–50%",
    "tieu_am_chuan_05m": "🔇 Tiêu âm chuẩn — dài 0.5m",
    "tieu_am_thuong_05m": "🔇 Tiêu âm thường — dài 0.5m",
    # Fixed losses
    "ong_mem_pa_per_m": "🎗️ Ống mềm (Pa/m)",
    "straight_duct": "📏 Ống thẳng (1.0 Pa/m)",
    "louver_tuoi_filter": "🌬️ Louver tươi + Filter",
    "louver_thai_lcct": "🌪️ Louver thải + LCCT",
    "mieng_gio_obd": "⏹️ Miệng gió + OBD",
}

# ─────────────────────────────────────────────
# Tổn thất cố định (Fixed Losses)
# ─────────────────────────────────────────────
FIXED_LOSSES: dict[str, float] = {
    "ong_mem_pa_per_m": 4.5,  # Pa/m (ống mềm flexible duct)
    "straight_duct": 1.0,  # Pa/m (ống thẳng)
    "louver_tuoi_filter": 25.0,  # Pa (louver gió tươi + filter, v=2 m/s)
    "louver_thai_lcct": 25.0,  # Pa (louver gió thải + LCCT)
    "mieng_gio_obd": 25.0,  # Pa (miệng gió + OBD)
}

# Hệ số dự phòng áp suất (Safety Factor) mặc định
SAFETY_FACTOR: dict[str, float] = {
    "supply": 1.05,  # Hệ cấp gió: +5%
    "return": 1.05,  # Hệ hồi gió: +5%
    "exhaust": 1.10,  # Hệ thải gió: +10%
    "fresh": 1.05,   # Hệ cấp gió tươi: +5%
}

# ─────────────────────────────────────────────
# Mapping loại hệ → bảng fitting tương ứng
# ─────────────────────────────────────────────
SYSTEM_FITTING_MAP: dict[str, dict] = {
    "supply": SUPPLY_FITTING_PA,
    "return": RETURN_FITTING_PA,
    "exhaust": RETURN_FITTING_PA,  # Dùng chung bảng Return/Exhaust
    "fresh": SUPPLY_FITTING_PA,    # Fresh air behaves like supply
}

# Fitting dùng riêng cho hồi/thải (không có trong Supply)
RETURN_ONLY_FITTINGS = {"got_giay_nhanh_duoi_30pct", "got_giay_nhanh_30_50pct"}
SUPPLY_ONLY_FITTINGS = {"got_giay_nhanh", "got_giay_chinh", "ba_nga_chinh"}
