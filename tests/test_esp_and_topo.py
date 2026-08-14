import sys
import os

# Add root directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.esp_engine import calculate_row, calculate_table
from utils.cad_bridge import DuctTopologySolver


def test_straight_duct_friction_engine():
    # 1. Test pro mode straight duct calculation
    row_pro = {
        "id": "S1-1",
        "description": "Ống thẳng cấp",
        "item_key": "straight_duct",
        "q_m3h": 1000.0,
        "w_mm": 400.0,
        "h_mm": 300.0,
        "d_mm": 0.0,
        "length_m": 15.0,
        "qty": 2,
        "manual_pa": 0.0,
    }
    
    # Calculate with unit_friction = 1.0 (default)
    res_1 = calculate_row(row_pro, mode="pro", unit_friction=1.0)
    assert res_1["dp_per_m"] == 1.0
    assert res_1["friction_pa"] == 1.0 * 15.0 * 2
    assert res_1["local_pa"] == 0.0
    assert res_1["total_pa"] == 30.0
    
    # Calculate with custom unit_friction = 1.5
    res_2 = calculate_row(row_pro, mode="pro", unit_friction=1.5)
    assert res_2["dp_per_m"] == 1.5
    assert res_2["friction_pa"] == 1.5 * 15.0 * 2
    assert res_2["local_pa"] == 0.0
    assert res_2["total_pa"] == 45.0

    # 2. Test quick mode straight duct calculation
    res_quick = calculate_row(row_pro, mode="quick", unit_friction=1.2)
    assert res_quick["dp_per_m"] == 1.2
    assert res_quick["friction_pa"] == 1.2 * 15.0 * 2
    assert res_quick["local_pa"] == 0.0
    assert res_quick["total_pa"] == 36.0


def test_table_calculation_with_unit_friction():
    rows = [
        {
            "id": "S1-1",
            "description": "Ống thẳng 1",
            "item_key": "straight_duct",
            "q_m3h": 1000.0,
            "w_mm": 400.0,
            "h_mm": 300.0,
            "d_mm": 0.0,
            "length_m": 10.0,
            "qty": 1,
            "manual_pa": 0.0,
        },
        {
            "id": "S1-2",
            "description": "Ống thẳng 2",
            "item_key": "straight_duct",
            "q_m3h": 800.0,
            "w_mm": 300.0,
            "h_mm": 200.0,
            "d_mm": 0.0,
            "length_m": 5.0,
            "qty": 2,
            "manual_pa": 0.0,
        }
    ]
    
    res = calculate_table(rows, mode="pro", safety_factor=1.1, unit_friction=1.8)
    assert res["total_local_pa"] == 0.0
    # Expected friction: (1.8 * 10 * 1) + (1.8 * 5 * 2) = 18 + 18 = 36.0 Pa
    assert res["total_friction_pa"] == 36.0
    assert res["subtotal_pa"] == 36.0
    assert res["design_esp_pa"] == round(36.0 * 1.1, 2)


def test_topology_leaf_sinks_and_critical_path():
    # Construct mock ducts representing a Y-branch network
    # Source Fan is at (0, 0)
    # Node 0: (0, 0) -> Fan
    # Node 1: (10000, 0) -> Main segment end / Branch junction
    # Node 2: (20000, 5000) -> Branch A end (open end - degree == 1)
    # Node 3: (20000, -5000) -> Branch B end with explicit GRILLE block
    
    mock_ducts = [
        {
            "handle": "D1",
            "type": "RECT_DUCT",
            "start": (0.0, 0.0),
            "end": (10000.0, 0.0),
            "w_mm": 500.0,
            "h_mm": 400.0,
            "d_mm": 0.0,
            "length_m": 10.0,
        },
        {
            "handle": "D2",
            "type": "RECT_DUCT",
            "start": (10000.0, 0.0),
            "end": (20000.0, 5000.0),
            "w_mm": 300.0,
            "h_mm": 200.0,
            "d_mm": 0.0,
            "length_m": 11.18, # sqrt(10^2 + 5^2) = 11.18m
        },
        {
            "handle": "D3",
            "type": "RECT_DUCT",
            "start": (10000.0, 0.0),
            "end": (20000.0, -5000.0),
            "w_mm": 300.0,
            "h_mm": 200.0,
            "d_mm": 0.0,
            "length_m": 11.18,
        }
    ]
    
    mock_blocks = [
        {
            "name": "QUAT_CAP_GIOM",
            "pos": (0.0, 0.0),
        },
        {
            "name": "MIENG_GIO_DIFFUSER",
            "pos": (20000.0, -5000.0),
        }
    ]
    
    solver = DuctTopologySolver(mock_ducts, mock_blocks)
    solver.build_network(cluster_tolerance=100.0)
    
    # Verify nodes, source and sinks detection
    # Source node must be the one mapped to the FAN block at (0, 0)
    source_coord = solver.nodes[solver.source_node]
    assert source_coord == (0.0, 0.0)
    
    # Verification of robust sink detection:
    # Explicit GRILLE block is at (20000, -5000).
    # Open leaf node at (20000, 5000) has degree 1 and is not source.
    # Sinks should contain BOTH terminal nodes!
    sink_coords = [solver.nodes[s] for s in solver.sink_nodes]
    assert (20000.0, -5000.0) in sink_coords
    assert (20000.0, 5000.0) in sink_coords
    
    # 2. Test solve_critical_path under flow conservation
    # Branch 1 (to open end): D1 + D2
    # Branch 2 (to grille): D1 + D3
    # Total paths found must be 2!
    paths = solver.find_all_paths()
    assert len(paths) == 2
    
    # Verify solve_critical_path is working correctly and passing unit_friction
    traced_rows, total_pa = solver.solve_critical_path(
        system="supply",
        q_mode="total",
        q_total=4000.0,
        q_grille=1000.0,
        cluster_tolerance=100.0,
        unit_friction=1.5
    )
    
    # Verify rows generated
    assert len(traced_rows) > 0
    
    # Calculate rows using the core engine
    calc_res = calculate_table(traced_rows, mode="quick", system="supply", unit_friction=1.5)
    calc_rows = calc_res["rows"]
    
    # The critical path must have straight_duct sections
    duct_rows = [r for r in calc_rows if r["item_key"] == "straight_duct"]
    assert len(duct_rows) == 2
    
    # Verify friction calculation using unit_friction=1.5
    # Total friction of straight ducts should be 1.5 * (10.0 + 11.18) = 31.77 Pa
    total_straight_friction = sum(d["friction_pa"] for d in duct_rows)
    assert abs(total_straight_friction - 31.77) < 0.05


