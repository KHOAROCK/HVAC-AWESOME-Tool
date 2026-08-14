# 📊 HVAC DUCT CALCULATOR - QUICK REFERENCE GUIDE
**Bản tóm tắt các biến chính và flow xử lý**

---

## 🎯 VARIABLE REFERENCE - Tất cả các biến chính

### **MODULE 1: Duct Sizing**

#### `DuctSolver` class (core/solver.py)
```python
# Constructor
temp_c = 20                    # Nhiệt độ tính toán (°C)
pressure_pa = 101325           # Áp suất (Pa)
self.fluid = Air object        # Object không khí từ python-hvac

# Method size_rectangular()
flow_l_s: float                # Lưu lượng (L/s)
target_friction_pa_m: float    # Mục tiêu friction (Pa/m), default=0.8
width_mm: float                # Chiều rộng cố định (mm)
height_mm: float               # Chiều cao tính (mm)
material: str                  # "galvanized_steel", "stainless_steel"

# Returns:
{
    'width_mm': float,
    'height_mm': float,
    'velocity_m_s': float,           # v (m/s)
    'friction_pa_m': float,          # f (Pa/m)
    'equiv_diameter_mm': float       # De (mm)
}

# Method size_circular()
diameter_mm: float             # Tính đường kính tròn
velocity_m_s: float
friction_pa_m: float
```

#### `NetworkBuilder` class (core/network_builder.py)
```python
# Constructor
temp_c: float = 20

# Method from_data()
segments_data: List[dict]      # Danh sách đoạn ống
fittings_data: List[dict]      # Danh sách fitting
target_friction: float = 0.8   # Pa/m

# Segment structure:
{
    'segment_id': str,
    'flow_l_s': float,
    'length_m': float,
    'shape': str,              # "rectangular" | "circular"
    'material': str,           # "galvanized_steel" ...
    'width_mm': float,         # (rect only)
}

# Fitting structure:
{
    'segment_id': str,
    'fitting_type': str,       # "elbow_90", "tee_branch"...
    'quantity': int,
    'zeta_override': float | None
}
```

#### `SizeCandidate` dataclass (core/size_suggester.py)
```python
shape: str                     # "round" | "rect"
diameter_mm: int              # Ø (round only)
width_mm: int                 # W (rect only)
height_mm: int                # H (rect only)
velocity_m_s: float           # v (m/s)
friction_pa_m: float          # f (Pa/m)
equiv_diameter_mm: float      # De (mm)
aspect_ratio: float | None    # H/W
delta_pa_m: float             # |f - target|
label: str                    # "Ø200" | "400×300"
```

---

### **MODULE 2: Terminal Sizing**

#### `TerminalSizer` class (core/terminal_sizing.py)
```python
# Variables từ grille database:
offset_mm: float              # Khoảng cách miệng từ trần
free_area_percent: float      # % diện tích thông (%)
v_face_min: float             # Vận tốc cổ tối thiểu (m/s)
v_face_max: float             # Vận tốc cổ tối đa (m/s)
application: str              # "Cấp lạnh", "Hồi gió"

# Method calculate_face_velocity()
airflow_l_s: float            # Lưu lượng (L/s)
neck_width_mm: float          # Chiều rộng cổ (mm)
neck_height_mm: float         # Chiều cao cổ (mm)
free_area_percent: float      # % diện tích thông

# Returns:
v_face_m_s: float             # Vận tốc cổ (m/s)

# Method evaluate_grille()
face_velocity_m_s: float
v_max: float

# Returns:
(status: str, msg: str)       # ("success"/"warning", message)

# Flex Duct Standards:
max_ls: float                 # Lưu lượng tối đa (L/s)
dia: int                      # Ø ống mềm (mm)
l_max: float                  # Chiều dài tối đa (m)
```

---

### **MODULE 3: Ventilation**

