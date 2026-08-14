from dataclasses import dataclass, asdict
from typing import Optional, List

@dataclass
class IAQRecommendationResult:
    priority: str
    actions: List[str]

    def to_dict(self) -> dict:
        return asdict(self)

def generate_iaq_recommendations(
    co2_status: Optional[str],
    pm25_status: Optional[str],
    thermal_status: Optional[str],
    fresh_air_status: str,
    fresh_air_deficit_m3h: float = 0.0,
) -> IAQRecommendationResult:
    actions: List[str] = []
    priority_score = 0

    if fresh_air_status == "Insufficient":
        priority_score += 3
        actions.append(f"Tăng lưu lượng gió tươi thêm khoảng {fresh_air_deficit_m3h:.1f} m³/h hoặc giảm số lượng người để đạt mục tiêu thông gió tối thiểu.")

    if co2_status == "Critical":
        priority_score += 3
        actions.append("Nồng độ CO₂ cho thấy thông gió rất kém. Hãy tối đa hóa lượng gió tươi và giảm số lượng người cho đến khi nồng độ giảm xuống.")
    elif co2_status == "Poor":
        priority_score += 3
        actions.append("Nồng độ CO₂ tăng cao. Hãy tăng thông gió tươi, áp dụng thông gió kiểm soát theo nhu cầu (DCV), hoặc giảm mật độ người.")
    elif co2_status == "Acceptable":
        priority_score += 1
        actions.append("Nồng độ CO₂ ở mức chấp nhận được nhưng nên theo dõi trong các khung giờ cao điểm.")

    if pm25_status == "Critical":
        priority_score += 3
        actions.append("Chỉ số PM2.5 ở mức nguy kịch. Cần kiểm tra hệ thống lọc, kiểm tra nguồn ô nhiễm ngoài trời và cân nhắc sử dụng màng lọc hiệu suất cao hơn.")
    elif pm25_status == "Poor":
        priority_score += 2
        actions.append("Chỉ số PM2.5 tăng cao. Cần cải thiện hệ thống lọc và kiểm tra tình trạng AHU/màng lọc.")
    elif pm25_status == "Acceptable":
        priority_score += 1
        actions.append("Chỉ số PM2.5 ở mức chấp nhận được nhưng nên theo dõi hiệu suất của bộ lọc.")

    if thermal_status == "Critical":
        priority_score += 2
        actions.append("Điều kiện nhiệt ẩm ở mức nguy kịch. Cần xem xét lại nhiệt độ cài đặt HVAC, kiểm soát độ ẩm và trạng thái gió cấp.")
    elif thermal_status == "Poor":
        priority_score += 1
        actions.append("Điều kiện nhiệt ẩm nằm ngoài vùng dễ chịu. Cần kiểm tra nhiệt độ cài đặt làm lạnh/sưởi ấm và kiểm soát độ ẩm.")

    if not actions:
        actions.append("Chất lượng không khí (IAQ) đạt yêu cầu. Duy trì chiến lược thông gió và lọc hiện tại.")

    if priority_score >= 6:
        priority = "High"
    elif priority_score >= 3:
        priority = "Medium"
    else:
        priority = "Low"

    return IAQRecommendationResult(priority=priority, actions=actions)
