import pandas as pd
import os

# Define path
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEMPLATE_PATH = os.path.join(PROJECT_ROOT, "data", "template_input.xlsx")

# Sheet 1: Segments
segments_data = {
    'segment_id': ['S1', 'S2', 'S3'],
    'from_node': ['AHU', 'N1', 'N1'],
    'to_node': ['N1', 'N2', 'N3'],
    'flow_l_s': [1000, 600, 400],
    'length_m': [10.0, 5.0, 5.0],
    'shape': ['rectangular', 'rectangular', 'circular'],
    'material': ['galvanized_steel', 'galvanized_steel', 'stainless_steel'],
    'note': ['Main supply', 'Branch A', 'Branch B']
}

# Sheet 2: Fittings
fittings_data = {
    'segment_id': ['S1', 'S1', 'S2', 'S3'],
    'fitting_type': ['elbow_90_rect_vane', 'vcd_open', 'tee_branch_rect', 'elbow_90_circ_r1D'],
    'quantity': [2, 1, 1, 1],
    'zeta_override': [None, None, None, None],
    'note': ['', '', '', '']
}

with pd.ExcelWriter(TEMPLATE_PATH, engine='openpyxl') as writer:
    pd.DataFrame(segments_data).to_excel(writer, sheet_name='Segments', index=False)
    pd.DataFrame(fittings_data).to_excel(writer, sheet_name='Fittings', index=False)

print(f"Created template at {TEMPLATE_PATH}")