#### Ventilation Calculation (core/ventilation_calc.py)
```python
# Constants
LS_TO_M3H = 3.6               # Conversion factor

# calc_vbz() - Breathing Zone Outdoor Airflow
room_type: str                # "office", "bedroom", "conference_room"
area_m2: float                # Diện tích (m²)
people: float | None          # Số người (người)

# FRESH_AIR_DB structure:
{
    "room_type": {
        "rp": float,          # L/s per person
        "ra": float,          # L/s per m²
        "density": float      # Person per m²
    }
}

# calc_voz() - Zone Outdoor Airflow
vbz_ls: float                 # Breathing zone airflow (L/s)
ez: float = 1.0               # Distribution effectiveness

# calc_vot_multizone_recirculating()
zones: List[dict]             # Zone parameters
system_population_ps: float   # Total people in system
ev: float = 1.0               # System effectiveness
```

---

### **MODULE 4: Condensate**

#### CondensateSizer (core/condensate_sizer.py)
```python
# DRAIN_PIPE_CAPACITY:
21: 34.0                      # Ø21mm → 34 L/h
27: 60.0
34: 105.0
42: 205.0
60: 420.0

# HCMC_CLIMATE:
{
    month: {
        "Tdb": float,         # Nhiệt độ (°C)
        "RH": float           # Độ ẩm (%)
    }
}

# calculate_by_hp()
kw_cooling: float             # Công suất lạnh (kW)
count: int = 1                # Số máy
is_inverter: bool = True      # Máy biến tần?

# Returns:
flow_l_h: float               # Lưu lượng nước (L/h)

# calculate_psychrometric()
airflow_m3_h: float           # Lưu lượng gió (m³/h)
t_in: float                   # Nhiệt độ vào (°C)
rh_in: float                  # Độ ẩm vào (%)
t_out: float = 14.0           # Nhiệt độ dàn lạnh (°C)
rh_out: float = 95.0          # Độ ẩm dàn lạnh (%)

# Returns:
(gnn: float, q_cool: float)   # (Nước ngưng L/h, Công suất lạnh kW)

# get_pipe_size()
flow_l_h: float               # Lưu lượng nước (L/h)
safety_factor: float = 0.8    # Hệ số an toàn

# Returns:
size_mm: int                  # Ø ống thoát (mm)
```

---

### **MODULE 5: Unit Converter**

#### Conversion Factors (ui/page_converter.py)
```python
# Airflow
L/s ↔ m³/h:           1 L/s = 3.6 m³/h
L/s ↔ m³/min:         1 L/s = 0.06 m³/min

# Power
1 HP (Non-Inv) = 9000 BTU/h = 2.5 kW = 0.75 kW-elec
1 HP (Inverter) = 9700 BTU/h = 2.8 kW = 0.75 kW-elec
1 Ton = 12000 BTU/h = 3.52 kW

# Pressure
1 Pa = 0.01 mbar
1 kPa = 1000 Pa = 10.2 mH₂O = 0.01 Bar = 0.145 PSI
1 Bar = 100 kPa = 10.2 mH₂O = 100,000 Pa
1 mH₂O = 9.81 kPa

# Velocity
1 m/s = 196.85 FPM
1 FPM = 0.00508 m/s
```

---

### **MODULE 6: Smoke Corridor**

#### SmokeCorridorResult (core/smoke_corridor.py)
```python
RHO_SMOKE = 0.6 kg/m³         # Mật độ khí khói
RHO_AIR = 1.2 kg/m³           # Mật độ không khí
FAN_MARGIN = 1.1              # Dự trữ quạn (10%)
MAKEUP_RATIO = 0.9            # Tỷ lệ gió cấp

# calculate_smoke_corridor()
building_type: str            # "Nhà ở" | "Nhà công cộng"
B: float                      # Chiều rộng hành lang (m)
H_input: float                # Chiều cao nhập (m)
Kd: float = 1.0               # Hệ số hiệu chỉnh
Av: float = 0.315             # Diện tích lỗ (m²)
delta_p_valve: float = 200.0  # Áp suất van (Pa)
n_closed: int = 0             # Số cửa đóng

# SMOKE_CORRIDOR_N_TABLE:
B_points: [0.6, 0.9, 1.2, 1.8, 2.4]  # Chiều rộng
n_nha_o: [1.00, 0.82, 0.70, 0.51, 0.41]
n_cong_co: [1.05, 0.91, 0.80, 0.62, 0.50]

# Result structure:
{
    'building_type': str,
    'B': float,                # Chiều rộng thực (m)
    'H_input': float,          # Chiều cao nhập
    'H_used': float,           # Chiều cao sử dụng (2.0-2.5)
    'n': float,                # N value từ bảng
    'Kd': float,
    'G1_kgh': float,           # Lưu lượng khói (kg/h)
    'Q1_m3h': float,           # Lưu lượng khói (m³/h)
    'G_valve_kgh': float,      # Từ van (kg/h)
    'G_valve_m3h': float,      # Từ van (m³/h)
    'G_duct_m3h': float,       # Ống dẫn (m³/h)
    'Q_total_m3h': float,      # Tổng (m³/h)
    'Q_fan_m3h': float,        # Quạn (m³/h)
    'Q_makeup_m3h': float,     # Gió cấp (m³/h)
    'h_was_clamped': bool      # H đã được clamp?
}
```

