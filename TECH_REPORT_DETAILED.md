# 📋 BÁO CÁO KỸ THUẬT CHI TIẾT - HVAC DUCT CALCULATOR
**Ngày báo cáo:** 09/05/2026  
**Phiên bản App:** Production v2.1  
**Framework:** Streamlit + Python 3.12  
**Engine tính toán:** python-hvac library (custom fork)

---

## 📑 MỤC LỤC
1. [Kiến trúc tổng quan](#kiến-trúc-tổng-quan)
2. [Module 1: Tính toán kích thước ống gió (Duct Sizing)](#module-1-tính-toán-kích-thước-ống-gió)
3. [Module 2: Tính toán miệng gió (Air Terminal Sizing)](#module-2-tính-toán-miệng-gió)
4. [Module 3: Tính toán thông gió (Ventilation Calculation)](#module-3-tính-toán-thông-gió)
5. [Module 4: Tính toán nước ngưng (Condensate Sizing)](#module-4-tính-toán-nước-ngưng)
6. [Module 5: Công cụ đổi đơn vị (Unit Converter)](#module-5-công-cụ-đổi-đơn-vị)
7. [Module 6: Hút khói hành lang (Smoke Corridor Extraction)](#module-6-hút-khói-hành-lang)
8. [Module 7: Tạo áp chống khói (Pressurization System)](#module-7-tạo-áp-chống-khói)
9. [Module 8: Hút khói phòng (Smoke Room Extraction)](#module-8-hút-khói-phòng)
10. [Module 9: Thông gió hầm xe (Car Park Ventilation)](#module-9-thông-gió-hầm-xe)
11. [Module 10: Tính toán hộp box gió (Plenum Sizing)](#module-10-tính-toán-hộp-box-gió)
12. [Module 11: Phân tích khí ẩm (Psychrometric Analysis)](#module-11-phân-tích-khí-ẩm)
13. [Kiểm tra độ ồn (Noise Checking)](#kiểm-tra-độ-ồn)
14. [Cơ sở dữ liệu (Database & Lookup Tables)](#cơ-sở-dữ-liệu)

---

## 🏗️ Kiến trúc tổng quan

```
┌─────────────────────────────────────────────────────────────┐
│                   STREAMLIT UI LAYER                        │
│  ┌──────────────┐ ┌──────────────┐ ┌──────────────────┐    │
│  │ page_duct_   │ │ page_grille_ │ │ page_duct_       │    │
│  │ sizing.py    │ │ sizing.py    │ │ plenum.py        │    │
│  └──────┬───────┘ └──────┬───────┘ └──────┬───────────┘    │
│         │                 │                │                │
│  ┌──────────────┐ ┌──────────────┐ ┌──────────────────┐    │
│  │ page_smoke_  │ │ page_smoke_  │ │ page_smoke_      │    │
│  │ corridor.py  │ │ room.py      │ │ pressurization  │    │
│  └──────┬───────┘ └──────┬───────┘ └──────┬───────────┘    │
│         │                 │                │                │
│  ┌──────────────┐ ┌──────────────┐ ┌──────────────────┐    │
│  │ page_car_    │ │ page_duct_   │ │ page_converter.  │    │
│  │ park.py      │ │ settings.py  │ │ py               │    │
│  └──────┬───────┘ └──────┬───────┘ └──────┬───────────┘    │
│         │                 │                │                │
│  ┌──────────────┐ ┌──────────────┐ ┌──────────────────┐    │
│  │ page_        │ │ page_        │ │ page_            │    │
│  │ condensate.  │ │ ventilation. │ │ psychrometrics. │    │
│  │ py           │ │ py           │ │ py               │    │
│  └──────┬───────┘ └──────┬───────┘ └──────┬───────────┘    │
│         │                 │                │                │
└─────────┼─────────────────┼────────────────┼────────────────┘
          │                 │                │
┌─────────▼─────────────────▼────────────────▼────────────────┐
│              CORE CALCULATION ENGINE                        │
│  ┌──────────────────────────────────────────────────────┐  │
│  │ solver.py (DuctSolver)                              │  │
│  │  - Duct.create() → python-hvac wrapper              │  │
│  │  - size_rectangular() / size_circular()             │  │
│  │  - Iterative friction matching                      │  │
│  └──────────────────────────────────────────────────────┘  │
│                          │                                  │
│  ┌──────────────────────┴──────────────────────────────┐  │
│  │ network_builder.py (NetworkBuilder)                │  │
│  │  - from_excel() / from_data()                       │  │
│  │  - Builds DuctNetwork from segment data            │  │
│  └──────────────────────────────────────────────────────┘  │
│                          │                                  │
│  ┌──────────────────────┴──────────────────────────────┐  │
│  │ Specialized Modules:                                │  │
│  │ • terminal_sizing.py     (Air terminal calculation) │  │
│  │ • ventilation_calc.py    (Ventilation airflow)     │  │
│  │ • condensate_sizer.py    (Drain pipe sizing)       │  │
│  │ • smoke_corridor.py      (Hallway extraction)      │  │
│  │ • smoke_room.py          (Room extraction)         │  │
│  │ • pressurization.py      (Smoke pressurization)    │  │
│  │ • car_park.py            (Garage ventilation)      │  │
│  │ • noise_checker.py       (ASHRAE noise check)      │  │
│  │ • size_suggester.py      (Smart sizing candidate)  │  │
│  │ • psychrometric_engine.py(Humid air properties)    │  │
│  └──────────────────────────────────────────────────────┘  │
│                          │                                  │
│  ┌──────────────────────┴──────────────────────────────┐  │
│  │ Support Modules:                                    │  │
│  │ • fitting_db.py    (SMACNA fitting zeta database)  │  │
│  │ • db_manager.py    (Material & Grille database)    │  │
│  │ • lookup_tables.py (Smoke extraction tables)       │  │
│  │ • ventilation_db.py(ASHRAE/TCVN ventilation data) │  │
│  └──────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
          │
┌─────────▼──────────────────────────────────────────────────┐
│          python-hvac LIBRARY (External Engine)             │
│  • HumidAir    - Tính chất khí ẩm (CoolProp backend)      │
│  • Duct        - Ống gió cơ bản (friction, velocity)      │
│  • DuctNetwork - Mạng lưới ống gió phức tạp              │
│  • Circular    - Tiết diện tròn                          │
│  • Rectangular - Tiết diện chữ nhật                      │
│  • Quantity    - Unit management (Pint)                   │
│  • Fluid       - Air properties                           │
└─────────────────────────────────────────────────────────────┘
```

---

## 📐 MODULE 1: Tính toán kích thước ống gió

### 📄 File liên quan
- **core/solver.py** — Chứa `DuctSolver` class
- **core/network_builder.py** — Xây dựng mạng lưới từ dữ liệu đầu vào
- **core/size_suggester.py** — Gợi ý kích thước thông minh

### 🎯 Chức năng chính

#### 1.1 Phương pháp tính toán: **Equal Friction Method**
- **Nguyên lý:** Tất cả các đoạn ống trong hệ thống có cùng mức **friction loss** (Pa/m)
- **Mục tiêu:** Tìm kích thước ống sao cho friction ≈ target value (mặc định **0.8 Pa/m**)
- **Công thức cơ bản:**
  ```
  f (Pa/m) = ΔP / L = (λ × ρ × v²) / (2 × Dh)
  
  Trong đó:
  - λ: Darcy friction factor (tính từ Colebrook-White equation)
  - ρ: Mật độ không khí (kg/m³)
  - v: Vận tốc không khí (m/s)
  - Dh: Đường kính tương đương (m)
  ```

#### 1.2 Các biến quan trọng trong `DuctSolver`

**Constructor:**
```python
class DuctSolver:
    def __init__(self, temp_c=20, pressure_pa=101325):
        self.fluid = Air(T=Q_(temp_c, 'degC'), P=Q_(pressure_pa, 'Pa'))
```
- **temp_c**: Nhiệt độ không khí tính toán (°C), mặc định 20°C
- **pressure_pa**: Áp suất khí quyển (Pa), mặc định 101325 Pa (1 atm)
- **self.fluid**: Object HumidAir từ python-hvac

**Method: `size_rectangular()`**
```python
def size_rectangular(self, flow_l_s, target_friction_pa_m, 
                     width_mm=None, height_mm=None, 
                     material="galvanized_steel"):
```
**Biến đầu vào:**
| Biến | Kiểu | Giá trị | Mô tả |
|------|------|--------|-------|
| `flow_l_s` | float | - | Lưu lượng gió (L/s) |
| `target_friction_pa_m` | float | 0.8 | Mục tiêu friction loss (Pa/m) |
| `width_mm` | float | 300 | Chiều rộng ống (mm), nếu fixed |
| `height_mm` | float | - | Chiều cao ống (mm), tính từ width |
| `material` | str | "galvanized_steel" | Loại vật liệu ống |

**Biến đầu ra (dict):**
```python
{
    'width_mm': float,           # Chiều rộng (mm)
    'height_mm': float,          # Chiều cao (mm)
    'velocity_m_s': float,       # Vận tốc không khí (m/s)
    'friction_pa_m': float,      # Friction loss thực tế (Pa/m)
    'equiv_diameter_mm': float   # Đường kính tương đương (mm)
}
```

**Thuật toán:**
```
1. Cố định width (nếu có), hoặc mặc định width=300mm
2. Loop height từ 100mm đến 2000mm (step 50mm):
   a. Tạo Duct object với kích thước thử
   b. Tính friction loss thực tế
   c. Tính độ lệch: diff = |friction_actual - target|
   d. Lưu height có diff nhỏ nhất
3. Trả về kích thước tối ưu
```

**Method: `size_circular()`**
```python
def size_circular(self, flow_l_s, target_friction_pa_m, 
                  material="galvanized_steel"):
```
- Tương tự `size_rectangular()` nhưng scan diameter từ 50-2000mm
- Trả về dict với khóa `'diameter_mm'` thay vì width/height

#### 1.3 Network Builder - `NetworkBuilder` class

**File:** core/network_builder.py

**Constructor:**
```python
def __init__(self, temp_c=20):
    self.temp_c = temp_c
    self.network = DuctNetwork.create(ID="DuctSystem")
```

**Method: `from_data()`**
```python
def from_data(self, segments_data, fittings_data=None, 
              target_friction=0.8):
```

**Đầu vào - segments_data (list of dict):**
```python
[
    {
        'segment_id': 'S1',           # ID đoạn ống
        'flow_l_s': 500,              # Lưu lượng (L/s)
        'length_m': 5.0,              # Chiều dài ống (m)
        'shape': 'rectangular',       # 'rectangular' hoặc 'circular'
        'material': 'galvanized_steel', # Loại vật liệu
        'width_mm': 400,              # (rect only) chiều rộng
        'height_mm': None             # (rect only) tính toán
    }
]
```

**Đầu vào - fittings_data (list of dict):**
```python
[
    {
        'segment_id': 'S1',        # Đoạn ống có fitting
        'fitting_type': 'elbow_90', # Loại fitting
        'quantity': 2,              # Số lượng
        'zeta_override': None       # Ghi đè zeta nếu cần
    }
]
```

**Xử lý:**
```
Cho mỗi segment:
1. Lấy roughness từ material → get_material_roughness()
2. Tính kích thước ống:
   - Nếu rectangular: tìm height, fix width
   - Nếu circular: tìm diameter
3. Tính tổng zeta từ fittings:
   total_zeta = sum(zeta_fitting × quantity)
4. Tạo Duct object với:
   - length, cross_section, fluid
   - minor_loss_zeta = total_zeta
5. Thêm vào network
6. Trả về danh sách kết quả (pressure drop, velocity, size)
```

#### 1.4 Size Suggester - `suggest_round()` & `suggest_rectangular()`

**File:** core/size_suggester.py

**Các hằng số:**
```python
ROUND_SIZES_MM = [100, 125, 150, 160, ..., 1000]
RECT_DIMS_MM = [100, 150, 200, ..., 1200]
MAX_ASPECT_RATIO = 4.0  # Tỷ lệ chiều dài/chiều rộng
MAX_CANDIDATES = 15     # Số kích thước gợi ý tối đa
```

**Method: `suggest_round()`**
```python
def suggest_round(flow_ls: float, target_pa_m: float, 
                  material: str = "galvanized_steel", 
                  max_results: int = MAX_CANDIDATES):
```

**Logic:**
```
1. Scan tất cả ROUND_SIZES_MM
2. Tính friction cho mỗi size
3. Sắp xếp theo |friction_actual - target|
4. Trả về top 15 candidates
5. Mỗi candidate có:
   - diameter_mm
   - velocity_m_s
   - friction_pa_m
   - label
```

**Dataclass: `SizeCandidate`**
```python
@dataclass
class SizeCandidate:
    shape: str                  # "round" | "rect"
    diameter_mm: int | None     # Ø (round)
    width_mm: int | None        # W (rect)
    height_mm: int | None       # H (rect)
    velocity_m_s: float         # v (m/s)
    friction_pa_m: float        # f (Pa/m)
    equiv_diameter_mm: float    # De (mm)
    aspect_ratio: float | None  # H/W (rect)
    delta_pa_m: float           # |f - target|
```

---

## 🌀 MODULE 2: Tính toán miệng gió (Air Terminal Sizing)

### 📄 File liên quan
- **core/terminal_sizing.py** — Chứa `TerminalSizer` class
- **data/grille_db.json** — Database miệng gió chuẩn

### 🎯 Chức năng chính

#### 2.1 Các biến quan trọng

**Grille Database Structure** (from db_manager.py):
```python
DEFAULT_GRILLES = {
    "Diffuser Rectangular": {
        "offset_mm": 150,              # Khoảng cách miệng từ trần
        "free_area_percent": 70,       # % diện tích thông
        "v_face_min": 1.5,             # Vận tốc cổ tối thiểu (m/s)
        "v_face_max": 2.5,             # Vận tốc cổ tối đa (m/s)
        "application": "Cấp lạnh",
        "description": "Miệng gió khuếch tán"
    },
    "Single blade grille": {
        "offset_mm": 50,
        "free_area_percent": 75,
        "v_face_min": 1.0,
        "v_face_max": 2.5,
        "application": "Hồi gió lạnh / Thải gió"
    },
    "Louver": {
        "offset_mm": 50,
        "free_area_percent": 50,
        "v_face_min": 0.5,
        "v_face_max": 2.5,
        "application": "Thải gió ra ngoài"
    },
    "Linear Slot": {
        "offset_mm": 40,
        "free_area_percent": 38,
        "v_face_min": 1.5,
        "v_face_max": 2.0,
        "application": "Cấp/hồi gió lạnh"
    }
}
```

#### 2.2 Method: `calculate_face_velocity()`

```python
@staticmethod
def calculate_face_velocity(airflow_l_s, neck_width_mm, 
                           neck_height_mm, free_area_percent):
```

**Công thức:**
```
Vận tốc cổ (m/s) = Lưu lượng (m³/s) / Diện tích thông (m²)

Cụ thể:
neck_area_m2 = (neck_width_mm / 1000) × (neck_height_mm / 1000)
eff_free_area_m2 = neck_area_m2 × (free_area_percent / 100)
airflow_m3_s = airflow_l_s / 1000
v_face = airflow_m3_s / eff_free_area_m2
```

**Biến đầu vào:**
| Biến | Kiểu | Mô tả |
|------|------|-------|
| `airflow_l_s` | float | Lưu lượng gió (L/s) |
| `neck_width_mm` | float | Chiều rộng cổ miệng (mm) |
| `neck_height_mm` | float | Chiều cao cổ miệng (mm) |
| `free_area_percent` | float | Phần trăm diện tích thông (%) |

**Biến đầu ra:** float (vận tốc cổ, m/s)

#### 2.3 Method: `evaluate_grille()`

```python
@staticmethod
def evaluate_grille(face_velocity_m_s, v_max):
    """Returns (status, recommendation_message)"""
```

**Logic:**
```
- Nếu v_face ≤ v_max: status="success" (im lặng)
- Nếu v_face > v_max: status="warning" (ồn)
```

#### 2.4 Method: `calc_flex_duct_diameter()`

**Công thức tính Ø ống mềm:**
```python
def calc_flex_duct_diameter(q_m3h: float, v_flex_ms: float = 4.0) -> int:
    q_m3s = q_m3h / 3600.0
    area = q_m3s / v_flex_ms
    d_mm = sqrt(4 * area / π) * 1000
    # Round up to standard size
    std_sizes = [100, 125, 150, 160, 200, 250, 315]
    return next((s for s in std_sizes if s >= d_mm), max_size)
```

**Biến:**
| Biến | Giá trị | Mô tả |
|------|--------|-------|
| `q_m3h` | - | Lưu lượng (m³/h) |
| `v_flex_ms` | 4.0 | Vận tốc ống mềm (m/s) |

#### 2.5 Flex Duct Standards

```python
FLEX_DUCT_STANDARDS = [
    {"max_ls": 12,   "dia": 100,  "l_max": 1.0},  # Ø100 max 12 L/s, 1m
    {"max_ls": 36,   "dia": 150,  "l_max": 1.5},  # Ø150 max 36 L/s, 1.5m
    {"max_ls": 79,   "dia": 200,  "l_max": 2.0},  # Ø200 max 79 L/s, 2m
    {"max_ls": 144,  "dia": 250,  "l_max": 3.0},  # Ø250 max 144 L/s, 3m
    {"max_ls": 235,  "dia": 300,  "l_max": 3.0},  # Ø300 max 235 L/s, 3m
    {"max_ls": 355,  "dia": 350,  "l_max": 3.0},  # Ø350 max 355 L/s, 3m
    {"max_ls": 510,  "dia": 400,  "l_max": 4.0},  # Ø400 max 510 L/s, 4m
]
```

---

## 🍃 MODULE 3: Tính toán thông gió (Ventilation Calculation)

### 📄 File liên quan
- **core/ventilation_calc.py** — Chứa các hàm tính thông gió
- **core/ventilation_db.py** — Database tiêu chuẩn ASHRAE/TCVN

### 🎯 Chức năng chính

#### 3.1 Các hằng số chuyển đổi

```python
LS_TO_M3H = 3.6  # 1 L/s = 3.6 m³/h

def ls_to_m3h(value_ls: float) -> float:
    return float(value_ls) * LS_TO_M3H

def m3h_to_ls(value_m3h: float) -> float:
    return float(value_m3h) / LS_TO_M3H
```

#### 3.2 Method: `calc_vbz()` - Breathing Zone Outdoor Airflow

**Tiêu chuẩn:** ASHRAE 62.1

```python
def calc_vbz(room_type: str, area_m2: float, people: Optional[float] = None) -> float:
```

**Công thức:**
```
Vbz (L/s) = Rp × Pz + Ra × Az

Trong đó:
- Rp: Lưu lượng gió per capita (L/s/person)
- Pz: Số lượng người (người)
- Ra: Lưu lượng gió per area (L/s/m²)
- Az: Diện tích phòng (m²)
```

**Database structure** (ventilation_db.py):
```python
FRESH_AIR_DB = {
    "office": {
        "rp": 0.0027,      # L/s per person (10.2 CFM/person)
        "ra": 0.0003,      # L/s per m² (1.07 CFM/ft²)
        "density": 0.05    # Person per m²
    },
    "bedroom": {
        "rp": 0.0027,
        "ra": 0.0003,
        "density": 0.02
    },
    "conference_room": {
        "rp": 0.0038,      # 14.1 CFM/person
        "ra": 0.0008,      # 3 CFM/ft²
        "density": 0.05
    },
    # ... thêm các loại phòng khác
}
```

#### 3.3 Method: `calc_voz()` - Zone Outdoor Airflow

```python
def calc_voz(vbz_ls: float, ez: float = 1.0) -> float:
```

**Công thức:**
```
Voz (L/s) = Vbz / Ez

Trong đó:
- Ez: Zone air distribution effectiveness (0.8-1.0)
  - Ez=0.8: Poor distribution (back corner)
  - Ez=1.0: Perfect distribution
```

#### 3.4 Method: `calc_vot_multizone_recirculating()`

**Cho hệ thống quạn chuyên dùng (VAV):**

```python
def calc_vot_multizone_recirculating(
    zones: Iterable[dict],
    system_population_ps: Optional[float] = None,
    ev: float = 1.0,
) -> dict:
```

**Công thức:**
```
D = Ps / sum(Pz)        # Fraction of people in zones served
Vou = D × sum(Rp×Pz) + sum(Ra×Az)   # Outdoor air intake needed
Vot = Vou / Ev          # Total intake (with system effectiveness)

Nếu chưa định Ps, mặc định Ps = sum(Pz)
```

**Biến đầu vào:**
| Biến | Mô tả |
|------|-------|
| `zones` | List of dict với room_type, area_m2, people |
| `system_population_ps` | Tổng số người phục vụ bởi hệ thống |
| `ev` | System outdoor air intake effectiveness (0.7-1.0) |

**Biến đầu ra (dict):**
```python
{
    "rp_total": float,          # Tổng Rp×Pz
    "ra_total": float,          # Tổng Ra×Az
    "population_served": float, # sum(Pz)
    "d": float,                 # D ratio
    "vou": float,               # Outdoor air intensity
    "vot": float,               # Total intake
    "zones_normalized": list,   # Zones với people đã tính
}
```

---

## 🧊 MODULE 4: Tính toán nước ngưng (Condensate Sizing)

### 📄 File liên quan
- **core/condensate_sizer.py** — Chứa `CondensateSizer` class

### 🎯 Chức năng chính

#### 4.1 Các hằng số

```python
# Bảng dung tích ống thoát nước (L/h) tại độ dốc 1%
DRAIN_PIPE_CAPACITY = {
    21: 34.0,    # Ø21mm → max 34 L/h
    27: 60.0,    # Ø27mm → max 60 L/h
    34: 105.0,   # Ø34mm → max 105 L/h
    42: 205.0,   # Ø42mm → max 205 L/h
    60: 420.0    # Ø60mm → max 420 L/h
}

# Dữ liệu khí hậu TPHCM (Tdb, RH) theo tháng
HCMC_CLIMATE = {
    1: {"Tdb": 26.0, "RH": 70.0},
    2: {"Tdb": 27.0, "RH": 68.0},
    # ... 12 tháng
    12: {"Tdb": 26.0, "RH": 75.0}
}
```

#### 4.2 Method: `calculate_by_hp()`

**Quy tắc thực nghiệm (Rule of Thumb):**

```python
def calculate_by_hp(kw_cooling, count=1, is_inverter=True):
```

**Công thức:**
```
1 HP ≈ 2.8 kW (Inverter) hoặc 2.5 kW (Non-Inverter)
1 HP → ~5 L/h nước ngưng

Qc (L/h) = HP × 5
Nếu Inverter: Qc × 0.85 (hệ số giảm)

Ví dụ:
- 1.5 HP Inverter → (1.5 × 5) × 0.85 = 6.375 L/h
- 2.5 kW Non-Inv → (2.5/2.5 × 5) = 5.0 L/h
```

**Biến đầu vào:**
| Biến | Kiểu | Mô tả |
|------|------|-------|
| `kw_cooling` | float | Công suất lạnh (kW) |
| `count` | int | Số máy |
| `is_inverter` | bool | Máy biến tần? |

#### 4.3 Method: `calculate_psychrometric()`

**Tính nước ngưng từ trạng thái khí ẩm (chính xác hơn):**

```python
def calculate_psychrometric(airflow_m3_h, t_in, rh_in, 
                           t_out=14.0, rh_out=95.0):
```

**Công thức:**
```
Gnn (kg/h) = 3600 × ṁ × ρ × (W1 - W2)

Trong đó:
- ṁ: Lưu lượng không khí (m³/s)
- ρ: Mật độ không khí (kg/m³)
- W: Humidity ratio (kg nước/kg khô khí)
- W1: Tại điều kiện đầu vào
- W2: Tại điều kiện đầu ra (chủ yếu là khi qua dàn lạnh)

Công suất lạnh:
Q (kW) = ṁ × ρ × (h1 - h2) / 1000
```

**Biến đầu vào:**
| Biến | Giá trị mặc định | Mô tả |
|------|-----------------|-------|
| `airflow_m3_h` | - | Lưu lượng (m³/h) |
| `t_in` | - | Nhiệt độ đầu vào (°C) |
| `rh_in` | - | Độ ẩm tương đối đầu vào (%) |
| `t_out` | 14.0 | Nhiệt độ tại dàn lạnh (°C) |
| `rh_out` | 95.0 | Độ ẩm tại dàn lạnh (%) |

#### 4.4 Method: `get_pipe_size()`

```python
def get_pipe_size(flow_l_h, safety_factor=0.8):
```

**Logic:**
```
1. Tính usable_flow = flow_l_h / safety_factor (hệ số an toàn 0.8)
2. Loop qua DRAIN_PIPE_CAPACITY, tìm size nhỏ nhất có capacity ≥ usable_flow
3. Trả về diameter (mm)

Ví dụ: flow=50 L/h → usable_flow=62.5 L/h
- Ø21 (34 L/h): không đủ
- Ø27 (60 L/h): không đủ
- Ø34 (105 L/h): đủ → chọn Ø34
```

---

## 🔄 MODULE 5: Công cụ đổi đơn vị (Unit Converter)

### 📄 File liên quan
- **ui/page_converter.py** — Giao diện converter
- **core/fitting_db.py** — Hàm `convert_flow()`

### 🎯 Chức năng chính

#### 5.1 Lưu lượng gió (Airflow)

**Công thức chuyển đổi:**
```
1 L/s = 3.6 m³/h
1 L/s = 60 m³/min ÷ 1000 = 0.06 m³/min

Ví dụ:
- 100 L/s = 360 m³/h = 6 m³/min
- 200 m³/h = 55.56 L/s = 3.33 m³/min
```

#### 5.2 Công suất lạnh (Cooling Power)

**Máy thường (Non-Inverter):**
```
1 HP ≈ 9000 BTU/h ≈ 2.5 kW lạnh
Công suất điện ≈ 0.75 kW
```

**Máy biến tần (Inverter):**
```
1 HP ≈ 9700 BTU/h ≈ 2.8 kW lạnh
Công suất điện ≈ 0.75 kW
```

**Ton (Refrigeration Ton):**
```
1 Ton = 12000 BTU/h = 3.52 kW
```

#### 5.3 Áp suất (Pressure)

**Công thức chuyển đổi:**
```
1 Pa = 1 N/m² = 0.01 mbar
1 kPa = 1000 Pa = 10.2 mH₂O = 0.01 Bar
1 Bar = 100 kPa = 100,000 Pa = 10.2 mH₂O
1 mH₂O = 9.81 kPa ≈ 0.001 Bar
1 kgf/cm² = 1.02 Bar = 98,000 Pa
```

**Bảng nhanh:**
| Pa | kPa | Bar | mH₂O | PSI |
|----|----|-----|------|-----|
| 101,325 | 101.3 | 1.01 | 10.33 | 14.7 |
| 1,000 | 1.0 | 0.01 | 0.102 | 0.145 |
| 9,810 | 9.81 | 0.098 | 1.0 | 0.142 |

#### 5.4 Vận tốc (Velocity)

```
1 m/s = 196.85 FPM (feet per minute)
1 FPM = 0.00508 m/s
```

**Ví dụ:**
```
- 3 m/s = 590.55 FPM
- 500 FPM = 2.54 m/s
```

---

## 🌫️ MODULE 6: Hút khói hành lang (Smoke Corridor Extraction)

### 📄 File liên quan
- **core/smoke_corridor.py** — Chứa `SmokeCorridorResult` & `calculate_smoke_corridor()`
- **data/lookup_tables.py** — Bảng tra cứu N value

### 🎯 Chức năng chính

#### 6.1 Tiêu chuẩn áp dụng

**Tiêu chuẩn Việt Nam:** TCVN 5687:2024  
**Tiêu chuẩn quốc tế:** EN 12101-6, NFPA 92A

#### 6.2 Các hằng số

```python
RHO_SMOKE = 0.6   # Mật độ khí khói (kg/m³)
RHO_AIR = 1.2     # Mật độ không khí thường (kg/m³)
FAN_MARGIN = 1.1  # Hệ số dự trữ quạn (10%)
MAKEUP_RATIO = 0.9 # Tỷ lệ gió cấp/thải

# Bảng tra N theo chiều rộng hành lang B và loại tòa nhà
SMOKE_CORRIDOR_N_TABLE = {
    "B_points": [0.6, 0.9, 1.2, 1.8, 2.4],
    "n_nha_o": [1.00, 0.82, 0.70, 0.51, 0.41],      # Nhà ở
    "n_cong_co": [1.05, 0.91, 0.80, 0.62, 0.50],   # Nhà công cộng
}
```

#### 6.3 Method: `calculate_smoke_corridor()`

```python
def calculate_smoke_corridor(building_type, B, H_input, Kd=1.0, 
                            Av=0.315, delta_p_valve=200.0, n_closed=0):
```

**Tham số nhập:**
| Tham số | Kiểu | Mô tả |
|--------|------|-------|
| `building_type` | str | "Nhà ở" hoặc "Nhà công cộng" |
| `B` | float | Chiều rộng hành lang (m) |
| `H_input` | float | Chiều cao hành lang (m), range 2.0-2.5m |
| `Kd` | float | Hệ số hiệu chỉnh (mặc định 1.0) |
| `Av` | float | Diện tích lỗ thông gió (m²), mặc định 0.315 |
| `delta_p_valve` | float | Áp suất van (Pa), mặc định 200 Pa |
| `n_closed` | int | Số cửa đóng (được tính khí nước) |

**Công thức tính lưu lượng khói:**

```
Nhà ở:
G1 (kg/h) = 3420 × B × n × H^1.5

Nhà công cộng:
G1 (kg/h) = 4300 × B × n × H^1.5 × Kd

Trong đó:
- n: Hệ số từ bảng tra (phụ thuộc B)
- H: Chiều cao, được clamp 2.0-2.5m
```

**Lưu lượng từ lỗ thoát khí (van):**
```
Gv (kg/h) = 40.3 × (Av × ΔP_valve)^1.5
```

**Tổng lưu lượng cần thải:**
```
Q_duct (m³/h) = 0.1 × Q1  (gió ở ống dẫn khói)
Q_total (m³/h) = Q1 + Gv_m3 + Q_duct
Q_fan (m³/h) = Q_total × FAN_MARGIN × 1.1
Q_makeup (m³/h) = Q_fan × MAKEUP_RATIO
```

**Biến đầu ra (SmokeCorridorResult):**
```python
@dataclass
class SmokeCorridorResult:
    building_type: str          # Loại tòa nhà
    B: float                    # Chiều rộng (m)
    H_input: float              # Chiều cao nhập vào
    H_used: float               # Chiều cao sử dụng (đã clamp)
    n: float                    # N value từ bảng
    Kd: float                   # Hệ số Kd
    G1_kgh: float               # Lưu lượng khói (kg/h)
    Q1_m3h: float               # Lưu lượng khói (m³/h)
    G_valve_kgh: float          # Lưu lượng từ van (kg/h)
    G_valve_m3h: float          # Lưu lượng từ van (m³/h)
    G_duct_m3h: float           # Lưu lượng ở ống dẫn (m³/h)
    Q_total_m3h: float          # Tổng (m³/h)
    Q_fan_m3h: float            # Quạn (m³/h)
    Q_makeup_m3h: float         # Gió cấp (m³/h)
    h_was_clamped: bool         # Chiều cao đã được clamp?
```

---

## 🔐 MODULE 7: Tạo áp chống khói (Pressurization System)

### 📄 File liên quan
- **core/pressurization.py** — Chứa `PressurizationResult` & `calculate_pressurization()`
- **data/lookup_tables.py** — PRESSURIZATION_SUBTYPES

### 🎯 Chức năng chính

#### 7.1 Các hằng số

```python
DISCHARGE_COEFF = 0.83      # Hệ số xả
DOOR_VELOCITY = 1.3         # Vận tốc không khí qua cửa (m/s)
FAN_MARGIN = 1.1            # Hệ số dự trữ quạn (10%)

# Loại cửa và diện tích thông gió (m²)
DOOR_LEAK_AREA = {
    "vao_don": 0.010,       # Cửa đơn vào (0.01 m²)
    "ra_don": 0.020,        # Cửa đơn ra (0.02 m²)
    "doi": 0.030,           # Cửa hai chiều (0.03 m²)
    "thang_may": 0.030      # Cửa thang máy (0.03 m²)
}

# Các kiểu buồng áp
PRESSURIZATION_SUBTYPES = {
    "A. Buồng thang N2": {
        "n_open": 3,
        "delta_p": 50.0,
        "note": "3 cửa mở"
    },
    "B. Phòng đệm thang bộ": {
        "n_open": 1,
        "delta_p": 25.0,
        "note": "1 cửa mở"
    },
    # ... thêm các loại khác
}
```

#### 7.2 Method: `calculate_pressurization()`

```python
def calculate_pressurization(subtype, W_m, H_m, door_groups, 
                            delta_p=None, n_open=None,
                            n_floors_or_grilles=1, F_dc=45.0,
                            handle_distance_from_hinge_m=0.1):
```

**Tham số nhập:**
| Tham số | Mô tả |
|--------|-------|
| `subtype` | Loại buồng áp (A/B/C/D/E) |
| `W_m` | Chiều rộng cửa (m) |
| `H_m` | Chiều cao cửa (m) |
| `door_groups` | Danh sách cửa với loại & số lượng |
| `delta_p` | Áp suất duy trì (Pa), mặc định từ bảng |
| `n_open` | Số cửa mở, mặc định từ bảng |
| `n_floors_or_grilles` | Số tầng / miệng gió |
| `F_dc` | Lực đóng cửa tối đa (N), mặc định 45 N |
| `handle_distance_from_hinge_m` | Khoảng cách từ tay nắm đến bản lề (m) |

**Công thức tính lưu lượng:**

```
1. Lưu lượng qua lỗ thông gió (cửa đóng):
   Q1 (m³/s) = Cd × AE × √(ΔP)
   
   Trong đó:
   - Cd: Discharge coefficient (0.83)
   - AE: Tổng diện tích lỗ (m²)
   - ΔP: Áp suất (Pa)

2. Lưu lượng qua cửa mở:
   Q2 (m³/s) = n_open × A_door × v_door

3. Tổng lưu lượng:
   Q_total = Q1 + Q2
   Q_fan = Q_total × 1.1 (dự trữ 10%)

4. Lưu lượng PRD (Pressure Relief Damper):
   Q_prd = Q_total - Q1
   A_prd = Q_prd / (Cd × √ΔP)
```

**Lực đóng cửa:**
```
F (N) = F_dc + (ΔP × A_door × W_m) / (2 × (W_m - dd))

Tiêu chí:
- XANH: F ≤ 80 N (dễ mở)
- VÀNG: 80 < F ≤ 100 N (chấp nhận được)
- ĐỎ: F > 100 N (khó mở, cần PRD hoặc VFD)
```

**Biến đầu ra:**
```python
@dataclass
class PressurizationResult:
    subtype: str               # Loại buồng
    W_m: float                 # Chiều rộng cửa (m)
    H_m: float                 # Chiều cao cửa (m)
    perimeter_m: float         # Chu vi cửa (m)
    A_door_m2: float           # Diện tích cửa (m²)
    delta_p: float             # Áp suất duy trì (Pa)
    n_open: int                # Số cửa mở
    aleak_by_type: dict        # Diện tích lỗ theo loại
    AE_total_m2: float         # Tổng diện tích lỗ (m²)
    Q1_m3s: float              # Lưu lượng qua lỗ (m³/s)
    Q2_m3s: float              # Lưu lượng qua cửa mở (m³/s)
    Q_total_m3s: float         # Tổng (m³/s)
    Q_total_m3h: float         # Tổng (m³/h)
    Q_fan_m3h: float           # Quạn (m³/h)
    Q_prd_m3s: float           # Lưu lượng PRD (m³/s)
    A_prd_m2: float            # Diện tích PRD (m²)
    prd_square_size_mm: float  # Kích thước PRD vuông (mm)
    q_per_grille_m3h: float    # Lưu lượng per floor/grille
    door_force_N: float        # Lực đóng cửa (N)
    door_force_status: str     # "XANH" / "VÀNG" / "ĐỎ"
```

---

## 🆘 MODULE 8: Hút khói phòng (Smoke Room Extraction)

### 📄 File liên quan
- **core/smoke_room.py** — Chứa `SmokeRoomResult` & `calculate_smoke_room()`

### 🎯 Chức năng chính

#### 8.1 Các hằng số

```python
RHO_ROOM_SMOKE = 0.612  # Mật độ khí khói trong phòng (kg/m³)
FAN_MARGIN = 1.1        # Hệ số dự trữ quạn (10%)
MAKEUP_RATIO = 0.9      # Tỷ lệ gió cấp/thải
```

#### 8.2 Method: `calculate_smoke_room()`

```python
def calculate_smoke_room(A, has_sprinkler, y=2.5, Ks=1.0):
```

**Tham số nhập:**
| Tham số | Kiểu | Mô tả |
|--------|------|-------|
| `A` | float | Diện tích sàn phòng (m²) |
| `has_sprinkler` | bool | Có sprinkler (phun nước) không? |
| `y` | float | Chiều cao từ sàn đến trần (m) |
| `Ks` | float | Hệ số hiệu chỉnh (mặc định 1.0) |

**Công thức tính lưu lượng khói:**

```
1. Nếu có sprinkler:
   Pf = 12.0 Pa (áp suất cùng)
   
2. Nếu không có sprinkler:
   Pf_calc = 0.38 × √A
   Pf = clamp(Pf_calc, 4, 12) Pa
   
   - Nếu A=10m²: Pf=0.38×√10=1.2 Pa → clamp → 4 Pa
   - Nếu A=100m²: Pf=0.38×√100=3.8 Pa → clamp → 4 Pa
   - Nếu A=400m²: Pf=0.38×√400=7.6 Pa → OK
   - Nếu A=900m²: Pf=0.38×√900=11.4 Pa → OK
   - Nếu A=1000m²: Pf=0.38×√1000=12 Pa → clamp → 12 Pa

3. Lưu lượng khói:
   G (kg/h) = 678.8 × Pf × y^1.5 × Ks
   Q (m³/h) = G / ρ_room_smoke

4. Lưu lượng ở ống dẫn:
   Q_duct = 0.1 × Q
   
5. Tổng lưu lượng:
   Q_total = Q + Q_duct
   Q_fan = Q_total × 1.1
   Q_makeup = Q_fan × 0.9
```

**Cảnh báo:**
- Nếu y > 4m: Cảnh báo (chiều cao lớn)
- Nếu Pf_calc > 12: Cảnh báo (diện tích lớn, Pf bị clamp)

**Biến đầu ra:**
```python
@dataclass
class SmokeRoomResult:
    A: float | None             # Diện tích (m²)
    has_sprinkler: bool         # Có sprinkler?
    Pf_calc: float | None       # Áp suất tính (Pa)
    Pf_used: float              # Áp suất sử dụng (Pa)
    y: float                    # Chiều cao (m)
    Ks: float                   # Hệ số Ks
    G_kgh: float                # Lưu lượng khói (kg/h)
    Q_room_m3h: float           # Lưu lượng phòng (m³/h)
    G_duct_m3h: float           # Lưu lượng ống (m³/h)
    Q_total_m3h: float          # Tổng (m³/h)
    Q_fan_m3h: float            # Quạn (m³/h)
    Q_makeup_m3h: float         # Gió cấp (m³/h)
    requires_H5_warning: bool   # Có cảnh báo y>4 hay Pf>12?
```

---

## 🚗 MODULE 9: Thông gió hầm xe (Car Park Ventilation)

### 📄 File liên quan
- **core/car_park.py** — Chứa `CarParkResult` & `calculate_car_park()`

### 🎯 Chức năng chính

#### 9.1 Các hằng số

```python
ZONE_LIMIT_M2 = 3000.0      # Giới hạn diện tích một zone (m²)
CO_SENSOR_RADIUS_M = 14.0   # Bán kính ảnh hưởng cảm biến (m)
```

#### 9.2 Tiêu chuẩn

**Việt Nam:** TCVN 5687:2024  
**Quốc tế:** EN 13779, ASHRAE 62.1

#### 9.3 Method: `adjusted_ach()`

```python
def adjusted_ach(base, H_m):
    """Điều chỉnh ACH (Air Changes per Hour) theo chiều cao"""
    return base * (H_m / 2.5) if H_m > 2.5 else base
```

**Ví dụ:**
- H=2.5m, base=6 ACH → 6 ACH
- H=3.0m, base=6 ACH → 6 × (3.0/2.5) = 7.2 ACH
- H=5.0m, base=6 ACH → 6 × (5.0/2.5) = 12 ACH

#### 9.4 Method: `calculate_car_park()`

```python
def calculate_car_park(zones, opening_height_m, opening_area_m2, 
                       farthest_distance_m, P1_pa, 
                       fresh_air_ratio=0.9, 
                       ramp_natural_ventilation=False):
```

**Tham số nhập:**
| Tham số | Mô tả |
|--------|-------|
| `zones` | List of dict: {"zone_name", "S_m2", "H_m"} |
| `opening_height_m` | Chiều cao lỗ thông gió (m) |
| `opening_area_m2` | Diện tích lỗ thông gió (m²) |
| `farthest_distance_m` | Khoảng cách xa nhất (m) |
| `P1_pa` | Áp suất hút bản chất (Pa) |
| `fresh_air_ratio` | Tỷ lệ gió tươi/thải (0.75-0.9) |
| `ramp_natural_ventilation` | Ram dốc thông thoáng tự nhiên? |

**Tiêu chí đánh giá:**
```
1. Chiều cao lỗ ≥ 2.2m?  (c1)
2. Diện tích lỗ / Tổng diện tích ≥ 0.2%?  (c2)
3. Khoảng cách ≤ 18m?  (c3)

Nếu tất cả thỏa → "Không cần thông gió sự cố"
Nếu thiếu 1 điều → "Cần thông gió sự cố (6 ACH + 9 ACH)"
```

**Tính toán zone:**
```
Cho mỗi zone:

1. ACH điều chỉnh:
   ACH_6 = adjusted_ach(6, H_m)
   ACH_9 = adjusted_ach(9, H_m)

2. Lưu lượng thải gió:
   Q_6ach = S_m2 × H_m × ACH_6 / 1000 (m³/h)
   Q_9ach = S_m2 × H_m × ACH_9 / m³/h

3. Lưu lượng gió tươi:
   Q_fresh_6 = Q_6ach × fresh_air_ratio
   Q_fresh_9 = Q_9ach × fresh_air_ratio

4. Số cảm biến CO:
   n_co = ceil(S_m2 / (π × 14²))
```

**Số zone tối thiểu:**
```
- Nếu S_total < 4000m²: 1 zone
- Nếu S_total ≥ 4000m²: n_min = ceil(S_total / 3000)

Ví dụ:
- 3000m² → 1 zone
- 6000m² → 2 zones
- 9000m² → 3 zones
```

**Tính áp suất 9 ACH:**
```
P2 (Pa) = P1 × (9/6)² = P1 × 2.25
```

**Biến đầu ra:**
```python
@dataclass
class CarParkResult:
    S_total_m2: float                # Diện tích tổng
    n_zone_min: int                  # Số zone tối thiểu
    emergency_required: bool         # Cần thông gió sự cố?
    classification: str              # Phân loại
    condition_opening_height_ok: bool    # Chiều cao OK?
    condition_opening_area_ok: bool     # Diện tích lỗ OK?
    condition_distance_ok: bool         # Khoảng cách OK?
    zones: list[CarParkZoneResult]   # Chi tiết từng zone
    P1_pa: float                     # Áp suất 6 ACH (Pa)
    P2_pa: float                     # Áp suất 9 ACH (Pa)
    ramp_natural_ventilation: bool   # Thông gió tự nhiên?
    fresh_air_note: str              # Ghi chú gió tươi
```

---

## 🧊 MODULE 10: Tính toán hộp box gió (Plenum Sizing)

### 📄 File liên quan
- **ui/page_duct_plenum.py** — Giao diện tính hộp box

### 🎯 Chức năng chính

#### 10.1 Quy tắc thiết kế

**Hộp gió cấp (Supply Plenum):**
- Ngắn hơn hộp hồi 100-200mm
- Mục đích: Giảm sự mở rộng gió từ quạn

**Hộp gió hồi (Return Plenum):**
- Dài hơn, lớn hơn để hạn chế vận tốc
- Mục đích: Giảm độ ồn

#### 10.2 Bảng chiều dài đề xuất

| Công suất | ≤2.5 HP | 3-6 HP | 6-10 HP | >10 HP |
|-----------|---------|--------|---------|---------|
| **Supply** | 200-300mm | 400-500mm | 600-800mm | 900-1000mm |
| **Return** | 300-400mm | 500-600mm | 700-1000mm | 1000-1200mm |

**Giới hạn tối thiểu:** 250mm (cho cả cấp và hồi)

#### 10.3 Quy tắc chuyển đổi HP ↔ kW

```
Máy thường (Non-Inverter):
1 HP ≈ 2.5 kW

Máy biến tần (Inverter):
1 HP ≈ 2.8 kW
```

---

## 🌡️ MODULE 11: Phân tích khí ẩm (Psychrometric Analysis)

### 📄 File liên quan
- **utils/psychrometric_engine.py** — `PsychrometricInputError`, `create_air_state()`
- **ui/page_psychrometrics.py** — Giao diện vẽ biểu đồ

### 🎯 Chức năng chính

#### 11.1 Các chế độ trạng thái khí ẩm

```python
SUPPORTED_STATE_MODES = {
    "TDB_RH": "Dry Bulb + Relative Humidity",
    "TDB_TWB": "Dry Bulb + Wet Bulb",
    "TDB_TDP": "Dry Bulb + Dew Point",
    "TDB_W": "Dry Bulb + Humidity Ratio",
}
```

#### 11.2 Method: `create_air_state()`

```python
def create_air_state(mode: str, values: Dict[str, float], 
                     pressure_pa: Optional[float] = None) -> HumidAir:
```

**Ví dụ:**
```python
# Mode: TDB + RH
state = create_air_state(
    mode="TDB_RH",
    values={"Tdb": 25.0, "RH": 60.0},
    pressure_pa=101325
)

# Mode: TDB + Wet Bulb
state = create_air_state(
    mode="TDB_TWB",
    values={"Tdb": 30.0, "Twb": 22.0}
)
```

#### 11.3 Thuộc tính HumidAir object

```python
state = HumidAir(Tdb=Q_(25, 'degC'), RH=Q_(60, 'pct'))

# Các thuộc tính quan trọng:
state.Tdb          # Nhiệt độ tính (°C)
state.Twb          # Nhiệt độ tính ướt (°C)
state.Tdp          # Nhiệt độ điểm sương (°C)
state.RH            # Độ ẩm tương đối (%)
state.W             # Humidity ratio (kg nước / kg khô khí)
state.h             # Enthalpy (J/kg)
state.rho           # Mật độ (kg/m³)
state.v             # Specific volume (m³/kg)
state.P             # Áp suất (Pa)
```

#### 11.4 Quá trình hỗn hợp khí (Mixing)

```python
from hvac.air_conditioning.core.process import AdiabaticMixing

# Hỗn hợp không đẳng entropy (no heat loss)
mix = AdiabaticMixing()
mixed_state = mix.mixing(
    outdoor_air,  # HumidAir object
    return_air,   # HumidAir object
    outdoor_fraction=0.3  # 30% outdoor, 70% return
)
```

---

## 🔊 Kiểm tra độ ồn (Noise Checking)

### 📄 File liên quan
- **core/noise_checker.py** — ASHRAE Noise / RC Budget Module

### 🎯 Chức năng chính

#### 1. Vận tốc ống gió tối đa (ASHRAE)

**Bảng DUCT_MAX_VELOCITY:**
```
Theo loại trần (ceiling type):
- Trong gen / Trần thạch cao chìm (in_ceiling_plenum)
- Trần thạch cao ô vuông thả (exposed_ceiling_tile)
- Dưới trần / Không có trần (below_slab_no_ceiling)

Theo tiêu chuẩn độ ồn RC:
- RC 45 (nhà hàng, hành lang): v cao nhất
- RC 35 (văn phòng bình thường): v trung bình
- RC 25 (phòng họp, phòng ngủ): v thấp nhất

Ví dụ - Trong gen (gen):
- RC 45: rect ≤17.8 m/s, round ≤25.4 m/s
- RC 35: rect ≤12.7 m/s, round ≤17.8 m/s
- RC 25: rect ≤8.6 m/s, round ≤12.7 m/s
```

#### 2. Vận tốc miệng gió tối đa (ASHRAE)

**Bảng TERMINAL_MAX_VELOCITY:**
```
Miệng gió cấp (supply):
- RC 45: 3.2 m/s
- RC 35: 2.5 m/s
- RC 25: 1.8 m/s

Miệng gió hồi (return):
- RC 45: 3.8 m/s
- RC 35: 3.0 m/s
- RC 25: 2.2 m/s
```

#### 3. Mục tiêu RC theo công năng phòng

```python
ROOM_TYPES = [
    {"label": "Văn phòng riêng", "rc": 30, "dba": 35},
    {"label": "Phòng họp", "rc": 30, "dba": 35},
    {"label": "Phòng HN truyền hình", "rc": 25, "dba": 30},
    {"label": "Văn phòng mở", "rc": 40, "dba": 45},
    {"label": "Sảnh / Hành lang", "rc": 40, "dba": 45},
    # ... thêm các loại khác
]
```

#### 4. Độ ồn tăng từ nhiều miệng gió

**Bảng MULTI_TERMINAL_PENALTY:**
```
Khi có 1 miệng: +0 dB
Khi có 2 miệng: +3 dB
Khi có 3 miệng: +4.8 dB
...
Khi có 10 miệng: +10 dB
```

---

## 💾 Cơ sở dữ liệu (Database & Lookup Tables)

### 📄 File liên quan
- **data/fitting_smacna.json** — Hệ số zeta SMACNA
- **data/grille_db.json** — Miệng gió chuẩn
- **data/material_roughness.json** — Độ nhám vật liệu
- **data/experience_tables.py** — Bảng tra cứu thực nghiệm
- **core/ventilation_db.py** — ASHRAE/TCVN ventilation standards
- **core/db_manager.py** — Manager tất cả database

### 🎯 Cấu trúc và biến

#### 1. Vật liệu ống (Material Roughness)

```python
DEFAULT_MATERIALS = {
    "Galvanized Steel": {"roughness_mm": 0.15},
    "Stainless Steel": {"roughness_mm": 0.05},
    "Aluminum": {"roughness_mm": 0.04},
    "PVC": {"roughness_mm": 0.007},
    "Fibreglass": {"roughness_mm": 0.10},
}
```

#### 2. Fitting SMACNA (ASHRAE Duct Fitting Database)

**Ví dụ structure:**
```json
{
    "elbow_90": {"zeta": 0.25},
    "elbow_45": {"zeta": 0.10},
    "tee_branch": {"zeta": 1.0},
    "tee_main": {"zeta": 0.0},
    "diffuser": {"zeta": 1.0},
    "reducer": {"zeta": 0.15},
    "damper": {"zeta": 0.5}
}
```

#### 3. Tiêu chuẩn thông gió (ASHRAE 62.1 + TCVN)

```python
FRESH_AIR_DB = {
    "office": {"rp": 0.0027, "ra": 0.0003, "density": 0.05},
    "lobby": {"rp": 0.0019, "ra": 0.0008, "density": 0.05},
    "bathroom": {"rp": 0.0, "ra": 0.01, "density": 0.01},
    # ... thêm các loại
}

EXHAUST_DB = {
    "toilet": {"rp": 0.0, "ra": 0.05},
    "shower": {"rp": 0.0, "ra": 0.1},
    "kitchen": {"rp": 0.0, "ra": 0.15},
}
```

---

## 📊 TÓĐNG ĐÁNH GIÁ HỆ THỐNG

### ✅ Ưu điểm
1. **Kỹ thuật vững chắc**: Sử dụng python-hvac + CoolProp (tiêu chuẩn quốc tế)
2. **Đầy đủ tính năng**: Bao gồm tất cả 10+ mô-đun chính
3. **Tiêu chuẩn hiện đại**: Tuân thủ ASHRAE 62.1, TCVN 5687:2024
4. **Xử lý lỗi tốt**: Validation input, clamp values, warning flags
5. **Cấu trúc modular**: Dễ mở rộng, test riêng lẻ
6. **Giao diện Streamlit**: Deploy local, không cần server

### ⚠️ Lưu ý
1. **Path cứng**: Hardcoded REPO_PATH, cần cấu hình động
2. **Database hạn chế**: Fitting/grille database nhỏ, có thể mở rộng
3. **Không có cơ sở dữ liệu**: Chỉ dùng JSON, không có SQL
4. **Chưa có unit test**: Có conftest.py nhưng test chưa đầy đủ

### 🚀 Khuyến nghị
1. **Mở rộng database** SMACNA fitting + grille standards
2. **Thêm unit test** cho các module tính toán phức tạp
3. **Tối ưu UX** - Thêm tooltip, validation message chi tiết
4. **Export PDF** - Hiện tại chỉ Excel, cần Excel + PDF
5. **Lưu profile** - Cho phép user lưu/tải cấu hình

---

**BÁO CÁO KẾT THÚC**

*Ngày báo cáo: 09/05/2026*  
*Phiên bản app: 2.1 Production*

---
