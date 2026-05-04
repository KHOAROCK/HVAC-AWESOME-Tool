"""
Core calculation engine for Ventilation Calculator.
All airflow outputs are in L/s unless function name/field states m3h.
"""
from __future__ import annotations

from dataclasses import dataclass, asdict
from typing import Iterable, Optional

from .ventilation_db import FRESH_AIR_DB, EXHAUST_DB

LS_TO_M3H = 3.6


def ls_to_m3h(value_ls: float) -> float:
    return float(value_ls) * LS_TO_M3H


def m3h_to_ls(value_m3h: float) -> float:
    return float(value_m3h) / LS_TO_M3H


def _non_negative(name: str, value: float) -> float:
    value = float(value)
    if value < 0:
        raise ValueError(f"{name} must be non-negative")
    return value


def calc_people_from_density(area_m2: float, density_person_per_100m2: float) -> float:
    """Estimate occupants from area and density (persons/100 m²)."""
    area_m2 = _non_negative("area_m2", area_m2)
    density_person_per_100m2 = _non_negative("density_person_per_100m2", density_person_per_100m2)
    return area_m2 * density_person_per_100m2 / 100.0


def calc_vbz(room_type: str, area_m2: float, people: Optional[float] = None) -> float:
    """Breathing-zone outdoor airflow: Vbz = Rp*Pz + Ra*Az."""
    if room_type not in FRESH_AIR_DB:
        raise KeyError(f"Unknown room_type: {room_type}")
    data = FRESH_AIR_DB[room_type]
    area_m2 = _non_negative("area_m2", area_m2)
    if people is None:
        people = calc_people_from_density(area_m2, data["density"])
    people = _non_negative("people", people)
    return data["rp"] * people + data["ra"] * area_m2


def calc_voz(vbz_ls: float, ez: float = 1.0) -> float:
    """Zone outdoor airflow: Voz = Vbz / Ez."""
    vbz_ls = _non_negative("vbz_ls", vbz_ls)
    ez = float(ez)
    if ez <= 0:
        raise ValueError("ez must be > 0")
    return vbz_ls / ez


def calc_vot_single(voz_ls: float) -> float:
    """Outdoor air intake for single-zone system."""
    return _non_negative("voz_ls", voz_ls)


def calc_vot_100pct_oa(zones: Iterable[dict]) -> float:
    """Outdoor air intake for 100% OA system: sum of zone Voz values."""
    return sum(_non_negative("zone voz", z.get("voz_ls", z.get("voz", 0))) for z in zones)


def calc_vot_multizone_recirculating(
    zones: Iterable[dict],
    system_population_ps: Optional[float] = None,
    ev: float = 1.0,
) -> dict:
    """
    Multi-zone recirculating outdoor intake.
    Vou = D * sum(Rp*Pz) + sum(Ra*Az), D = Ps/sum(Pz), Vot = Vou/Ev.
    Zones may contain room_type, area_m2, people.
    """
    ev = float(ev)
    if ev <= 0:
        raise ValueError("ev must be > 0")

    sum_pz = 0.0
    sum_rp_pz = 0.0
    sum_ra_az = 0.0
    normalized = []

    for z in zones:
        room_type = z["room_type"]
        data = FRESH_AIR_DB[room_type]
        area = _non_negative("area_m2", z["area_m2"])
        people = z.get("people")
        if people is None:
            people = calc_people_from_density(area, data["density"])
        people = _non_negative("people", people)
        sum_pz += people
        sum_rp_pz += data["rp"] * people
        sum_ra_az += data["ra"] * area
        normalized.append({**z, "people": people})

    if system_population_ps is None:
        system_population_ps = sum_pz
    system_population_ps = _non_negative("system_population_ps", system_population_ps)
    diversity = 1.0 if sum_pz == 0 else min(system_population_ps / sum_pz, 1.0)
    vou = diversity * sum_rp_pz + sum_ra_az
    vot = vou / ev
    return {
        "zones": normalized,
        "sum_pz": sum_pz,
        "system_population_ps": system_population_ps,
        "diversity": diversity,
        "vou_ls": vou,
        "vot_ls": vot,
        "vot_m3h": ls_to_m3h(vot),
        "ev": ev,
    }


def calc_exhaust_ach(area_m2: float, height_m: float, ach: float) -> float:
    """ACH-based exhaust: Q = S*H*ACH [m³/h], converted to L/s."""
    area_m2 = _non_negative("area_m2", area_m2)
    height_m = _non_negative("height_m", height_m)
    ach = _non_negative("ach", ach)
    q_m3h = area_m2 * height_m * ach
    return m3h_to_ls(q_m3h)


def calc_exhaust_area(area_m2: float, ra_exhaust_ls_m2: float) -> float:
    """Area-based exhaust: Q = Ra_exhaust*Az [L/s]."""
    area_m2 = _non_negative("area_m2", area_m2)
    ra_exhaust_ls_m2 = _non_negative("ra_exhaust_ls_m2", ra_exhaust_ls_m2)
    return area_m2 * ra_exhaust_ls_m2


