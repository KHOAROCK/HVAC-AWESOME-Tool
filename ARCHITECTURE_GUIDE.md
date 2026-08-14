# 🏗️ HVAC DUCT CALCULATOR - ARCHITECTURE & INTEGRATION GUIDE
**Tài liệu kiến trúc hệ thống chi tiết**

---

## 📋 MỤC LỤC
1. [Tổng quan kiến trúc](#tổng-quan-kiến-trúc)
2. [Các tầng (Layers)](#các-tầng-layers)
3. [Module Integration](#module-integration)
4. [Data Flow](#data-flow)
5. [API Reference](#api-reference)
6. [Error Handling](#error-handling)
7. [Database Schema](#database-schema)
8. [Performance Notes](#performance-notes)

---

## 📐 Tổng quan kiến trúc

### Stack Công nghệ
```
┌─────────────────────────────────────────────────────────┐
│ PRESENTATION LAYER (Streamlit)                          │
│ - Dark mode UI, responsive columns                      │
│ - Real-time input validation                            │
│ - Charts: matplotlib, plotly, bokeh                     │
└─────────────────────────────────────────────────────────┘
                           ▲
                           │
┌─────────────────────────────────────────────────────────┐
│ APPLICATION LAYER (core/)                               │
│ - Business logic                                        │
│ - Calculation engines                                   │
│ - Data processing                                       │
└─────────────────────────────────────────────────────────┘
                           ▲
                           │
┌─────────────────────────────────────────────────────────┐
│ DATA LAYER (data/)                                      │
│ - JSON databases                                        │
│ - Lookup tables                                         │
│ - Standards (ASHRAE, TCVN)                             │
└─────────────────────────────────────────────────────────┘
                           ▲
                           │
┌─────────────────────────────────────────────────────────┐
│ EXTERNAL DEPENDENCIES                                   │
│ - python-hvac: DuctNetwork, Duct, Fluid                │
│ - CoolProp: Thermodynamic properties                   │
│ - pint: Unit management                                │
│ - pandas: DataFrame operations                         │
└─────────────────────────────────────────────────────────┘
```

### Principle Design
- **Single Responsibility**: Mỗi module làm 1 việc, làm tốt
- **DRY (Don't Repeat Yourself)**: Reuse logic qua utilities
- **Loose Coupling**: Modules độc lập, không phụ thuộc
- **High Cohesion**: Mã liên quan được gom lại

---

## 🧩 Các tầng (Layers)

### 1️⃣ PRESENTATION LAYER (ui/)

**Trách nhiệm:**
- Nhận input từ user
- Validate input trước gửi backend
- Format output cho hiển thị
- Export results

**Cấu trúc:**
```
ui/
├── page_duct_sizing.py       # Main duct calculation UI
├── page_grille_sizing.py     # Air terminal selection
├── page_duct_plenum.py       # Box sizing UI
├── page_smoke_corridor.py    # Smoke extraction UI
├── page_smoke_room.py        # Room smoke extraction
├── page_smoke_pressurization.py  # Pressurization UI
├── page_car_park.py          # Garage ventilation
├── page_converter.py         # Unit converter
├── page_condensate.py        # Condensate pipe sizing
├── page_ventilation.py       # Fresh air calculation
├── page_psychrometrics.py    # Humidity analysis
├── page_duct_settings.py     # System settings
├── page_tree.py              # Network tree visualization
├── tree_icons.py             # Tree icons & styling
└── components/
    └── size_suggest_panel.py # Reusable component
```

**Key Pattern: Page Function**
```python
def render_duct_sizing():
    # 1. UI Input
    st.header("📐 Duct Sizing")
    flow = st.number_input("Flow (L/s)", value=100)
    material = st.selectbox("Material", ["galvanized_steel", ...])
    
    # 2. Validation
    if flow <= 0:
        st.error("Flow must be positive")
        return
    
    # 3. Call core module
    from core.size_suggester import suggest_round
    candidates = suggest_round(flow, target_pa_m=0.8, material=material)
    
    # 4. Format & Display
    df = pd.DataFrame([c.__dict__ for c in candidates])
    st.dataframe(df)
    
    # 5. Export
    if st.button("Export Excel"):
        from utils.export_manager import ExportManager
        export_mgr = ExportManager(st.session_state)
        export_mgr.save_to_excel(candidates)
```

### 2️⃣ APPLICATION LAYER (core/)

**Trách nhiệm:**
- Pure calculation logic
- No Streamlit imports (testable)
- Return dataclasses/dicts
- Raise exceptions for errors

**Submodules:**

#### A. Primary Calculators
```
solver.py
├── DuctSolver
│   ├── size_rectangular(flow, target_friction, width, height, material)
│   └── size_circular(flow, target_friction, material)
├── Air properties (from python-hvac)
└── Iterative search algorithm

network_builder.py
├── NetworkBuilder
│   ├── from_excel(file_path, target_friction)
│   └── from_data(segments, fittings, target_friction)
├── Build DuctNetwork object
└── Aggregate results

size_suggester.py
├── suggest_round(flow, target, material) → List[SizeCandidate]
├── suggest_rectangular(flow, target, material) → List[SizeCandidate]
├── ROUND_SIZES_MM constant
└── MAX_ASPECT_RATIO = 4.0
```

#### B. Specialized Modules
```
terminal_sizing.py (TerminalSizer)
├── calculate_face_velocity()
├── evaluate_grille()
└── Flex duct standards

ventilation_calc.py
├── calc_vbz()              # Breathing zone
├── calc_voz()              # Zone outdoor air
├── calc_vot_multizone_recirculating()
└── Psychrometric mixing

condensate_sizer.py (CondensateSizer)
├── calculate_by_hp()       # Rule of thumb
├── calculate_psychrometric()  # Accurate
├── get_pipe_size()
└── Climate data (HCMC)

smoke_corridor.py
├── calculate_smoke_corridor()
├── interpolate_n()
└── SmokeCorridorResult

smoke_room.py
├── calculate_smoke_room()
└── SmokeRoomResult

pressurization.py
├── calculate_pressurization()
├── aleak_actual()          # Door leak area
└── PressurizationResult

car_park.py
├── calculate_car_park()
├── adjusted_ach()
└── CarParkResult

noise_checker.py
├── DUCT_MAX_VELOCITY       # ASHRAE tables
├── TERMINAL_MAX_VELOCITY
├── ROOM_TYPES
└── RC-based limits
```

#### C. Database Managers
```
fitting_db.py
├── get_material_roughness(material_key)
├── get_fitting_zeta(fitting_key, override)
├── convert_flow(value, from_unit, to_unit)
└── round_to_even(value, step)

db_manager.py
├── class DBManager
│   ├── @staticmethod get_materials()
│   ├── @staticmethod get_grilles()
│   └── @staticmethod get_fittings()
└── Lazy loading

ventilation_db.py
├── FRESH_AIR_DB (ASHRAE 62.1)
├── EXHAUST_DB
└── Room classification

lookup_tables.py (data/)
├── SMOKE_CORRIDOR_N_TABLE
├── DOOR_LEAK_AREA
└── PRESSURIZATION_SUBTYPES
```

### 3️⃣ DATA LAYER (data/)

**Trách nhiệm:**
- Store constants & lookup tables
- Provide fast access without I/O
- Maintain data accuracy

**Files:**
```
data/
├── fitting_smacna.json       # SMACNA duct fittings
│   {
│     "elbow_90": {"zeta": 0.25},
│     "tee_branch": {"zeta": 1.0},
│     ...
│   }
│
├── grille_db.json            # Standard diffusers/grilles
│   {
│     "Diffuser Rectangular": {
│       "offset_mm": 150,
│       "free_area_percent": 70,
│       "v_face_min": 1.5,
│       "v_face_max": 2.5
│     },
│     ...
│   }
│
├── material_roughness.json   # Duct material properties
│   {
│     "Galvanized Steel": {"roughness_mm": 0.15},
│     "Stainless Steel": {"roughness_mm": 0.05},
│     ...
│   }
│
├── lookup_tables.py          # Python-based lookup
│   - SMOKE_CORRIDOR_N_TABLE
│   - DOOR_LEAK_AREA
│   - PRESSURIZATION_SUBTYPES
│
├── experience_tables.py      # Engineering rules of thumb
│   - Flex duct standards
│   - Box sizing tables
│   - Noise margins
│
└── utils/
    └── [supporting data]
```

### 4️⃣ UTILITY LAYER (utils/)

**Trách nhiệm:**
- Cross-cutting concerns
- Shared utilities
- Export/Import logic

**Modules:**
```
utils/
├── psychrometric_engine.py
│   ├── create_air_state(mode, values)
│   ├── validate_relative_humidity()
│   ├── SUPPORTED_STATE_MODES
│   └── PsychrometricInputError
│
├── psychrometric_chart.py
│   ├── draw_chart(states)
│   ├── plot_processes()
│   └── matplotlib-based rendering
│
├── psychrometric_design.py
│   ├── Design process classes
│   ├── Cooling coil process
│   └── Mixing process
│
├── export_manager.py
│   ├── class ExportManager
│   │   ├── save_to_excel()
│   │   ├── format_dataframe()
│   │   └── add_charts()
│   └── openpyxl integration
│
└── helpers.py
    ├── clamp(value, min, max)
    ├── validate_positive()
    ├── validate_non_negative()
    └── Utility functions
```

### 5️⃣ EXTERNAL LAYER

**python-hvac**
```
Imported from: d:\Repositories\python-hvac

Key classes:
├── Quantity       # Unit wrapper (Pint)
├── Fluid          # Base fluid class
├── HumidAir       # Humid air properties
├── Air            # Dry air
├── Duct           # Single duct segment
│   ├── create()   # Factory method
│   ├── velocity
│   ├── specific_pressure_drop
│   └── cross_section
├── DuctNetwork    # Network solver
│   ├── create()
│   ├── solve()
│   └── critical_path()
├── Circular       # Round cross-section
├── Rectangular    # Rectangular cross-section
└── Fitting        # Fitting object
```

**CoolProp**
```
Implicit dependency (via python-hvac)
Calculates thermodynamic properties
No direct imports in DUCT_CALCULATOR
```

---

## 🔗 Module Integration

### Integration Matrix

```
┌────────────┬──────────────┬───────────────┬──────────────┐
│ Module     │ Imports from │ Called by     │ Returns      │
├────────────┼──────────────┼───────────────┼──────────────┤
│ solver.py  │ python-hvac  │ size_suggester│ Dict         │
│            │ fitting_db   │ network_build │ velocity,    │
│            │              │               │ friction     │
├────────────┼──────────────┼───────────────┼──────────────┤
│ network_   │ solver       │ ui/page_duct_ │ List[Dict]   │
│ builder.py │ fitting_db   │ sizing        │ segment      │
│            │ ventilation_ │               │ results      │
│            │ db           │               │              │
├────────────┼──────────────┼───────────────┼──────────────┤
│ size_      │ solver       │ ui/page_grille│ List[Size    │
│ suggester  │              │ _sizing       │ Candidate]   │
├────────────┼──────────────┼───────────────┼──────────────┤
│ terminal_  │ db_manager   │ ui/page_      │ Dict         │
│ sizing.py  │              │ grille_sizing │ {face_vel,   │
│            │              │               │ status}      │
├────────────┼──────────────┼───────────────┼──────────────┤
│ ventilation│ ventilation_ │ ui/page_      │ Dict/List    │
│ _calc.py   │ db           │ ventilation   │ {Vbz, Voz,   │
│            │              │               │ Vot}         │
├────────────┼──────────────┼───────────────┼──────────────┤
│ condensate │ python-hvac  │ ui/page_      │ Dict/Tuple   │
│ _sizer.py  │ (HumidAir)   │ condensate    │ {flow, pipe} │
├────────────┼──────────────┼───────────────┼──────────────┤
│ smoke_*    │ helpers      │ ui/page_smoke │ Result@class │
│ .py        │ lookup_table │ _*            │ {Q_total,    │
│            │              │               │  Q_fan}      │
├────────────┼──────────────┼───────────────┼──────────────┤
│ psychro_   │ python-hvac  │ ui/page_      │ HumidAir     │
│ engine.py  │              │ psychrometric │ object /     │
│            │              │               │ Process      │
├────────────┼──────────────┼───────────────┼──────────────┤
│ noise_     │ (constants)  │ ui/page_      │ Dict with    │
│ checker.py │              │ duct_sizing   │ ASHRAE data  │
├────────────┼──────────────┼───────────────┼──────────────┤
│ export_    │ openpyxl     │ ui/* (export  │ Excel file   │
│ manager.py │ pandas       │ button)       │ saved to     │
│            │              │               │ disk         │
└────────────┴──────────────┴───────────────┴──────────────┘
```

### Call Chain Examples

**Example 1: Duct Sizing**
```python
# ui/page_duct_sizing.py
flow = st.number_input(...)  # User input: 100 L/s
from core.size_suggester import suggest_round
candidates = suggest_round(flow, 0.8, "galvanized_steel")
  ├─→ core/size_suggester.py
  │   ├─→ DuctSolver(temp=20, pressure=101325)
  │   │   ├─→ Duct.create(length, fluid, cross_section, flow, roughness)
  │   │   │   ├─→ python-hvac Duct
  │   │   │   └─→ CoolProp (implicit)
  │   │   ├─→ duct.velocity.to('m/s')
  │   │   └─→ duct.specific_pressure_drop.to('Pa/m')
  │   └─→ [SizeCandidate(...), ...]
  └─→ Display in streamlit (dataframe, plot)
```

**Example 2: Smoke Corridor**
```python
# ui/page_smoke_corridor.py
building_type = st.selectbox(...)  # "Nhà ở"
B = st.number_input(...)           # 1.2 m
from core.smoke_corridor import calculate_smoke_corridor
result = calculate_smoke_corridor(building_type, B, H_input=2.5)
  ├─→ core/smoke_corridor.py
  │   ├─→ interpolate_n(B, building_type)
  │   │   └─→ data/lookup_tables.py (SMOKE_CORRIDOR_N_TABLE)
  │   ├─→ G1 = 3420 × B × n × H^1.5
  │   ├─→ Q1 = G1 / RHO_SMOKE
  │   ├─→ SmokeCorridorResult(...)
  │   └─→ result
  └─→ st.write(f"Q_fan = {result.Q_fan_m3h} m³/h")
```

---

## 📊 Data Flow

### Overall Flow

```
┌─────────────────────────────────────────────────────────────┐
│ 1. USER INPUT                                               │
│    ┌─────────────────────────────────────────────────────┐  │
│    │ - Flow (L/s, m³/h)                                  │  │
│    │ - Dimensions (mm, m)                                │  │
│    │ - Material type                                     │  │
│    │ - Temperature, Humidity                             │  │
│    │ - Configuration flags                               │  │
│    └─────────────────────────────────────────────────────┘  │
└────────────────────┬────────────────────────────────────────┘
                     │
┌────────────────────▼────────────────────────────────────────┐
│ 2. INPUT VALIDATION                                         │
│    ┌─────────────────────────────────────────────────────┐  │
│    │ - Range check (positive, within limits)             │  │
│    │ - Type validation                                   │  │
│    │ - Dependency check (e.g., width+height)            │  │
│    └─────────────────────────────────────────────────────┘  │
└────────────────────┬────────────────────────────────────────┘
                     │
┌────────────────────▼────────────────────────────────────────┐
│ 3. DATA PREPARATION                                         │
│    ┌─────────────────────────────────────────────────────┐  │
│    │ - Convert units (L/s → m³/s, etc.)                 │  │
│    │ - Lookup constants (roughness, zeta, standards)    │  │
│    │ - Create Quantity objects (pint)                    │  │
│    │ - Build air state (HumidAir if needed)             │  │
│    └─────────────────────────────────────────────────────┘  │
└────────────────────┬────────────────────────────────────────┘
                     │
┌────────────────────▼────────────────────────────────────────┐
│ 4. CALCULATION                                              │
│    ┌─────────────────────────────────────────────────────┐  │
│    │ SELECT ALGORITHM:                                   │  │
│    │ • Duct sizing: Iterative friction matching          │  │
│    │ • Terminal: Face velocity calculation              │  │
│    │ • Ventilation: Sum based on ASHRAE 62.1            │  │
│    │ • Smoke: Empirical formulas (TCVN)                 │  │
│    │ • Condensate: Psychrometric or rule of thumb       │  │
│    │ • Pressurization: Orifice flow equation            │  │
│    └─────────────────────────────────────────────────────┘  │
└────────────────────┬────────────────────────────────────────┘
                     │
┌────────────────────▼────────────────────────────────────────┐
│ 5. RESULT GENERATION                                        │
│    ┌─────────────────────────────────────────────────────┐  │
│    │ - Store in dataclass (type-safe)                    │  │
│    │ - Convert units back to display                     │  │
│    │ - Generate warnings/flags                           │  │
│    └─────────────────────────────────────────────────────┘  │
└────────────────────┬────────────────────────────────────────┘
                     │
┌────────────────────▼────────────────────────────────────────┐
│ 6. OUTPUT FORMATTING                                        │
│    ┌─────────────────────────────────────────────────────┐  │
│    │ - Create pandas DataFrame                            │  │
│    │ - Format numbers (decimals, units)                  │  │
│    │ - Prepare export data                               │  │
│    └─────────────────────────────────────────────────────┘  │
└────────────────────┬────────────────────────────────────────┘
                     │
┌────────────────────▼────────────────────────────────────────┐
│ 7. DISPLAY & EXPORT                                         │
│    ┌─────────────────────────────────────────────────────┐  │
│    │ - Streamlit metrics / tables / charts               │  │
│    │ - Color coding (success/warning/error)              │  │
│    │ - Export to Excel (openpyxl)                        │  │
│    │ - Generate PDF (optional)                           │  │
│    └─────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
```

---

## 🔌 API Reference

### Public API (Exported from core/)

#### `solver.DuctSolver`
```python
class DuctSolver:
    def __init__(self, temp_c: float = 20, pressure_pa: float = 101325)
    def size_rectangular(
        self, 
        flow_l_s: float, 
        target_friction_pa_m: float, 
        width_mm: float | None = None,
        height_mm: float | None = None,
        material: str = "galvanized_steel"
    ) -> dict: ...
    
    def size_circular(
        self, 
        flow_l_s: float, 
        target_friction_pa_m: float,
        material: str = "galvanized_steel"
    ) -> dict: ...
```

#### `size_suggester.suggest_round()`
```python
def suggest_round(
    flow_ls: float,
    target_pa_m: float,
    material: str = "galvanized_steel",
    solver_kwargs: dict | None = None,
    max_results: int = MAX_CANDIDATES
) -> List[SizeCandidate]: ...
```

#### `terminal_sizing.TerminalSizer`
```python
class TerminalSizer:
    @staticmethod
    def calculate_face_velocity(
        airflow_l_s: float,
        neck_width_mm: float,
        neck_height_mm: float,
        free_area_percent: float
    ) -> float: ...
    
    @staticmethod
    def evaluate_grille(
        face_velocity_m_s: float,
        v_max: float
    ) -> tuple[str, str]: ...  # (status, message)
```

#### `ventilation_calc.calc_vbz()`
```python
def calc_vbz(
    room_type: str,
    area_m2: float,
    people: float | None = None
) -> float: ...  # Returns L/s
```

#### `condensate_sizer.CondensateSizer`
```python
class CondensateSizer:
    @staticmethod
    def calculate_by_hp(
        kw_cooling: float,
        count: int = 1,
        is_inverter: bool = True
    ) -> float: ...  # Returns L/h
    
    @staticmethod
    def get_pipe_size(
        flow_l_h: float,
        safety_factor: float = 0.8
    ) -> int: ...  # Returns mm
```

#### `smoke_corridor.calculate_smoke_corridor()`
```python
def calculate_smoke_corridor(
    building_type: str,
    B: float,
    H_input: float,
    Kd: float = 1.0,
    Av: float = 0.315,
    delta_p_valve: float = 200.0,
    n_closed: int = 0
) -> SmokeCorridorResult: ...
```

#### `pressurization.calculate_pressurization()`
```python
def calculate_pressurization(
    subtype: str,
    W_m: float,
    H_m: float,
    door_groups: List[DoorGroup | dict],
    delta_p: float | None = None,
    n_open: int | None = None,
    n_floors_or_grilles: int = 1,
    F_dc: float = 45.0,
    handle_distance_from_hinge_m: float = 0.1
) -> PressurizationResult: ...
```

#### `car_park.calculate_car_park()`
```python
def calculate_car_park(
    zones: List[dict],
    opening_height_m: float,
    opening_area_m2: float,
    farthest_distance_m: float,
    P1_pa: float,
    fresh_air_ratio: float = 0.9,
    ramp_natural_ventilation: bool = False
) -> CarParkResult: ...
```

#### `psychrometric_engine.create_air_state()`
```python
def create_air_state(
    mode: str,  # "TDB_RH" | "TDB_TWB" | "TDB_TDP" | "TDB_W"
    values: dict,
    pressure_pa: float | None = None
) -> HumidAir: ...
```

---

## ⚠️ Error Handling

### Exception Hierarchy

```
Exception (Python built-in)
├── ValueError
│   ├── PsychrometricInputError (utils/psychrometric_engine.py)
│   │   ├── Invalid numeric value
│   │   ├── RH out of range (0-100%)
│   │   └── Unsupported state mode
│   └── Core validation errors
│       ├── negative values
│       ├── out of bounds
│       └── invalid combinations
│
├── KeyError
│   ├── Unknown room_type (ventilation_db)
│   ├── Unknown fitting_type (fitting_db)
│   └── Unknown material (db_manager)
│
└── RuntimeError
    ├── Failed to import python-hvac
    └── Convergence failure (solver)
```

### Validation Pattern

```python
from utils.helpers import validate_positive, validate_non_negative

def calculate_something(param):
    # 1. Validate input
    validate_positive('param', param)
    
    # 2. Perform calculation
    result = param ** 2
    
    # 3. Validate output
    assert result >= 0, "Result should be non-negative"
    
    # 4. Return
    return result
```

---

## 💾 Database Schema

### JSON Structure

**fitting_smacna.json**
```json
{
  "fitting_id": {
    "name": "Fitting name",
    "zeta": 0.25,
    "description": "Description",
    "category": "elbow" | "tee" | "reducer" | "damper"
  }
}
```

**grille_db.json**
```json
{
  "grille_type": {
    "offset_mm": 150,
    "free_area_percent": 70,
    "v_face_min": 1.5,
    "v_face_max": 2.5,
    "application": "Supply" | "Return" | "Exhaust",
    "description": "Detailed description",
    "manufacturer": "Brand name",
    "model": "Model code"
  }
}
```

### Python Constants

**lookup_tables.py**
```python
# Smoke corridor interpolation data
SMOKE_CORRIDOR_N_TABLE = {
    "B_points": [0.6, 0.9, 1.2, 1.8, 2.4],
    "n_nha_o": [1.00, 0.82, 0.70, 0.51, 0.41],
    "n_cong_co": [1.05, 0.91, 0.80, 0.62, 0.50],
}

# Door leak areas (m²)
DOOR_LEAK_AREA = {
    "vao_don": 0.010,
    "ra_don": 0.020,
    "doi": 0.030,
    "thang_may": 0.030
}
```

---

## ⚡ Performance Notes

### Bottlenecks & Optimization

1. **Duct Sizing (Loop-heavy)**
   - Issue: `suggest_round()` scans 20+ sizes
   - Solution: Early termination, caching common flows
   - Time: ~100ms per call

2. **Psychrometric Calculations**
   - Issue: CoolProp property calls
   - Solution: Cache air states, batch calculations
   - Time: ~50ms per state

3. **Excel Export**
   - Issue: openpyxl formatting overhead
   - Solution: Lazy formatting, stream mode
   - Time: ~500ms for 1000-row export

### Memory Usage
- Typical: <50 MB
- With all data loaded: ~100 MB
- Export buffer: +10 MB per large export

### Recommended Limits
- Max zones per car park: 10
- Max duct segments: 100
- Max fitting types: 200

---

## 🔧 Extending the System

### Adding a New Calculation Module

1. **Create `core/module_name.py`**
   ```python
   from dataclasses import dataclass
   
   @dataclass
   class ModuleResult:
       input1: float
       output1: float
       # ... fields
   
   def calculate_module(param1, param2):
       # Validation
       validate_positive('param1', param1)
       # Calculation
       output = param1 + param2
       # Return
       return ModuleResult(param1, output)
   ```

2. **Create `ui/page_module_name.py`**
   ```python
   def render_module():
       st.header("📊 Module Title")
       param1 = st.number_input("Parameter 1")
       
       from core.module_name import calculate_module
       result = calculate_module(param1, 0)
       
       st.write(result.to_dict())
   ```

3. **Register in `app.py`**
   ```python
   elif tool == "My Tool":
       from ui.page_module_name import render_module
       render_module()
   ```

---

**END OF ARCHITECTURE GUIDE**
