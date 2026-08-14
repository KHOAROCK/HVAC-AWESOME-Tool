from dataclasses import dataclass, asdict
from typing import Optional, List, Tuple
from .iaq_db import PM25_THRESHOLDS, THERMAL_THRESHOLDS, IAQ_SCORE_WEIGHTS, STATUS_TO_SCORE, SCORE_TO_STATUS_THRESHOLDS
from .co2_model import classify_co2

@dataclass
class IAQClassification:
    co2_status: Optional[str]
    pm25_status: Optional[str]
    thermal_status: Optional[str]
    overall_status: str
    score: float

    def to_dict(self) -> dict:
        return asdict(self)

def classify_pm25(pm25_ugm3: float) -> str:
    if pm25_ugm3 < PM25_THRESHOLDS["good_max"]:
        return "Good"
    if pm25_ugm3 < PM25_THRESHOLDS["acceptable_max"]:
        return "Acceptable"
    if pm25_ugm3 < PM25_THRESHOLDS["poor_max"]:
        return "Poor"
    return "Critical"

def classify_thermal(temperature_c: Optional[float], rh_percent: Optional[float]) -> Optional[str]:
    if temperature_c is None or rh_percent is None:
        return None
    tt = THERMAL_THRESHOLDS
    t = temperature_c
    rh = rh_percent
    if tt["temp_good_min"] <= t <= tt["temp_good_max"] and tt["rh_good_min"] <= rh <= tt["rh_good_max"]:
        return "Good"
    if tt["temp_acceptable_min"] <= t <= tt["temp_acceptable_max"] and tt["rh_acceptable_min"] <= rh <= tt["rh_acceptable_max"]:
        return "Acceptable"
    temp_delta = max(t - tt["temp_acceptable_max"], tt["temp_acceptable_min"] - t, 0)
    rh_delta = max(rh - tt["rh_acceptable_max"], tt["rh_acceptable_min"] - rh, 0)
    if temp_delta > 5 or rh_delta > 20:
        return "Critical"
    return "Poor"

def overall_status_from_score(score: float) -> str:
    for threshold, label in SCORE_TO_STATUS_THRESHOLDS:
        if score >= threshold:
            return label
    return "Critical"

def evaluate_iaq(
    co2_ppm: Optional[float] = None,
    pm25_ugm3: Optional[float] = None,
    temperature_c: Optional[float] = None,
    rh_percent: Optional[float] = None,
) -> IAQClassification:
    co2_status = classify_co2(co2_ppm) if co2_ppm is not None else None
    pm25_status = classify_pm25(pm25_ugm3) if pm25_ugm3 is not None else None
    thermal_status = classify_thermal(temperature_c, rh_percent)

    weighted: List[Tuple[float, float]] = []
    if co2_status is not None:
        weighted.append((STATUS_TO_SCORE[co2_status], IAQ_SCORE_WEIGHTS["co2"]))
    if pm25_status is not None:
        weighted.append((STATUS_TO_SCORE[pm25_status], IAQ_SCORE_WEIGHTS["pm25"]))
    if thermal_status is not None:
        weighted.append((STATUS_TO_SCORE[thermal_status], IAQ_SCORE_WEIGHTS["thermal"]))

    if not weighted:
        return IAQClassification(None, None, None, "No Data", 0.0)

    total_weight = sum(w for _, w in weighted)
    score = sum(s * w for s, w in weighted) / total_weight
    return IAQClassification(
        co2_status=co2_status,
        pm25_status=pm25_status,
        thermal_status=thermal_status,
        overall_status=overall_status_from_score(score),
        score=round(score, 1),
    )
