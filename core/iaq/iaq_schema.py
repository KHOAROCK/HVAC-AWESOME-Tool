from dataclasses import dataclass, asdict
from typing import Optional, List

@dataclass
class IAQRoomInput:
    room_name: str
    room_type: str
    area_m2: float
    height_m: float
    required_oa_m3h: float
    actual_oa_m3h: float
    supply_air_m3h: Optional[float] = None
    outdoor_co2_ppm: float = 420.0
    initial_co2_ppm: float = 420.0
    pm25_ugm3: Optional[float] = None
    temperature_c: Optional[float] = None
    rh_percent: Optional[float] = None
    activity: str = "office"

    @property
    def volume_m3(self) -> float:
        return self.area_m2 * self.height_m

    def validate(self) -> None:
        if self.area_m2 <= 0 or self.height_m <= 0:
            raise ValueError("Geometry values area_m2 and height_m must be > 0.")
        if self.required_oa_m3h < 0 or self.actual_oa_m3h < 0:
            raise ValueError("Outdoor airflow values must be >= 0.")
        if self.supply_air_m3h is not None and self.supply_air_m3h < 0:
            raise ValueError("supply_air_m3h must be >= 0.")
        if self.outdoor_co2_ppm < 0 or self.initial_co2_ppm < 0:
            raise ValueError("CO2 concentration values must be >= 0.")
        if self.pm25_ugm3 is not None and self.pm25_ugm3 < 0:
            raise ValueError("pm25_ugm3 must be >= 0.")
        if self.rh_percent is not None and not (0 <= self.rh_percent <= 100):
            raise ValueError("rh_percent must be between 0 and 100.")

@dataclass
class IAQSummaryResult:
    room_name: str
    room_type: str
    volume_m3: float
    required_oa_m3h: float
    actual_oa_m3h: float
    oa_ach: float
    supply_ach: Optional[float]
    peak_co2_ppm: Optional[float]
    final_co2_ppm: Optional[float]
    steady_state_co2_ppm: Optional[float]
    minutes_over_800: Optional[int]
    minutes_over_1000: Optional[int]
    minutes_over_1500: Optional[int]
    co2_status: Optional[str]
    pm25_status: Optional[str]
    thermal_status: Optional[str]
    overall_status: str
    score: float
    recommendation_priority: str
    recommendations: List[str]
    pm25_ugm3: Optional[float] = None
    temperature_c: Optional[float] = None
    rh_percent: Optional[float] = None

    def to_dict(self) -> dict:
        return asdict(self)

