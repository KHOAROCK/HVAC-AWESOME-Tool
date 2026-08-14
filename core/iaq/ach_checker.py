from dataclasses import dataclass, asdict
from typing import Optional

@dataclass
class ACHResult:
    volume_m3: float
    outdoor_air_m3h: float
    total_supply_air_m3h: Optional[float]
    oa_ach: float
    supply_ach: Optional[float]
    status: str
    note: str

    def to_dict(self) -> dict:
        return asdict(self)

def calculate_ach(airflow_m3h: float, volume_m3: float) -> float:
    if volume_m3 <= 0:
        raise ValueError("volume_m3 must be > 0.")
    if airflow_m3h < 0:
        raise ValueError("airflow_m3h must be >= 0.")
    return airflow_m3h / volume_m3

def check_room_ach(volume_m3: float, outdoor_air_m3h: float, total_supply_air_m3h: Optional[float] = None) -> ACHResult:
    oa_ach = calculate_ach(outdoor_air_m3h, volume_m3)
    supply_ach = calculate_ach(total_supply_air_m3h, volume_m3) if total_supply_air_m3h is not None else None
    note = f"OA ACH: {oa_ach:.3f} h⁻¹"
    if supply_ach is not None:
        note += f" | Supply ACH: {supply_ach:.3f} h⁻¹"
    return ACHResult(
        volume_m3=round(volume_m3, 2),
        outdoor_air_m3h=round(outdoor_air_m3h, 1),
        total_supply_air_m3h=round(total_supply_air_m3h, 1) if total_supply_air_m3h is not None else None,
        oa_ach=round(oa_ach, 3),
        supply_ach=round(supply_ach, 3) if supply_ach is not None else None,
        status="Informational",
        note=note,
    )
