from dataclasses import dataclass, asdict
from typing import List
from .iaq_db import CO2_GENERATION_RATES, CO2_THRESHOLDS

@dataclass
class CO2Point:
    minute: int
    occupancy: int
    co2_ppm: float

@dataclass
class CO2SimulationResult:
    room_name: str
    volume_m3: float
    fresh_air_m3h: float
    outdoor_ach: float
    peak_co2_ppm: float
    final_co2_ppm: float
    steady_state_co2_ppm: float
    minutes_over_800: int
    minutes_over_1000: int
    minutes_over_1500: int
    status: str
    points: List[CO2Point]

    def to_dict(self) -> dict:
        return asdict(self)

def classify_co2(co2_ppm: float) -> str:
    if co2_ppm < CO2_THRESHOLDS["good_max"]:
        return "Good"
    if co2_ppm < CO2_THRESHOLDS["acceptable_max"]:
        return "Acceptable"
    if co2_ppm < CO2_THRESHOLDS["poor_max"]:
        return "Poor"
    return "Critical"

def simulate_co2_transient(
    room_name: str,
    area_m2: float,
    height_m: float,
    fresh_air_m3h: float,
    occupancy_schedule: List[int],
    outdoor_co2_ppm: float = 420.0,
    initial_co2_ppm: float = 420.0,
    activity: str = "office",
    timestep_min: float = 1.0,
) -> CO2SimulationResult:
    if area_m2 <= 0 or height_m <= 0:
        raise ValueError("area_m2 and height_m must be > 0.")
    if fresh_air_m3h < 0:
        raise ValueError("fresh_air_m3h must be >= 0.")
    if timestep_min <= 0:
        raise ValueError("timestep_min must be > 0.")
    if not occupancy_schedule:
        raise ValueError("occupancy_schedule must not be empty.")
    if any(occ < 0 for occ in occupancy_schedule):
        raise ValueError("occupancy_schedule cannot contain negative occupancy.")

    volume_m3 = area_m2 * height_m
    outdoor_ach = fresh_air_m3h / volume_m3
    dt_h = timestep_min / 60.0
    g_person = CO2_GENERATION_RATES.get(activity, CO2_GENERATION_RATES["default"])

    max_occ = max(occupancy_schedule)
    if outdoor_ach > 0:
        gen_ppm_h_peak = (max_occ * g_person / volume_m3) * 1_000_000.0
        steady_state = outdoor_co2_ppm + gen_ppm_h_peak / outdoor_ach
    else:
        steady_state = float("inf")

    c = float(initial_co2_ppm)
    points: List[CO2Point] = []
    over_800 = over_1000 = over_1500 = 0.0

    for i, occ in enumerate(occupancy_schedule):
        generation_ppm_per_h = (occ * g_person / volume_m3) * 1_000_000.0
        ventilation_ppm_per_h = outdoor_ach * (outdoor_co2_ppm - c)
        c = max(c + (generation_ppm_per_h + ventilation_ppm_per_h) * dt_h, outdoor_co2_ppm)

        if c > 800:
            over_800 += timestep_min
        if c > 1000:
            over_1000 += timestep_min
        if c > 1500:
            over_1500 += timestep_min

        points.append(CO2Point(minute=int(i * timestep_min), occupancy=int(occ), co2_ppm=round(c, 1)))

    peak = max(p.co2_ppm for p in points)

    return CO2SimulationResult(
        room_name=room_name,
        volume_m3=round(volume_m3, 2),
        fresh_air_m3h=round(fresh_air_m3h, 1),
        outdoor_ach=round(outdoor_ach, 3),
        peak_co2_ppm=round(peak, 1),
        final_co2_ppm=round(c, 1),
        steady_state_co2_ppm=round(steady_state, 1) if steady_state != float("inf") else steady_state,
        minutes_over_800=int(round(over_800)),
        minutes_over_1000=int(round(over_1000)),
        minutes_over_1500=int(round(over_1500)),
        status=classify_co2(peak),
        points=points,
    )
