from dataclasses import dataclass, asdict

@dataclass
class FreshAirGapResult:
    required_oa_m3h: float
    actual_oa_m3h: float
    deficit_m3h: float
    surplus_m3h: float
    percent_of_required: float
    status: str
    recommendation: str

    def to_dict(self) -> dict:
        return asdict(self)

def evaluate_fresh_air_gap(required_oa_m3h: float, actual_oa_m3h: float) -> FreshAirGapResult:
    if required_oa_m3h < 0 or actual_oa_m3h < 0:
        raise ValueError("Outdoor airflow values must be non-negative.")
    deficit = max(required_oa_m3h - actual_oa_m3h, 0.0)
    surplus = max(actual_oa_m3h - required_oa_m3h, 0.0)
    percent = actual_oa_m3h / required_oa_m3h * 100.0 if required_oa_m3h > 0 else 100.0
    status = "Insufficient" if deficit > 0 else "OK"
    if deficit > 0:
        recommendation = f"Trạng thái gió tươi: Thiếu. Hao hụt: {deficit:.1f} m³/h ({100.0 - percent:.1f}% dưới mức yêu cầu)."
    else:
        recommendation = f"Trạng thái gió tươi: Đạt. Dư thừa: {surplus:.1f} m³/h ({percent - 100.0:.1f}% trên mức yêu cầu)."
    return FreshAirGapResult(
        required_oa_m3h=round(required_oa_m3h, 1),
        actual_oa_m3h=round(actual_oa_m3h, 1),
        deficit_m3h=round(deficit, 1),
        surplus_m3h=round(surplus, 1),
        percent_of_required=round(percent, 1),
        status=status,
        recommendation=recommendation,
    )
