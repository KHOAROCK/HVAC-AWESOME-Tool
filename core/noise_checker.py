"""
noise_checker.py — ASHRAE Noise / RC Budget Module
Source: ASHRAE Handbook + hvacdesign.vn
v2.1 — Production-ready rule-based noise check
"""
import math

# ─────────────────────────────────────────────
# BẢNG 2: Vận tốc ống gió chính tối đa (ASHRAE)
# Ghi chú: Ống nhánh <= 80% | Nhánh cuối -> miệng gió <= 50%
# ─────────────────────────────────────────────
DUCT_MAX_VELOCITY = {
    "in_ceiling_plenum": {
        "label": "Trong gen / Trần thạch cao chìm",
        "data": {
            45: {"rect": 17.8, "round": 25.4},
            35: {"rect": 12.7, "round": 17.8},
            25: {"rect": 8.6,  "round": 12.7},
        },
    },
    "exposed_ceiling_tile": {
        "label": "Trần thạch cao ô vuông thả",
        "data": {
            45: {"rect": 12.7, "round": 22.9},
            35: {"rect": 8.9,  "round": 15.2},
            25: {"rect": 6.1,  "round": 10.2},
        },
    },
    "below_slab_no_ceiling": {
        "label": "Dưới trần / Không có trần",
        "data": {
            45: {"rect": 10.2, "round": 19.8},
            35: {"rect": 7.4,  "round": 13.2},
            25: {"rect": 4.8,  "round": 8.6},
        },
    },
}

# ─────────────────────────────────────────────
# BẢNG 3: Vận tốc miệng gió tối đa (ASHRAE)
# Đây là vận tốc cổ miệng gió (neck velocity)
# ─────────────────────────────────────────────
TERMINAL_MAX_VELOCITY = {
    "supply": {
        "label": "Miệng gió cấp",
        "data": {45: 3.2, 40: 2.8, 35: 2.5, 30: 2.2, 25: 1.8},
    },
    "return": {
        "label": "Miệng gió hồi",
        "data": {45: 3.8, 40: 3.4, 35: 3.0, 30: 2.5, 25: 2.2},
    },
}

# ─────────────────────────────────────────────
# BẢNG 4: Độ ồn tăng thêm từ nhiều miệng gió
# ─────────────────────────────────────────────
MULTI_TERMINAL_PENALTY = {
    1: 0.0, 2: 3.0, 3: 4.8, 4: 6.0, 5: 7.0,
    6: 7.8, 7: 8.5, 8: 9.0, 9: 9.5, 10: 10.0,
}

