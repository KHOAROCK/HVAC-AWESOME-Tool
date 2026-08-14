# core/size_suggester.py
from __future__ import annotations
"""
Pure-logic duct size suggestion engine.
No Streamlit imports — fully unit-testable.
"""
import sys
import os
from dataclasses import dataclass
from typing import List

# Add python-hvac to path
REPO_PATH = r"d:\01.ANTIGRAVITY_SKILLS\05_MEP\Repositories\python-hvac"
if REPO_PATH not in sys.path:
    sys.path.append(REPO_PATH)

from hvac import Quantity as Q_
from hvac.fluid_flow import Duct, Rectangular, Circular
from .fitting_db import get_material_roughness
from .solver import DuctSolver

# ── Standard sizes (mm) ──────────────────────────────────────────────────────
ROUND_SIZES_MM = [
    100, 125, 150, 160, 175, 200, 225, 250, 275,
    300, 315, 350, 400, 450, 500, 560, 630, 710, 800, 900, 1000,
]

RECT_DIMS_MM = [100, 150, 200, 250, 300, 350, 400, 450, 500,
                600, 700, 800, 900, 1000, 1100, 1200]

MAX_ASPECT_RATIO = 4.0
MAX_CANDIDATES   = 15


@dataclass
class SizeCandidate:
    shape: str                   # "round" | "rect"
    diameter_mm: int | None      # round only
    width_mm: int | None         # rect only
    height_mm: int | None        # rect only
    velocity_m_s: float
    friction_pa_m: float
    equiv_diameter_mm: float
    aspect_ratio: float | None   # rect only
    delta_pa_m: float            # abs(friction - target)

    @property
    def label(self) -> str:
        if self.shape == "round":
            return f"Ø{self.diameter_mm} mm"
        return f"{self.width_mm}×{self.height_mm} mm"


def suggest_round(
    flow_ls: float,
    target_pa_m: float,
    material: str = "galvanized_steel",
    solver_kwargs: dict | None = None,
    max_results: int = MAX_CANDIDATES,
) -> List[SizeCandidate]:
    """
    Scan ROUND_SIZES_MM and return candidates sorted by |ΔPa/m - target|.
    """
    kwargs = solver_kwargs or {}
    solver = DuctSolver(**kwargs)
    roughness = Q_(get_material_roughness(material), "mm")
    flow = Q_(flow_ls, "L/s")

    candidates: List[SizeCandidate] = []
    for d in ROUND_SIZES_MM:
        duct = Duct.create(
            length=Q_(1, "m"),
            fluid=solver.fluid,
            cross_section=Circular.create(internal_diameter=Q_(d, "mm")),
            volume_flow_rate=flow,
            wall_roughness=roughness,
        )
        fric = duct.specific_pressure_drop.to("Pa/m").magnitude
        vel  = duct.velocity.to("m/s").magnitude
        de   = duct.cross_section.equivalent_diameter.to("mm").magnitude

        candidates.append(SizeCandidate(
            shape="round",
            diameter_mm=d,
            width_mm=None,
            height_mm=None,
            velocity_m_s=round(vel, 2),
            friction_pa_m=round(fric, 3),
            equiv_diameter_mm=round(de, 1),
            aspect_ratio=None,
            delta_pa_m=round(abs(fric - target_pa_m), 4),
        ))

    candidates.sort(key=lambda c: c.delta_pa_m)
    return candidates[:max_results]


def suggest_rectangular(
    flow_ls: float,
    target_pa_m: float,
    material: str = "galvanized_steel",
    solver_kwargs: dict | None = None,
    max_results: int = MAX_CANDIDATES,
) -> List[SizeCandidate]:
    """
    Scan RECT_DIMS_MM × RECT_DIMS_MM pairs (W >= H, AR <= 4) and return
    candidates sorted by |ΔPa/m - target|.
    """
    kwargs = solver_kwargs or {}
    solver = DuctSolver(**kwargs)
    roughness = Q_(get_material_roughness(material), "mm")
    flow = Q_(flow_ls, "L/s")

    candidates: List[SizeCandidate] = []
    for w in RECT_DIMS_MM:
        for h in RECT_DIMS_MM:
            if h > w:
                continue          # canonical: W >= H
            ar = w / h
            if ar > MAX_ASPECT_RATIO:
                continue          # SMACNA AR limit

            duct = Duct.create(
                length=Q_(1, "m"),
                fluid=solver.fluid,
                cross_section=Rectangular.create(
                    width=Q_(w, "mm"), height=Q_(h, "mm")
                ),
                volume_flow_rate=flow,
                wall_roughness=roughness,
            )
            fric = duct.specific_pressure_drop.to("Pa/m").magnitude
            vel  = duct.velocity.to("m/s").magnitude
            de   = duct.cross_section.equivalent_diameter.to("mm").magnitude

            candidates.append(SizeCandidate(
                shape="rect",
                diameter_mm=None,
                width_mm=w,
                height_mm=h,
                velocity_m_s=round(vel, 2),
                friction_pa_m=round(fric, 3),
                equiv_diameter_mm=round(de, 1),
                aspect_ratio=round(ar, 2),
                delta_pa_m=round(abs(fric - target_pa_m), 4),
            ))

    candidates.sort(key=lambda c: c.delta_pa_m)
    return candidates[:max_results]