---

### **MODULE 7: Pressurization**

#### PressurizationResult (core/pressurization.py)
```python
DISCHARGE_COEFF = 0.83        # Hệ số xả
DOOR_VELOCITY = 1.3 m/s       # Vận tốc qua cửa
FAN_MARGIN = 1.1              # Dự trữ quạn (10%)

# DOOR_LEAK_AREA:
"vao_don": 0.010              # Cửa vào (m²)
"ra_don": 0.020               # Cửa ra (m²)
"doi": 0.030                  # Cửa 2 chiều (m²)
"thang_may": 0.030            # Cửa thang máy (m²)

# PRESSURIZATION_SUBTYPES:
{
    "Loại buồng": {
        "n_open": int,        # Số cửa mở
        "delta_p": float,     # Áp suất (Pa)
        "door_type_default": str
    }
}

# calculate_pressurization()
subtype: str                  # A/B/C/D/E
W_m: float                    # Chiều rộng cửa (m)
H_m: float                    # Chiều cao cửa (m)
door_groups: List[DoorGroup]  # Danh sách cửa
delta_p: float | None         # Áp suất (Pa)
n_open: int | None            # Số cửa mở
n_floors_or_grilles: int = 1
F_dc: float = 45.0            # Lực đóng tối đa (N)
handle_distance_from_hinge_m: float = 0.1

# Result:
{
    'subtype': str,
    'W_m': float,
    'H_m': float,
    'perimeter_m': float,         # Chu vi
    'A_door_m2': float,           # Diện tích cửa
    'delta_p': float,             # Áp suất (Pa)
    'n_open': int,
    'AE_total_m2': float,         # Tổng diện tích lỗ
    'Q1_m3s': float,              # Lưu lượng lỗ (m³/s)
    'Q2_m3s': float,              # Lưu lượng cửa mở (m³/s)
    'Q_total_m3s': float,
    'Q_total_m3h': float,
    'Q_fan_m3h': float,           # Quạn (m³/h)
    'Q_prd_m3s': float,           # Lưu lượng PRD (m³/s)
    'A_prd_m2': float,            # Diện tích PRD (m²)
    'prd_square_size_mm': float,  # Kích thước PRD
    'q_per_grille_m3h': float,
    'door_force_N': float,        # Lực đóng (N)
    'door_force_status': str      # "XANH"/"VÀNG"/"ĐỎ"
}
```

---

### **MODULE 8: Smoke Room**

#### SmokeRoomResult (core/smoke_room.py)
```python
RHO_ROOM_SMOKE = 0.612 kg/m³  # Mật độ khí khói phòng
FAN_MARGIN = 1.1              # Dự trữ quạn
MAKEUP_RATIO = 0.9            # Tỷ lệ gió cấp

# calculate_smoke_room()
A: float                      # Diện tích sàn (m²)
has_sprinkler: bool           # Có sprinkler?
y: float = 2.5                # Chiều cao (m)
Ks: float = 1.0               # Hệ số hiệu chỉnh

# Result:
{
    'A': float | None,
    'has_sprinkler': bool,
    'Pf_calc': float | None,      # Áp suất tính (Pa)
    'Pf_used': float,             # Áp suất sử dụng (Pa)
    'y': float,                   # Chiều cao (m)
    'Ks': float,
    'G_kgh': float,               # Lưu lượng khói (kg/h)
    'Q_room_m3h': float,          # Lưu lượng phòng (m³/h)
    'G_duct_m3h': float,          # Ống dẫn (m³/h)
    'Q_total_m3h': float,
    'Q_fan_m3h': float,           # Quạn (m³/h)
    'Q_makeup_m3h': float,        # Gió cấp (m³/h)
    'requires_H5_warning': bool
}
```

