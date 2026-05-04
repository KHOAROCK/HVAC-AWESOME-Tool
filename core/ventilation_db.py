"""
Lookup tables for Ventilation Calculator.
Standards/data basis: TCVN 5687:2024 and ASHRAE 62.1 values provided in ventilation_bridge.md.
Units:
- rp: L/s/person
- ra: L/s/m²
- density: persons/100 m²
- ez: dimensionless
- exhaust ra_exhaust: L/s/m²
"""

FRESH_AIR_DB = {
    # --- OFFICE / ADMIN ---
    "Văn phòng (Office space)": {"rp": 2.5, "ra": 0.3, "density": 5, "ez": 1.0, "std": "ASHRAE 62.1", "air_class": 1},
    "Phòng làm việc (TCVN)": {"rp": 6.9, "ra": 0.0, "density": 10, "ez": 1.0, "std": "TCVN 5687", "air_class": 1},
    "Phòng họp / Hội nghị": {"rp": 2.5, "ra": 0.3, "density": 50, "ez": 1.0, "std": "ASHRAE 62.1", "air_class": 1},
    "Phòng họp (TCVN)": {"rp": 8.3, "ra": 0.0, "density": 100, "ez": 1.0, "std": "TCVN 5687", "air_class": 1},
    "Phòng tiếp tân (Reception)": {"rp": 2.5, "ra": 0.3, "density": 30, "ez": 1.0, "std": "ASHRAE 62.1", "air_class": 1},
    "Phòng máy tính (Computer Lab)": {"rp": 2.5, "ra": 0.3, "density": 20, "ez": 1.0, "std": "ASHRAE 62.1", "air_class": 1},

    # --- FINANCIAL / SERVICES ---
    "Ngân hàng / Sảnh ngân hàng": {"rp": 3.8, "ra": 0.3, "density": 15, "ez": 1.0, "std": "ASHRAE 62.1", "air_class": 1},
    "Kho tiền / Két sắt (Vault)": {"rp": 2.5, "ra": 0.3, "density": 5, "ez": 1.0, "std": "ASHRAE 62.1", "air_class": 2},
    "Nhà thuốc (Khu vực pha chế)": {"rp": 2.5, "ra": 0.9, "density": 10, "ez": 1.0, "std": "ASHRAE 62.1", "air_class": 2},
    "Tiệm cắt tóc (Barbershop)": {"rp": 3.8, "ra": 0.3, "density": 25, "ez": 1.0, "std": "ASHRAE 62.1", "air_class": 2},
    "Thẩm mỹ viện / Làm móng": {"rp": 10.0, "ra": 0.6, "density": 25, "ez": 1.0, "std": "ASHRAE 62.1", "air_class": 2},

    # --- HOTEL / RESIDENTIAL ---
    "Phòng ngủ khách sạn": {"rp": 2.5, "ra": 0.3, "density": 10, "ez": 1.0, "std": "ASHRAE 62.1", "air_class": 1},
    "Phòng ngủ (TCVN)": {"rp": 9.7, "ra": 0.0, "density": 10, "ez": 1.0, "std": "TCVN 5687", "air_class": 1},
    "Sảnh khách sạn (Lobby)": {"rp": 3.8, "ra": 0.3, "density": 30, "ez": 1.0, "std": "ASHRAE 62.1", "air_class": 1},

    # --- FOOD & BEVERAGE ---
    "Nhà hàng / Phòng ăn": {"rp": 3.8, "ra": 0.9, "density": 70, "ez": 1.0, "std": "ASHRAE 62.1", "air_class": 2},
    "Phòng ăn (TCVN)": {"rp": 8.3, "ra": 0.0, "density": 71, "ez": 1.0, "std": "TCVN 5687", "air_class": 2},
    "Quán cà phê / Fast food": {"rp": 3.8, "ra": 0.9, "density": 100, "ez": 1.0, "std": "ASHRAE 62.1", "air_class": 2},
    "Bếp (Kitchen - cooking)": {"rp": 3.8, "ra": 0.6, "density": 20, "ez": 0.8, "std": "ASHRAE 62.1", "air_class": 2},

    # --- RETAIL ---
    "Siêu thị / Bán lẻ": {"rp": 3.8, "ra": 0.6, "density": 15, "ez": 1.0, "std": "ASHRAE 62.1", "air_class": 2},
    "Siêu thị (TCVN)": {"rp": 6.9, "ra": 0.0, "density": 8, "ez": 1.0, "std": "TCVN 5687", "air_class": 1},

    # --- SPORTS & ENTERTAINMENT ---
    "Phòng tập Gym / Aerobics": {"rp": 10.0, "ra": 0.3, "density": 40, "ez": 1.0, "std": "ASHRAE 62.1", "air_class": 2},
    "Phòng thi đấu / Sân trong nhà": {"rp": 9.7, "ra": 0.0, "density": 71, "ez": 1.0, "std": "TCVN 5687", "air_class": 1},
    "Sàn khiêu vũ / Dance floor": {"rp": 10.0, "ra": 0.3, "density": 100, "ez": 1.0, "std": "ASHRAE 62.1", "air_class": 1},
    "Khán đài thi đấu": {"rp": 3.8, "ra": 0.3, "density": 150, "ez": 1.0, "std": "ASHRAE 62.1", "air_class": 1},

    # --- EDUCATION ---
    "Lớp học (Classroom)": {"rp": 5.0, "ra": 0.6, "density": 35, "ez": 1.0, "std": "ASHRAE 62.1", "air_class": 1},
    "Hội trường / Giảng đường": {"rp": 3.8, "ra": 0.3, "density": 150, "ez": 1.0, "std": "ASHRAE 62.1", "air_class": 1},
}

