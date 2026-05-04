SMOKE_CORRIDOR_N_TABLE = {
    "B_points": [0.6, 0.9, 1.2, 1.8, 2.4],
    "n_nha_o": [1.00, 0.82, 0.70, 0.51, 0.41],
    "n_cong_co": [1.05, 0.91, 0.80, 0.62, 0.50],
}
DOOR_LEAK_AREA = {"vao_don":0.010, "ra_don":0.020, "doi":0.030, "thang_may":0.030}
DOOR_STD_PERIMETER = 5.6
PRESSURIZATION_SUBTYPES = {
    "A. Buồng thang N2": {"n_open":3, "delta_p":50.0, "door_type_default":"vao_don", "note":"Aleak chuẩn: 0.01 m² cửa vào / 0.02 m² cửa ra"},
    "B. Phòng đệm thang bộ": {"n_open":1, "delta_p":25.0, "door_type_default":"vao_don", "note":"Aleak chuẩn: 0.01 m² cửa đơn"},
    "C. Sảnh thang máy thường": {"n_open":1, "delta_p":25.0, "door_type_default":"vao_don", "note":"Aleak chuẩn: 0.01 m² cửa đơn"},
    "D. Phòng đệm TM chữa cháy": {"n_open":1, "delta_p":25.0, "door_type_default":"vao_don", "note":"Aleak chuẩn: 0.01 m² cửa đơn"},
    "E. Giếng thang máy": {"n_open":2, "delta_p":50.0, "door_type_default":"thang_may", "note":"Aleak chuẩn: 0.03 m²/cửa thang máy"},
}
