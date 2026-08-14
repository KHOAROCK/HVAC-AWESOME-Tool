# tests/test_iaq_exporter.py
import sys
import os
from pathlib import Path

# Add core to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.iaq import IAQRoomInput, evaluate_room_iaq_full
from core.iaq.iaq_exporter import generate_iaq_excel_report, generate_iaq_zip_package

def test_iaq_exporter_runs_successfully():
    # 1. Arrange: Create a sample room input and schedule
    room = IAQRoomInput(
        room_name="Test Room",
        room_type="office",
        area_m2=20.0,
        height_m=3.0,
        required_oa_m3h=100.0,
        actual_oa_m3h=80.0,
        supply_air_m3h=200.0,
        outdoor_co2_ppm=400.0,
        initial_co2_ppm=400.0,
        pm25_ugm3=10.0,
        temperature_c=24.0,
        rh_percent=50.0,
        activity="office"
    )
    schedule = [0, 0, 5, 5, 5, 0, 0] # simple schedule
    
    # 2. Act: Run full IAQ analysis
    result = evaluate_room_iaq_full(room, schedule)
    results = [result]
    
    # 3. Assert: Generate Excel & ZIP bytes
    excel_bytes = generate_iaq_excel_report(results, default_outdoor_co2=400.0)
    zip_bytes = generate_iaq_zip_package(results, default_outdoor_co2=400.0)
    
    assert isinstance(excel_bytes, bytes)
    assert len(excel_bytes) > 0
    
    assert isinstance(zip_bytes, bytes)
    assert len(zip_bytes) > 0