class TerminalSizeSuggester:
    @staticmethod
    def suggest_terminal_size(g_type, flow_ls, v_max, offset_mm, g_info=None):
        """
        Suggests neck size and face size based on terminal type and airflow.
        """
        import math
        # g_info may contain 'free_area_percent' or 'free_area'
        fa_pct = 70
        if g_info:
            fa_pct = g_info.get('free_area_percent', g_info.get('free_area', 70))
        
        free_area_ratio = fa_pct / 100.0
        
        # 1. Diffuser 4 hướng: Ưu tiên Cổ 450x450 (Mặt 600x600)
        if g_type == 'diffuser_4_huong':
            if flow_ls <= 150:
                w, h = 450, 450
            else:
                # Calculate required area: Q = A * V * free_area
                area_req = (flow_ls / 1000.0) / (v_max * free_area_ratio)
                side = math.sqrt(area_req) * 1000
                w = h = math.ceil(side / 50) * 50
            return {"neck_w": w, "neck_h": h, "face_w": w + offset_mm, "face_h": h + offset_mm}

        # 2. Miệng 1 lớp/2 lớp: Ưu tiên Cổ 550x550 (Mặt 600x600)
        if g_type in ['mieng_1_lop', 'mieng_2_lop']:
            if flow_ls <= 250:
                w, h = 550, 550
            else:
                area_req = (flow_ls / 1000.0) / (v_max * free_area_ratio)
                side = math.sqrt(area_req) * 1000
                w = h = math.ceil(side / 50) * 50
            return {"neck_w": w, "neck_h": h, "face_w": w + offset_mm, "face_h": h + offset_mm}

        # 3. Slot: Fix H, suggest L
        if g_type in ['slot_2', 'slot_3', 'linear_grille_bar']:
            h = g_info.get('slot_neck_h_mm', 150) if g_info else 150
            if g_type == 'linear_grille_bar':
                # For linear grille bar, H is selectable, but we'll default to 150 if not specified
                heights = g_info.get('linear_heights_mm', [150])
                h = heights[0]

            l_min, l_max = 800, 2000
            if g_info and g_info.get('slot_length_range_mm'):
                l_min, l_max = g_info['slot_length_range_mm']
            
            # Try to find a length in steps of 100mm
            for l_candidate in range(int(l_min), int(l_max) + 100, 100):
                if l_candidate > l_max: break
                area = (l_candidate * h) / 1e6
                v = (flow_ls / 1000.0) / (area * free_area_ratio)
                if v <= v_max:
                    return {"neck_w": l_candidate, "neck_h": h, "face_w": l_candidate + offset_mm, "face_h": h + offset_mm}
            
            return {"neck_w": int(l_max), "neck_h": h, "face_w": int(l_max + offset_mm), "face_h": int(h + offset_mm)}

        # 4. Louver/Others: W > H, H <= 600, V in [2.0, 2.5]
        v_target = 2.25 
        area_req = (flow_ls / 1000.0) / (v_target * free_area_ratio)
        
        # Chiến thuật cho Louver: Ưu tiên thấp và dài
        # Thử H từ 200mm, 300mm, 400mm...
        best_w, best_h = 400, 400
        for h_candidate in [200, 300, 400, 500, 600]:
            w_calc = (area_req * 1e6) / h_candidate
            w_candidate = math.ceil(w_calc / 100) * 100
            if w_candidate >= h_candidate: # Ưu tiên W >= H
                best_w, best_h = w_candidate, h_candidate
                if best_w <= 1500: # Nếu rộng vừa phải thì chốt luôn
                    break
        
        return {"neck_w": int(best_w), "neck_h": int(best_h), "face_w": int(best_w + offset_mm), "face_h": int(best_h + offset_mm)}