# ─────────────────────────────────────────────
# BẢNG 5: RC mục tiêu theo công năng phòng
# ─────────────────────────────────────────────
ROOM_TYPES = [
    {"id": "private_office",      "label": "Văn phòng riêng",             "rc": 30, "dba": 35, "group": "Văn phòng"},
    {"id": "conference_room",     "label": "Phòng họp / Hội nghị",        "rc": 30, "dba": 35, "group": "Văn phòng"},
    {"id": "teleconference",      "label": "Phòng HN truyền hình",        "rc": 25, "dba": 30, "group": "Văn phòng"},
    {"id": "open_office",         "label": "Văn phòng mở",                "rc": 40, "dba": 45, "group": "Văn phòng"},
    {"id": "lobby_corridor_off",  "label": "Sảnh / Hành lang VP",         "rc": 40, "dba": 45, "group": "Văn phòng"},
    {"id": "hotel_room",          "label": "Phòng khách sạn / Suite",     "rc": 30, "dba": 35, "group": "Khách sạn"},
    {"id": "hotel_meeting",       "label": "Phòng họp / Hội tiệc KS",     "rc": 30, "dba": 35, "group": "Khách sạn"},
    {"id": "hotel_corridor",      "label": "Hành lang / Sảnh KS",         "rc": 40, "dba": 45, "group": "Khách sạn"},
    {"id": "hotel_service",       "label": "Khu dịch vụ KS",              "rc": 40, "dba": 45, "group": "Khách sạn"},
    {"id": "living_area",         "label": "Phòng sinh hoạt",             "rc": 30, "dba": 35, "group": "Nhà ở"},
    {"id": "bathroom_kitchen",    "label": "Phòng tắm / Bếp",             "rc": 35, "dba": 40, "group": "Nhà ở"},
    {"id": "patient_room",        "label": "Phòng bệnh nhân",             "rc": 30, "dba": 35, "group": "Y tế"},
    {"id": "ward",                "label": "Phòng bệnh nhiều giường",     "rc": 35, "dba": 40, "group": "Y tế"},
    {"id": "operating_room",      "label": "Phòng mổ / Thủ thuật",        "rc": 35, "dba": 40, "group": "Y tế"},
    {"id": "hospital_corridor",   "label": "Hành lang BV / Phòng khám",   "rc": 40, "dba": 45, "group": "Y tế"},
    {"id": "classroom",           "label": "Phòng học",                   "rc": 30, "dba": 35, "group": "Giáo dục"},
    {"id": "lecture_amplified",   "label": "Giảng đường (có KĐ)",         "rc": 30, "dba": 35, "group": "Giáo dục"},
    {"id": "lecture_unamplified", "label": "Giảng đường (không KĐ)",      "rc": 25, "dba": 30, "group": "Giáo dục"},
    {"id": "library",             "label": "Thư viện",                    "rc": 30, "dba": 35, "group": "Giáo dục"},
    {"id": "concert_hall",        "label": "Nhà hòa nhạc / Rạp hát",     "rc": 20, "dba": 25, "group": "Nghệ thuật"},
    {"id": "music_studio",        "label": "Studio dạy âm nhạc",          "rc": 25, "dba": 30, "group": "Nghệ thuật"},
    {"id": "music_practice",      "label": "Phòng luyện tập nhạc",        "rc": 30, "dba": 35, "group": "Nghệ thuật"},
    {"id": "church",              "label": "Nhà thờ / Đền",               "rc": 25, "dba": 30, "group": "Tôn giáo"},
    {"id": "courtroom_unampl",    "label": "Tòa án (không KĐ)",           "rc": 30, "dba": 35, "group": "Hành chính"},
    {"id": "courtroom_ampl",      "label": "Tòa án (có KĐ)",              "rc": 35, "dba": 40, "group": "Hành chính"},
    {"id": "lab_minimal",         "label": "Lab — giao tiếp tối thiểu",   "rc": 50, "dba": 55, "group": "Lab"},
    {"id": "lab_phone",           "label": "Lab — điện thoại / giao tiếp","rc": 45, "dba": 50, "group": "Lab"},
    {"id": "lab_group",           "label": "Lab — dạy nhóm",              "rc": 35, "dba": 40, "group": "Lab"},
    {"id": "gym_natatorium",      "label": "Gym / Bể bơi trong nhà",      "rc": 45, "dba": 50, "group": "Thể thao"},
    {"id": "arena_amplified",     "label": "Sân đấu lớn (có KĐ)",         "rc": 50, "dba": 55, "group": "Thể thao"},
    {"id": "restaurant",          "label": "Nhà hàng / F&B",              "rc": 40, "dba": 45, "group": "Dịch vụ"},
    {"id": "service_area",        "label": "Khu vực dịch vụ chung",       "rc": 40, "dba": 45, "group": "Dịch vụ"},
]

# Default penalties
OBD_CONSERVATIVE_DB = 5.0
OBD_AVERAGE_DB = 3.5
OTHER_SOURCES_DB = 5.0

# Status thresholds
OK_RATIO = 0.85
WARNING_RATIO = 1.00


def get_multi_terminal_penalty(n: int) -> float:
    """Độ ồn tăng thêm từ n miệng gió (Bảng 4 ASHRAE)."""
    if n <= 0:
        return 0.0
    if n <= 10:
        return MULTI_TERMINAL_PENALTY.get(n, 0.0)
    return round(10 * math.log10(n), 1)


def calc_rc_budget(
    rc_target: float,
    n_terminals: int,
    delta_obd: float = OBD_CONSERVATIVE_DB,
    delta_other: float = OTHER_SOURCES_DB,
) -> float:
    """
    Tính RC budget cho miệng gió đơn lẻ sau khi trừ các nguồn ồn.
    
    RC_budget = RC_target - delta_multi - delta_OBD - delta_other
    """
    delta_multi = get_multi_terminal_penalty(n_terminals)
    return rc_target - delta_multi - delta_obd - delta_other


