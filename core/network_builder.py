import pandas as pd
import sys
import os

# Add repo and core to path
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO_PATH = r"d:\01.ANTIGRAVITY_SKILLS\04.ANTIGRAVITY_OBSIDIAN\50_MEP\Repositories\python-hvac"
if REPO_PATH not in sys.path:
    sys.path.append(REPO_PATH)
if PROJECT_ROOT not in sys.path:
    sys.path.append(PROJECT_ROOT)

from hvac import Quantity as Q_
from hvac.fluid_flow import Duct, DuctNetwork, Rectangular, Circular
from hvac.fluid_flow.conduit.conduit import Fitting
from core.fitting_db import get_material_roughness, get_fitting_zeta

class NetworkBuilder:
    def __init__(self, temp_c=20):
        self.temp_c = temp_c
        self.network = DuctNetwork.create(ID="DuctSystem")

    def from_excel(self, file_path, target_friction=0.8):
        """
        Builds network from Excel file.
        """
        df_segments = pd.read_excel(file_path, sheet_name='Segments')
        df_fittings = pd.read_excel(file_path, sheet_name='Fittings')
        return self.from_data(df_segments.to_dict(orient='records'), df_fittings.to_dict(orient='records'), target_friction)

    def from_data(self, segments_data, fittings_data=None, target_friction=0.8):
        """
        Builds network from lists of dictionaries.
        """
        if fittings_data is None or len(fittings_data) == 0:
            df_fittings = pd.DataFrame(columns=['segment_id', 'fitting_type', 'quantity', 'zeta_override'])
        else:
            df_fittings = pd.DataFrame(fittings_data)
        
        df_segments = pd.DataFrame(segments_data)

        results = []

        for _, row in df_segments.iterrows():
            # Get roughness
            roughness = Q_(get_material_roughness(row['material']), 'mm')
            flow = Q_(row['flow_l_s'], 'L/s')
            
            # 1. Sizing logic (Equal Friction)
            if row['shape'] == 'rectangular':
                # Use specified width if available, otherwise default to 400
                width_val = row.get('width_mm', 400)
                if pd.isna(width_val): width_val = 400
                w = Q_(width_val, 'mm')
                
                best_h = 200
                min_diff = 999
                for test_h in range(100, 2000, 50):
                    duct_test = Duct.create(
                        length=Q_(row['length_m'], 'm'),
                        fluid=self.network.fluid,
                        cross_section=Rectangular.create(width=w, height=Q_(test_h, 'mm')),
                        volume_flow_rate=flow,
                        wall_roughness=roughness
                    )
                    f = duct_test.specific_pressure_drop.to('Pa/m').magnitude
                    if abs(f - target_friction) < min_diff:
                        min_diff = abs(f - target_friction)
                        best_h = test_h
                
                cs = Rectangular.create(width=w, height=Q_(best_h, 'mm'))
            else:
                # Circular sizing
                best_d = 200
                min_diff = 999
                for test_d in range(100, 1000, 50):
                    duct_test = Duct.create(
                        length=Q_(row['length_m'], 'm'),
                        fluid=self.network.fluid,
                        cross_section=Circular.create(internal_diameter=Q_(test_d, 'mm')),
                        volume_flow_rate=flow,
                        wall_roughness=roughness
                    )
                    f = duct_test.specific_pressure_drop.to('Pa/m').magnitude
                    if abs(f - target_friction) < min_diff:
                        min_diff = abs(f - target_friction)
                        best_d = test_d
                cs = Circular.create(internal_diameter=Q_(best_d, 'mm'))

            # 2. Add Fittings
            segment_fittings = df_fittings[df_fittings['segment_id'] == row['segment_id']]
            total_zeta = 0
            for _, f_row in segment_fittings.iterrows():
                zeta = get_fitting_zeta(f_row['fitting_type'], f_row['zeta_override'])
                total_zeta += zeta * f_row['quantity']

            # 3. Create Duct Object
            duct = Duct.create(
                length=Q_(row['length_m'], 'm'),
                fluid=self.network.fluid,
                cross_section=cs,
                volume_flow_rate=flow,
                wall_roughness=roughness
            )
            if total_zeta > 0:
                duct.add_fitting(total_zeta)

            # 4. Add to network
            self.network.add_conduit(
                conduit=duct,
                conduit_ID=row['segment_id'],
                start_node_ID=str(row['from_node']),
                end_node_ID=str(row['to_node'])
            )
            
            # Store metadata for UI
            results.append({
                'id': row['segment_id'],
                'from': row['from_node'],
                'to': row['to_node'],
                'flow': row['flow_l_s'],
                'size': f"{cs.width.to('mm').magnitude:.0f}x{cs.height.to('mm').magnitude:.0f}" if row['shape'] == 'rectangular' else f"D{cs.internal_diameter.to('mm').magnitude:.0f}",
                'velocity': duct.velocity.to('m/s').magnitude,
                'press_drop': duct.pressure_drop.to('Pa').magnitude,
                'type': row.get('type', 'duct') if 'type' in row else 'duct'
            })

        return self.network, results
