"""IAQ constants, thresholds, and configurable standard references."""
from typing import Dict

# CO₂ thresholds in ppm.
# These are dashboard classification bands, not legal compliance by themselves.
CO2_THRESHOLDS: Dict[str, float] = {
    "good_max": 800.0,
    "acceptable_max": 1000.0,
    "poor_max": 1500.0,
}

# PM2.5 thresholds in µg/m³. Configurable for project standard mapping.
PM25_THRESHOLDS: Dict[str, float] = {
    "good_max": 12.0,
    "acceptable_max": 35.0,
    "poor_max": 55.0,
}

THERMAL_THRESHOLDS = {
    "temp_good_min": 23.0,
    "temp_good_max": 27.0,
    "rh_good_min": 40.0,
    "rh_good_max": 70.0,
    "temp_acceptable_min": 20.0,
    "temp_acceptable_max": 30.0,
    "rh_acceptable_min": 30.0,
    "rh_acceptable_max": 80.0,
}

# m³ CO₂ / h.person, simplified engineering assumptions.
CO2_GENERATION_RATES: Dict[str, float] = {
    "office": 0.020,
    "meeting": 0.022,
    "classroom": 0.022,
    "light_activity": 0.025,
    "default": 0.020,
}

IAQ_SCORE_WEIGHTS: Dict[str, float] = {
    "co2": 0.45,
    "pm25": 0.35,
    "thermal": 0.20,
}

STATUS_TO_SCORE: Dict[str, float] = {
    "Good": 100.0,
    "Acceptable": 75.0,
    "Poor": 45.0,
    "Critical": 10.0,
}

SCORE_TO_STATUS_THRESHOLDS = [
    (85.0, "Good"),
    (65.0, "Acceptable"),
    (40.0, "Poor"),
    (0.0, "Critical"),
]

OUTDOOR_CO2_DEFAULT_PPM = 420.0

STANDARD_REFERENCES = {
    "required_oa_source": "Lưu lượng gió tươi yêu cầu (Required OA) được tính toán theo ASHRAE 62.1 / QCVN / TCVN.",
    "co2_model": "Mô hình toán mô phỏng biến thiên nồng độ CO₂ theo thời gian (Well-mixed transient mass-balance).",
    "iaq_score": "Chỉ số đánh giá tổng hợp IAQ tham chiếu dựa trên Hướng dẫn kỹ thuật theo TCVN 13521:2022.",
}
