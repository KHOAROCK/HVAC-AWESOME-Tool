import sys
import os

# Add python-hvac to path
REPO_PATH = r"d:\01.ANTIGRAVITY_SKILLS\04.ANTIGRAVITY_OBSIDIAN\50_MEP\Repositories\python-hvac"
if REPO_PATH not in sys.path:
    sys.path.append(REPO_PATH)

from hvac import Quantity as Q_
from hvac.fluid_flow import Duct, Rectangular, Circular
from hvac.fluids import Fluid
from .fitting_db import get_material_roughness, round_to_even

Air = Fluid('Air')

class DuctSolver:
    def __init__(self, temp_c=20, pressure_pa=101325):
        self.fluid = Air(T=Q_(temp_c, 'degC'), P=Q_(pressure_pa, 'Pa'))

    def size_rectangular(self, flow_l_s, target_friction_pa_m, width_mm=None, height_mm=None, material="galvanized_steel"):
        """
        Sizes a rectangular duct. 
        If width is fixed, finds height. 
        If height is fixed, finds width.
        """
        roughness = Q_(get_material_roughness(material), 'mm')
        flow = Q_(flow_l_s, 'L/s')
        
        # Initial guess or fixed dimension
        w = Q_(width_mm or 300, 'mm')
        h = Q_(height_mm or 300, 'mm')
        
        # Create a dummy duct to iterate
        if width_mm and not height_mm:
            # Iteratively find height to match target friction
            # Simple linear search/bisection for now as a wrapper
            best_h = 100
            min_diff = float('inf')
            for test_h in range(100, 2000, 50):
                duct = Duct.create(
                    length=Q_(1, 'm'),
                    fluid=self.fluid,
                    cross_section=Rectangular.create(width=w, height=Q_(test_h, 'mm')),
                    volume_flow_rate=flow,
                    wall_roughness=roughness
                )
                fric = duct.specific_pressure_drop.to('Pa/m').magnitude
                diff = abs(fric - target_friction_pa_m)
                if diff < min_diff:
                    min_diff = diff
                    best_h = test_h
                elif diff > min_diff: # Friction decreases as size increases
                    break
            h = Q_(best_h, 'mm')

        # Final duct object
        final_duct = Duct.create(
            length=Q_(1, 'm'),
            fluid=self.fluid,
            cross_section=Rectangular.create(width=w, height=h),
            volume_flow_rate=flow,
            wall_roughness=roughness
        )
        
        return {
            'width_mm': w.to('mm').magnitude,
            'height_mm': h.to('mm').magnitude,
            'velocity_m_s': final_duct.velocity.to('m/s').magnitude,
            'friction_pa_m': final_duct.specific_pressure_drop.to('Pa/m').magnitude,
            'equiv_diameter_mm': final_duct.cross_section.equivalent_diameter.to('mm').magnitude
        }

    def size_circular(self, flow_l_s, target_friction_pa_m, material="galvanized_steel"):
        roughness = Q_(get_material_roughness(material), 'mm')
        flow = Q_(flow_l_s, 'L/s')
        
        # Iteratively find diameter
        best_d = 100
        min_diff = float('inf')
        for test_d in range(50, 2000, 50):
            duct = Duct.create(
                length=Q_(1, 'm'),
                fluid=self.fluid,
                cross_section=Circular.create(internal_diameter=Q_(test_d, 'mm')),
                volume_flow_rate=flow,
                wall_roughness=roughness
            )
            fric = duct.specific_pressure_drop.to('Pa/m').magnitude
            diff = abs(fric - target_friction_pa_m)
            if diff < min_diff:
                min_diff = diff
                best_d = test_d
            elif diff > min_diff:
                break
                
        final_duct = Duct.create(
            length=Q_(1, 'm'),
            fluid=self.fluid,
            cross_section=Circular.create(internal_diameter=Q_(best_d, 'mm')),
            volume_flow_rate=flow,
            wall_roughness=roughness
        )
        
        return {
            'diameter_mm': best_d,
            'velocity_m_s': final_duct.velocity.to('m/s').magnitude,
            'friction_pa_m': final_duct.specific_pressure_drop.to('Pa/m').magnitude
        }
