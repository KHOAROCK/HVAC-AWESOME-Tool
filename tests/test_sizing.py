import sys
import os

# Add core to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.solver import DuctSolver

def test_compare_with_web():
    solver = DuctSolver(temp_c=20)
    
    print("--- TEST CASE: 275 l/s, Width 300mm, Target 0.65 Pa/m ---")
    result = solver.size_rectangular(
        flow_l_s=275, 
        target_friction_pa_m=0.65, 
        width_mm=300, 
        material="galvanized_steel"
    )
    
    print(f"Calculated Height: {result['height_mm']} mm")
    print(f"Calculated Velocity: {result['velocity_m_s']:.3f} m/s")
    print(f"Calculated Friction: {result['friction_pa_m']:.3f} Pa/m")
    print(f"Equivalent Diameter: {result['equiv_diameter_mm']:.1f} mm")
    
    # Comparison
    expected_h = 250
    expected_v = 3.667
    expected_f = 0.650
    expected_de = 299.1
    
    print("\n--- COMPARISON ---")
    print(f"Height Error: {abs(result['height_mm'] - expected_h)} mm")
    print(f"Velocity Error: {abs(result['velocity_m_s'] - expected_v):.4f} m/s")
    print(f"Friction Error: {abs(result['friction_pa_m'] - expected_f):.4f} Pa/m")
    print(f"Eq.Dia Error: {abs(result['equiv_diameter_mm'] - expected_de):.1f} mm")

if __name__ == "__main__":
    test_compare_with_web()
