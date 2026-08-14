from typing import Optional, List, Dict, Any
from .iaq_schema import IAQRoomInput, IAQSummaryResult
from .fresh_air_gap import evaluate_fresh_air_gap
from .ach_checker import check_room_ach
from .co2_model import simulate_co2_transient
from .iaq_classifier import evaluate_iaq
from .iaq_recommendation import generate_iaq_recommendations
from .iaq_db import STANDARD_REFERENCES


def _calculate_full(room: IAQRoomInput, occupancy_schedule: Optional[List[int]] = None):
    room.validate()
    gap = evaluate_fresh_air_gap(room.required_oa_m3h, room.actual_oa_m3h)
    ach = check_room_ach(room.volume_m3, room.actual_oa_m3h, room.supply_air_m3h)
    co2 = None
    if occupancy_schedule:
        co2 = simulate_co2_transient(
            room_name=room.room_name,
            area_m2=room.area_m2,
            height_m=room.height_m,
            fresh_air_m3h=room.actual_oa_m3h,
            occupancy_schedule=occupancy_schedule,
            outdoor_co2_ppm=room.outdoor_co2_ppm,
            initial_co2_ppm=room.initial_co2_ppm,
            activity=room.activity,
        )
    iaq = evaluate_iaq(
        co2_ppm=co2.peak_co2_ppm if co2 else None,
        pm25_ugm3=room.pm25_ugm3,
        temperature_c=room.temperature_c,
        rh_percent=room.rh_percent,
    )
    recs = generate_iaq_recommendations(
        co2_status=iaq.co2_status,
        pm25_status=iaq.pm25_status,
        thermal_status=iaq.thermal_status,
        fresh_air_status=gap.status,
        fresh_air_deficit_m3h=gap.deficit_m3h,
    )
    summary = IAQSummaryResult(
        room_name=room.room_name,
        room_type=room.room_type,
        volume_m3=round(room.volume_m3, 2),
        required_oa_m3h=round(room.required_oa_m3h, 1),
        actual_oa_m3h=round(room.actual_oa_m3h, 1),
        oa_ach=ach.oa_ach,
        supply_ach=ach.supply_ach,
        peak_co2_ppm=co2.peak_co2_ppm if co2 else None,
        final_co2_ppm=co2.final_co2_ppm if co2 else None,
        steady_state_co2_ppm=co2.steady_state_co2_ppm if co2 else None,
        minutes_over_800=co2.minutes_over_800 if co2 else None,
        minutes_over_1000=co2.minutes_over_1000 if co2 else None,
        minutes_over_1500=co2.minutes_over_1500 if co2 else None,
        co2_status=iaq.co2_status,
        pm25_status=iaq.pm25_status,
        thermal_status=iaq.thermal_status,
        overall_status=iaq.overall_status,
        score=iaq.score,
        recommendation_priority=recs.priority,
        recommendations=recs.actions,
        pm25_ugm3=room.pm25_ugm3,
        temperature_c=room.temperature_c,
        rh_percent=room.rh_percent,
    )
    return summary, gap, ach, co2, iaq, recs


def evaluate_room_iaq(room: IAQRoomInput, occupancy_schedule: Optional[List[int]] = None) -> IAQSummaryResult:
    summary, *_ = _calculate_full(room, occupancy_schedule)
    return summary


def evaluate_room_iaq_full(room: IAQRoomInput, occupancy_schedule: Optional[List[int]] = None) -> Dict[str, Any]:
    summary, gap, ach, co2, iaq, recs = _calculate_full(room, occupancy_schedule)
    return {
        "summary": summary.to_dict(),
        "fresh_air_gap": gap.to_dict(),
        "ach": ach.to_dict(),
        "co2_simulation": co2.to_dict() if co2 else None,
        "iaq_classification": iaq.to_dict(),
        "recommendation": recs.to_dict(),
        "standard_notes": STANDARD_REFERENCES,
    }