def calc_fan_with_safety(q_ls: float, safety_factor: float = 1.10) -> dict:
    q_ls = _non_negative("q_ls", q_ls)
    safety_factor = float(safety_factor)
    if safety_factor < 1:
        raise ValueError("safety_factor should be >= 1")
    qfan_ls = q_ls * safety_factor
    return {"qfan_ls": qfan_ls, "qfan_m3h": ls_to_m3h(qfan_ls), "safety_factor": safety_factor}


def calc_recommended_exhaust(fa_ls: float, air_class: int) -> dict:
    """Calculate recommended exhaust flow based on Air Class rules."""
    fa_ls = _non_negative("fa_ls", fa_ls)
    from .ventilation_db import AIR_CLASS_RULES
    rules = AIR_CLASS_RULES.get(air_class, AIR_CLASS_RULES[1])
    
    if air_class == 1:
        # EA < 90% FA
        ea_min = 0.0
        ea_max = fa_ls * 0.9
    elif air_class == 2:
        # EA approx FA (0.9 to 1.1)
        ea_min = fa_ls * 0.9
        ea_max = fa_ls * 1.1
    elif air_class == 3:
        # EA > FA (1.1 to 1.3)
        ea_min = fa_ls * 1.1
        ea_max = fa_ls * 1.3
    else: # Class 4
        # EA >> FA (1.5+)
        ea_min = fa_ls * 1.5
        ea_max = fa_ls * 2.0
        
    return {
        "ea_min_ls": ea_min,
        "ea_max_ls": ea_max,
        "ea_min_m3h": ls_to_m3h(ea_min),
        "ea_max_m3h": ls_to_m3h(ea_max),
        "design_note": rules["design"],
        "pressure": rules["pressure"]
    }


def calc_fresh_air_room(room_type: str, area_m2: float, people: Optional[float] = None, ez: Optional[float] = None) -> dict:
    """Convenience wrapper returning Vbz, Voz, Vot and metadata."""
    data = FRESH_AIR_DB[room_type]
    if people is None:
        people = calc_people_from_density(area_m2, data["density"])
    if ez is None:
        ez = data["ez"]
    vbz = calc_vbz(room_type, area_m2, people)
    voz = calc_voz(vbz, ez)
    vot = calc_vot_single(voz)
    return {
        "room_type": room_type,
        "standard": data["std"],
        "area_m2": float(area_m2),
        "people": float(people),
        "rp": data["rp"],
        "ra": data["ra"],
        "ez": float(ez),
        "air_class": data.get("air_class", 1),
        "vbz_ls": vbz,
        "vbz_m3h": ls_to_m3h(vbz),
        "voz_ls": voz,
        "voz_m3h": ls_to_m3h(voz),
        "vot_ls": vot,
        "vot_m3h": ls_to_m3h(vot),
        "rec_exhaust": calc_recommended_exhaust(vot, data.get("air_class", 1))
    }


def calc_exhaust_space(
    space_type: str, 
    area_m2: float, 
    height_m: float = 3.0, 
    is_basement: bool = False,
    standard: str = "ASHRAE",
    units_count: float = 1.0
) -> dict:
    """Calculate exhaust airflow based on standard (TCVN or ASHRAE)."""
    from .ventilation_db import EXHAUST_DB, EXHAUST_DB_TCVN
    
    area_m2 = _non_negative("area_m2", area_m2)
    height_m = _non_negative("height_m", height_m)
    
    if standard == "TCVN":
        data = EXHAUST_DB_TCVN[space_type]
        ach = data["ach"]
        # L = ACH * S * H
        q_m3h = ach * area_m2 * height_m
        if is_basement:
            q_m3h *= 1.5  # Max increase of 50% for safety
        q_ls = q_m3h / 3.6
        method = "ACH"
        note = data.get("note")
    else:
        data = EXHAUST_DB[space_type]
        if data["method"] == "AREA":
            q_ls = data["rate"] * area_m2
            method = "Area-based"
        else: # UNIT based (e.g. per fixture)
            q_ls = data["rate"] * units_count
            method = f"Unit-based ({data['unit']})"
        q_m3h = q_ls * 3.6
        note = None

    qfan_ls = q_ls * 1.1  # 10% safety factor
    qfan_m3h = q_m3h * 1.1
    
    return {
        "space_type": space_type,
        "standard": standard,
        "method": method,
        "area_m2": area_m2,
        "height_m": height_m,
        "is_basement": is_basement,
        "air_class": data["air_class"],
        "q_ls": q_ls,
        "q_m3h": q_m3h,
        "qfan_ls": qfan_ls,
        "qfan_m3h": qfan_m3h,
        "note": note
    }