---

### **MODULE 9: Car Park**

#### CarParkResult (core/car_park.py)
```python
ZONE_LIMIT_M2 = 3000.0        # Giới hạn zone (m²)
CO_SENSOR_RADIUS_M = 14.0     # Bán kính cảm biến (m)

# calculate_car_park()
zones: List[dict]             # {"zone_name", "S_m2", "H_m"}
opening_height_m: float       # Chiều cao lỗ (m)
opening_area_m2: float        # Diện tích lỗ (m²)
farthest_distance_m: float    # Khoảng cách xa (m)
P1_pa: float                  # Áp suất 6 ACH (Pa)
fresh_air_ratio: float = 0.9  # Tỷ lệ gió tươi
ramp_natural_ventilation: bool = False

# Zone structure:
{
    'S_m2': float,            # Diện tích (m²)
    'H_m': float              # Chiều cao (m)
}

# Result:
{
    'S_total_m2': float,
    'n_zone_min': int,
    'emergency_required': bool,
    'classification': str,
    'condition_opening_height_ok': bool,
    'condition_opening_area_ok': bool,
    'condition_distance_ok': bool,
    'zones': list,            # [CarParkZoneResult, ...]
    'P1_pa': float,           # Áp suất 6 ACH
    'P2_pa': float,           # Áp suất 9 ACH
    'ramp_natural_ventilation': bool,
    'fresh_air_note': str
}
```

---

### **MODULE 10: Plenum Box**

#### Plenum Sizing (ui/page_duct_plenum.py)
```python
hp_val: float                 # Công suất HP
cap_mode: str                 # "HP" | "kW"
box_type: str                 # "Supply" | "Return"

# Conversion:
1 HP (Inverter) = 2.8 kW
1 HP (Non-Inv) = 2.5 kW

# Suggested Length Table:
≤2.5 HP:
  - Supply: 200-300 mm
  - Return: 300-400 mm
  
3-6 HP:
  - Supply: 400-500 mm
  - Return: 500-600 mm
  
6-10 HP:
  - Supply: 600-800 mm
  - Return: 700-1000 mm
  
>10 HP:
  - Supply: 900-1000 mm
  - Return: 1000-1200 mm

Minimum: 250 mm (cả Supply và Return)
```

---

### **MODULE 11: Psychrometric**

#### PsychrometricEngine (utils/psychrometric_engine.py)
```python
# Supported modes:
"TDB_RH"    # Dry Bulb + Relative Humidity
"TDB_TWB"   # Dry Bulb + Wet Bulb
"TDB_TDP"   # Dry Bulb + Dew Point
"TDB_W"     # Dry Bulb + Humidity Ratio

# create_air_state()
mode: str
values: dict                  # {"Tdb": float, "RH": float, ...}
pressure_pa: float | None = None

# HumidAir object properties:
Tdb: float                    # Dry Bulb (°C)
Twb: float                    # Wet Bulb (°C)
Tdp: float                    # Dew Point (°C)
RH: float                     # Relative Humidity (%)
W: float                      # Humidity Ratio (kg/kg)
h: float                      # Enthalpy (J/kg)
rho: float                    # Density (kg/m³)
v: float                      # Specific Volume (m³/kg)
```

---

### **MODULE 12: Noise Check**

#### ASHRAE Noise (core/noise_checker.py)
```python
# DUCT_MAX_VELOCITY (m/s):
Ceiling Type: ["in_ceiling_plenum", "exposed_ceiling_tile", 
               "below_slab_no_ceiling"]
RC Level: [45, 35, 25]
Shape: ["rect", "round"]

Example:
- Trong gen, RC 35, rect: ≤12.7 m/s
- Dưới trần, RC 25, round: ≤8.6 m/s

# TERMINAL_MAX_VELOCITY (m/s):
Supply: {45: 3.2, 35: 2.5, 25: 1.8}
Return: {45: 3.8, 35: 3.0, 25: 2.2}

# Target RC by Room Type:
Private office: RC 30 → 35 dBA
Conference: RC 30 → 35 dBA
Teleconference: RC 25 → 30 dBA
Open office: RC 40 → 45 dBA
```