def test_solve_selected_route():
    # Linear route of 3 segments in series
    mock_ducts = [
        {
            "handle": "D1",
            "type": "RECT_DUCT",
            "start": (0.0, 0.0),
            "end": (10000.0, 0.0),
            "w_mm": 600.0,
            "h_mm": 400.0,
            "d_mm": 0.0,
            "length_m": 10.0,
        },
        {
            "handle": "D2",
            "type": "RECT_DUCT",
            "start": (10000.0, 0.0),
            "end": (20000.0, 0.0),
            "w_mm": 400.0,
            "h_mm": 300.0,
            "d_mm": 0.0,
            "length_m": 10.0,
        },
        {
            "handle": "D3",
            "type": "RECT_DUCT",
            "start": (20000.0, 0.0),
            "end": (30000.0, 0.0),
            "w_mm": 300.0,
            "h_mm": 200.0,
            "d_mm": 0.0,
            "length_m": 10.0,
        }
    ]
    
    # Let's add simple blocks
    mock_blocks = [
        {
            "name": "QUAT_CAP_GIOM",
            "pos": (0.0, 0.0),
        },
        {
            "name": "MIENG_GIO_DIFFUSER",
            "pos": (30000.0, 0.0),
        }
    ]
    
    solver = DuctTopologySolver(mock_ducts, mock_blocks)
    
    traced_rows, total_pa = solver.solve_selected_route(
        system="supply",
        q_mode="total",
        q_total=4000.0,
        q_grille=1000.0,
        cluster_tolerance=100.0,
        unit_friction=1.5
    )
    
    assert len(traced_rows) > 0
    
    # Calculate rows using the core engine
    calc_res = calculate_table(traced_rows, mode="quick", system="supply", unit_friction=1.5)
    calc_rows = calc_res["rows"]
    
    # Verify the flows scaled according to area
    # D1 area = 240000, flow = 4000.0
    # D2 area = 120000, flow = 2000.0
    # D3 area = 60000, flow = 1000.0 (grille minimum)
    d1_row = next(r for r in calc_rows if r.get("item_key") == "straight_duct" and r.get("w_mm") == 600)
    d2_row = next(r for r in calc_rows if r.get("item_key") == "straight_duct" and r.get("w_mm") == 400)
    d3_row = next(r for r in calc_rows if r.get("item_key") == "straight_duct" and r.get("w_mm") == 300)
    
    assert d1_row["q_m3h"] == 4000.0
    assert d2_row["q_m3h"] == 2000.0
    assert d3_row["q_m3h"] == 1000.0


def test_fresh_air_system():
    # Verify that the fresh air system behaves as a supply-like system,
    # prepends outdoor equipment (FAL and Silencer), and appends "Miệng gió tươi" grille.
    mock_ducts = [
        {
            "handle": "DF1",
            "type": "RECT_DUCT",
            "start": (0.0, 0.0),
            "end": (10000.0, 0.0),
            "w_mm": 400.0,
            "h_mm": 300.0,
            "d_mm": 0.0,
            "length_m": 10.0,
        }
    ]
    mock_blocks = [
        {
            "name": "QUAT_CAP_GIOM",
            "pos": (0.0, 0.0),
        },
        {
            "name": "MIENG_GIO_DIFFUSER",
            "pos": (10000.0, 0.0),
        }
    ]
    
    solver = DuctTopologySolver(mock_ducts, mock_blocks)
    traced_rows, total_pa = solver.solve_selected_route(
        system="fresh",
        q_mode="total",
        q_total=1000.0,
        q_grille=1000.0,
        cluster_tolerance=100.0,
        unit_friction=1.5
    )
    
    # Calculate rows using the core engine
    calc_res = calculate_table(traced_rows, mode="quick", system="fresh", unit_friction=1.5)
    calc_rows = calc_res["rows"]
    
    # We should have FAL, Silencer, Straight Duct, and "Miệng gió tươi"
    assert any("FAL" in r["description"] for r in calc_rows)
    assert any(" tiêu âm " in r["description"] for r in calc_rows)
    assert any("Miệng gió tươi" in r["description"] for r in calc_rows)
    
    # Safety factor should be 1.05 (fresh/supply default)
    assert calc_res["safety_factor"] == 1.05