def get_vmax_neck(rc_budget: float, terminal_type: str = "supply", interpolate: bool = False) -> float:
    """
    Tra Bảng 3 để lấy vận tốc cổ miệng gió tối đa (vmaxNeck).
    
    Args:
        rc_budget: RC budget tính được
        terminal_type: "supply" hoặc "return"
        interpolate: False = làm tròn xuống (bảo thủ), True = nội suy tuyến tính
    """
    table = TERMINAL_MAX_VELOCITY.get(terminal_type, TERMINAL_MAX_VELOCITY["supply"])
    data = table["data"]
    rc_levels = sorted(data.keys())  # [25, 30, 35, 40, 45]

    if rc_budget <= rc_levels[0]:
        return data[rc_levels[0]]
    if rc_budget >= rc_levels[-1]:
        return data[rc_levels[-1]]

    # Tìm khoảng RC chứa rc_budget
    lower_rc = max(r for r in rc_levels if r <= rc_budget)
    upper_rc = min(r for r in rc_levels if r >= rc_budget)

    if lower_rc == upper_rc or not interpolate:
        # Chế độ bảo thủ: làm tròn xuống
        return data[lower_rc]
    else:
        # Nội suy tuyến tính
        v_lower = data[lower_rc]
        v_upper = data[upper_rc]
        return v_lower + (rc_budget - lower_rc) / (upper_rc - lower_rc) * (v_upper - v_lower)


def get_vmax_face(vmax_neck: float, free_area_percent: float) -> float:
    """
    Tính vận tốc tối đa theo mặt danh nghĩa miệng gió.
    vmaxFaceInput = vmaxNeck / freeAreaRatio
    """
    if free_area_percent <= 0:
        return 0.0
    free_area_ratio = free_area_percent / 100.0
    return vmax_neck / free_area_ratio


def get_vmax_duct(rc_target: float, duct_location: str, duct_shape: str = "rect") -> float:
    """
    Tra Bảng 2 để lấy vận tốc ống gió chính tối đa.
    """
    location_data = DUCT_MAX_VELOCITY.get(duct_location)
    if not location_data:
        return None
    rc_levels = sorted(location_data["data"].keys())
    lower_rc = max((r for r in rc_levels if r <= rc_target), default=rc_levels[0])
    data = location_data["data"][lower_rc]
    return data.get(duct_shape, data["rect"])


def evaluate_terminal_noise(
    v_actual: float,
    vmax_neck: float,
    velocity_basis: str = "neck",
    free_area_percent: float = 100.0,
) -> dict:
    """
    Đánh giá trạng thái độ ồn miệng gió.
    
    velocity_basis: "neck" = so với vmaxNeck, "face" = so với vmaxFaceInput
    Trả về: {"status": "ok"/"warning"/"violation", "ratio": float, "message": str}
    """
    if velocity_basis == "face":
        vmax_compare = get_vmax_face(vmax_neck, free_area_percent)
    else:
        vmax_compare = vmax_neck

    if vmax_compare <= 0:
        return {"status": "ok", "ratio": 0.0, "message": "Không thể tính toán."}

    ratio = v_actual / vmax_compare

    if ratio <= OK_RATIO:
        return {
            "status": "ok",
            "ratio": ratio,
            "message": f"✅ ĐẠT TỐT — Vận tốc {v_actual:.2f} m/s ≤ 85% Vmax ({vmax_compare * OK_RATIO:.2f} m/s)",
        }
    elif ratio <= WARNING_RATIO:
        return {
            "status": "warning",
            "ratio": ratio,
            "message": f"⚠️ GẦN GIỚI HẠN — Vận tốc {v_actual:.2f} m/s gần Vmax ({vmax_compare:.2f} m/s). Nên tăng kích thước cổ.",
        }
    else:
        return {
            "status": "violation",
            "ratio": ratio,
            "message": f"🔴 VI PHẠM — Vận tốc {v_actual:.2f} m/s > Vmax ({vmax_compare:.2f} m/s). Phải tăng kích thước hoặc đổi loại miệng gió!",
        }


def get_room_type_list() -> list:
    """Trả về danh sách công năng phòng gộp theo nhóm."""
    return ROOM_TYPES


def get_room_rc(room_id: str) -> dict:
    """Tra RC và dBA theo room_id."""
    for r in ROOM_TYPES:
        if r["id"] == room_id:
            return r
    return None