---

## 📊 DATA FLOW DIAGRAM

```
┌──────────────────────────────────┐
│   USER INPUT (Streamlit UI)      │
│ - Lưu lượng, kích thước, vật liệu│
│ - Fitting, độ cao, temperature   │
└──────────────┬───────────────────┘
               │
        ┌──────▼────────┐
        │  Validation   │
        │  Input check  │
        └──────┬────────┘
               │
      ┌────────▼─────────┐
      │  SELECT MODULE   │
      │ (Duct/Terminal/  │
      │  Ventilation...) │
      └────────┬─────────┘
               │
    ┌──────────┼──────────┐
    │          │          │
    ▼          ▼          ▼
┌─────────┐┌────────┐┌──────────┐
│DuctSolver│Smoke*  │Condense  │
│Network- │Pressur │Psych     │
│Builder  │CarPark │Converter │
└────┬────┘└───┬────┘└────┬─────┘
     │         │          │
     └─────────┼──────────┘
               │
      ┌────────▼─────────┐
      │   python-hvac    │
      │   CoolProp       │
      │   Calculation    │
      └────────┬─────────┘
               │
      ┌────────▼─────────────┐
      │  Format Results      │
      │  - Dict/Dataclass   │
      │  - Tables/Values    │
      └────────┬─────────────┘
               │
      ┌────────▼─────────────┐
      │  Validation Output   │
      │  - Range check      │
      │  - Warning flags    │
      └────────┬─────────────┘
               │
      ┌────────▼─────────────┐
      │  DISPLAY (Streamlit) │
      │  - Metric/Table      │
      │  - Chart/Graph       │
      │  - Export Excel/PDF  │
      └──────────────────────┘
```

---

## 🔗 IMPORT STRUCTURE

```
app.py (Entry point)
  ├── ui/
  │   ├── page_duct_sizing.py
  │   ├── page_grille_sizing.py
  │   ├── page_duct_plenum.py
  │   ├── page_converter.py
  │   ├── page_smoke_corridor.py
  │   ├── page_smoke_room.py
  │   ├── page_smoke_pressurization.py
  │   ├── page_car_park.py
  │   ├── page_condensate.py
  │   ├── page_ventilation.py
  │   ├── page_psychrometrics.py
  │   └── page_duct_settings.py
  │
  ├── core/
  │   ├── solver.py (DuctSolver)
  │   ├── network_builder.py (NetworkBuilder)
  │   ├── size_suggester.py (suggest_round/rectangular)
  │   ├── terminal_sizing.py (TerminalSizer)
  │   ├── ventilation_calc.py (calc_vbz, calc_voz, etc.)
  │   ├── condensate_sizer.py (CondensateSizer)
  │   ├── smoke_corridor.py (calculate_smoke_corridor)
  │   ├── smoke_room.py (calculate_smoke_room)
  │   ├── pressurization.py (calculate_pressurization)
  │   ├── car_park.py (calculate_car_park)
  │   ├── noise_checker.py (ASHRAE Noise tables)
  │   ├── fitting_db.py (get_material_roughness, get_fitting_zeta)
  │   ├── db_manager.py (DBManager - centralized data)
  │   └── ventilation_db.py (FRESH_AIR_DB, EXHAUST_DB)
  │
  ├── utils/
  │   ├── psychrometric_engine.py (create_air_state)
  │   ├── psychrometric_chart.py (Chart rendering)
  │   ├── psychrometric_design.py (Design processes)
  │   ├── export_manager.py (Excel export)
  │   └── helpers.py (Utility functions)
  │
  ├── data/
  │   ├── fitting_smacna.json
  │   ├── grille_db.json
  │   ├── material_roughness.json
  │   ├── lookup_tables.py
  │   └── experience_tables.py
  │
  └── tests/
      ├── conftest.py
      ├── test_size_suggester.py
      ├── test_sizing.py
      └── test_tree_rendering.py

External:
  ├── python-hvac (Quantity, Duct, DuctNetwork, Fluid, HumidAir)
  ├── CoolProp (Thermodynamic properties)
  ├── streamlit (UI framework)
  ├── pandas (Data handling)
  └── pint (Unit management)
```

---

**END OF QUICK REFERENCE**