# --- ASHRAE 62.1 EXHAUST RATES ---
EXHAUST_DB = {
    "Nhà vệ sinh WC / Toilet (Công cộng)": {"method": "UNIT", "rate": 25.0, "unit": "L/s/fixture", "air_class": 2},
    "Nhà vệ sinh WC / Toilet (Cá nhân)": {"method": "UNIT", "rate": 12.5, "unit": "L/s/fixture", "air_class": 2},
    "Phòng rác / Trash room": {"method": "AREA", "rate": 5.0, "unit": "L/s/m2", "air_class": 3},
    "Tầng hầm / Parking Garage": {"method": "AREA", "rate": 3.7, "unit": "L/s/m2", "air_class": 2},
    "Nhà bếp / Kitchen (Commercial)": {"method": "AREA", "rate": 3.5, "unit": "L/s/m2", "air_class": 2},
    "Phòng giặt / Laundry": {"method": "AREA", "rate": 0.6, "unit": "L/s/m2", "air_class": 2},
    "Phòng y tế / Clinic": {"method": "AREA", "rate": 5.0, "unit": "L/s/m2", "air_class": 3},
    "Phòng hóa chất / Storage": {"method": "AREA", "rate": 7.5, "unit": "L/s/m2", "air_class": 4},
    "Phòng thay đồ (Locker room)": {"method": "AREA", "rate": 2.5, "unit": "L/s/m2", "air_class": 2},
    "Tiệm cắt tóc (Barbershop)": {"method": "AREA", "rate": 2.5, "unit": "L/s/m2", "air_class": 2},
    "Thẩm mỹ viện / Beauty Salon": {"method": "AREA", "rate": 3.0, "unit": "L/s/m2", "air_class": 2},
    "Lớp học nghệ thuật (Art classroom)": {"method": "AREA", "rate": 3.5, "unit": "L/s/m2", "air_class": 2},
}

# --- TCVN 5687:2024 APPENDIX F (ACH-BASED) ---
EXHAUST_DB_TCVN = {
    "Công sở": {"ach": 6, "air_class": 1, "note": None},
    "Nhà ở, phòng ngủ": {"ach": 3, "air_class": 1, "note": None},
    "Phòng ăn khách sạn, căng tin": {"ach": 10, "air_class": 2, "note": None},
    "Cửa hàng, siêu thị": {"ach": 6, "air_class": 1, "note": None},
    "Phòng học": {"ach": 8, "air_class": 1, "note": None},
    "Phòng thí nghiệm": {"ach": 12, "air_class": 2, "note": None},
    "Thư viện": {"ach": 6, "air_class": 1, "note": None},
    "Bệnh viện": {"ach": 8, "air_class": 1, "note": None},
    "Nhà hát, rạp chiếu bóng": {"ach": 8, "air_class": 1, "note": None},
    "Sảnh, hành lang, cầu thang": {"ach": 4, "air_class": 1, "note": "Sảnh có diện tích dưới 10 m2 không yêu cầu phải có thông gió cơ khí."},
    "Phòng tắm, phòng vệ sinh": {"ach": 10, "air_class": 2, "note": None},
    "Phòng bếp (Thương nghiệp, xí nghiệp)": {"ach": 20, "air_class": 2, "note": None},
    "Ga ra ô tô": {"ach": 6, "air_class": 2, "note": "Áp dụng đối với chiều cao phòng 2,5 m. Khi chiều cao phòng trên 2,5 m, phải tính theo tỷ lệ tăng của chiều cao."},
    "Phòng máy bơm cấp thoát nước": {"ach": 8, "air_class": 2, "note": None},
}

EZ_OPTIONS = {
    "Ceiling supply, cold air (ΔT ≤ 5.5°C)": 1.0,
    "Ceiling supply, warm air": 0.8,
    "Floor supply (displacement)": 1.2,
    "Overhead supply, warm air, fan coil": 1.0,
}

AIR_CLASS_RULES = {
    1: {
        "description": "Không khí sạch, nồng độ chất ô nhiễm thấp.",
        "design": "Ưu tiên cấp gió tươi. Không bắt buộc gió thải. Nếu có, EA < 90% FA (Duy trì áp dương).",
        "recirculation": "Được phép tuần hoàn tự do.",
        "pressure": "Dương (+)"
    },
    2: {
        "description": "Nồng độ ô nhiễm vừa phải, có mùi nhẹ.",
        "design": "Bắt buộc cả cấp tươi và hút thải. EA nên xấp xỉ FA (±10%).",
        "recirculation": "Chỉ được tuần hoàn trong chính không gian đó.",
        "pressure": "Cân bằng (0)"
    },
    3: {
        "description": "Nồng độ ô nhiễm đáng kể, mùi khó chịu.",
        "design": "Bắt buộc hút thải trực tiếp. EA > FA (Duy trì áp âm).",
        "recirculation": "Không được tuần hoàn sang không gian khác.",
        "pressure": "Âm (-)"
    },
    4: {
        "description": "Chứa chất độc hại, nguy hiểm hoặc mùi cực nặng.",
        "design": "Hút thải trực tiếp 100%. EA >> FA. Duy trì áp âm tuyệt đối.",
        "recirculation": "Tuyệt đối không tuần hoàn, kể cả trong chính không gian đó.",
        "pressure": "Âm tuyệt đối (--)"
    },
}

AIR_CLASS_NOTES = {
    1: "Clean air — can recirculate freely.",
    2: "Some contaminants — limited recirculation.",
    3: "Significant contaminants — do not recirculate.",
    4: "Highly toxic/objectionable — never recirculate.",
}
