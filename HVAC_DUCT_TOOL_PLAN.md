# 🛠️ HVAC Duct Sizing Tool — Kế Hoạch Thiết Kế Chi Tiết

## 🎯 Mục tiêu tổng quan

Build một tool tính toán duct sizing cho kỹ sư HVAC với:
- **Backend engine**: Tái sử dụng `python-hvac` (`fluid_flow` module) — KHÔNG viết lại
- **Frontend/UI**: Web app local (Streamlit hoặc Flask + HTML)
- **Input**: Excel template + Tree diagram UI tương tác
- **Output**: Bảng sizing chuẩn + cảnh báo velocity + export Excel/PDF

---

## 📦 Stack công nghệ

| Layer | Công nghệ | Lý do chọn |
|---|---|---|
| Backend engine | `python-hvac` (fluid_flow) | Đã có DuctNetwork, fitting SMACNA, schedule snap size |
| UI Framework | **Streamlit** | Python thuần, deploy local 1 lệnh, không cần JS |
| Tree diagram | `streamlit-agraph` hoặc `pyvis` | Render interactive network graph |
| Input | Excel (openpyxl) + UI form | Kỹ sư quen Excel, UI để visualize nhanh |
| Output | openpyxl (Excel) + pandas | Export bảng sizing đẹp |
| Fitting DB | JSON lookup table (SMACNA zeta) | Từ source python-hvac, bổ sung thêm |

---

## 🏗️ Kiến trúc hệ thống

```
┌─────────────────────────────────────────────────────┐
│                  STREAMLIT UI                        │
│  ┌─────────────┐   ┌──────────────┐   ┌──────────┐  │
│  │ Excel Input │   │  Tree Editor │   │ Settings │  │
│  │  Upload/    │   │  (Add nodes, │   │ Pa/m,    │  │
│  │  Template   │   │   branches)  │   │ material │  │
│  └──────┬──────┘   └──────┬───────┘   └────┬─────┘  │
│         └──────────────────┴────────────────┘        │
│                           │                          │
│              ┌────────────▼────────────┐             │
│              │     Input Parser        │             │
│              │  Excel → DuctNetwork    │             │
│              │  object (python-hvac)   │             │
│              └────────────┬────────────┘             │
└───────────────────────────┼─────────────────────────┘
                            │
┌───────────────────────────▼─────────────────────────┐
│              python-hvac ENGINE                      │
│  ┌─────────────────┐    ┌──────────────────────┐    │
│  │  DuctNetwork    │    │   Fitting DB          │    │
│  │  - solve()      │    │   (SMACNA zeta JSON)  │    │
│  │  - critical path│    │   - elbow 90°         │    │
│  │  - pressure drop│    │   - tee branch/main   │    │
│  └────────┬────────┘    │   - reducer           │    │
│           │             │   - damper            │    │
│  ┌────────▼────────┐    └──────────────────────┘    │
│  │  DuctSchedule   │                                 │
│  │  snap to std    │                                 │
│  │  size (rect/    │                                 │
│  │  circular)      │                                 │
│  └────────┬────────┘                                 │
│           │                                          │
│  ┌────────▼────────┐                                 │
│  │  Air Terminal   │                                 │
│  │  sizing module  │                                 │
│  │  (Neck velocity)│                                 │
│  └─────────────────┘                                 │
└───────────┼──────────────────────────────────────────┘

## Sắp Tới: Diffuser & Graph View Update
- **Air Terminal Module**: Cho phép tính toán diện tích cổ miệng gió (Neck Area) và chọn size tiêu chuẩn dựa trên Neck Velocity max (2.5 - 4 m/s). Kết nối trực tiếp vào mạng lưới như một Node.
- **Graph View Optimization**: Tắt engine vật lý của `streamlit-agraph` để sơ đồ đứng im (physics=False), chỉnh kích thước full screen (`width="100%"`), sắp xếp label chống đè chữ.

## Phase 5: HVAC Unit Converter (Đang thực hiện)
- **Tính năng**: Một tab riêng biệt để quy đổi nhanh các đơn vị thông dụng dựa trên tiêu chuẩn kỹ thuật (tham khảo ảnh HVAC Technical Solutions):
  - **Lưu lượng (Flow)**: L/s (LPS), m³/h (CMH), m³/phút (m³/min).
    - *Công thức*: 1 m³/h = 3.6 x L/s; 1 m³/min = 60 x m³/s.
  - **Công suất điện & Lạnh**: kW, HP (Ngựa), BTU/h, Tons (RT).
    - *Quy đổi Ngựa (HP)*:
      - Máy thường (Non-Inverter): 1 HP ≈ 9000 BTU/h ≈ 2.5 kW lạnh.
      - Máy Biến tần (Inverter): 1 HP ≈ 9600-9800 BTU/h ≈ 2.8 kW lạnh.
      - Công suất điện: 1 HP ≈ 0.75 kW điện.
  - **Áp suất (Pressure)**: Pa, kPa, Bar, mH2O, kgf/cm².
    - *Công thức*: 1 Bar = 10.2 mH2O = 100 kPa = 100,000 Pa = 1.02 kgf/cm².
  - **Vận tốc (Velocity)**: m/s, FPM.
- **Giao diện**: Chia thành các Card nhỏ theo nhóm (Flow, Power, Pressure). Nhập một ô, các ô khác tự nhảy số (Real-time).
            │
┌───────────▼──────────────────────────────────────────┐
│                OUTPUT LAYER                          │
│  ┌──────────────┐  ┌────────────┐  ┌──────────────┐  │
│  │ Tree Diagram │  │  Sizing    │  │  Sanity      │  │
│  │ (color coded │  │  Table     │  │  Check Panel │  │
│  │  by velocity)│  │  UI + xlsx │  │  ⚠️ Flags    │  │
│  └──────────────┘  └────────────┘  └──────────────┘  │
└──────────────────────────────────────────────────────┘
```

---

## 📁 Cấu trúc thư mục project

```
hvac-duct-tool/
│
├── app.py                      # Entry point Streamlit
├── requirements.txt            # Dependencies
├── README.md
│
├── core/
│   ├── __init__.py
│   ├── network_builder.py      # Excel/UI input → DuctNetwork object
│   ├── solver.py               # Wrap python-hvac solve(), extract results
│   ├── sanity_check.py         # Velocity check, aspect ratio check, warnings
│   └── fitting_db.py           # SMACNA zeta lookup + nội suy nếu cần
│
├── ui/
│   ├── __init__.py
│   ├── page_input.py           # Tab 1: Excel upload + manual input form
│   ├── page_tree.py            # Tab 2: Tree diagram interactive
│   ├── page_results.py         # Tab 3: Bảng kết quả + warnings
│   └── page_grille.py          # Tab 4: Module 2 - Miệng gió sizing
│
├── data/
│   ├── fitting_smacna.json     # Zeta values từ SMACNA
│   ├── duct_schedule_rect.json # Standard rectangular sizes
│   ├── duct_schedule_circ.json # Standard circular sizes
│   └── template_input.xlsx     # Template Excel cho user
│
├── output/
│   └── (generated files here)
│
└── tests/
    └── test_solver.py
```

---

## 📋 Chi tiết từng Module

---

### MODULE 1: Input Layer (`core/network_builder.py`)

**Nhiệm vụ**: Đọc input từ Excel hoặc UI form → build `DuctNetwork` object

#### Excel Template Structure (2 sheets):

**Sheet 1: `Segments` — Danh sách đoạn ống**

| segment_id | from_node | to_node | flow_l_s | length_m | duct_type | material | note |
|---|---|---|---|---|---|---|---|
| S1 | AHU | N1 | 500 | 5.0 | rectangular | galvanized | main duct |
| S2 | N1 | N2 | 300 | 3.0 | rectangular | galvanized | branch A |
| S3 | N1 | N3 | 200 | 4.0 | circular | galvanized | branch B |

**Sheet 2: `Fittings` — Phụ kiện trên từng đoạn**

| segment_id | fitting_type | quantity | note |
|---|---|---|---|
| S1 | elbow_90_rect | 2 | |
| S2 | tee_branch | 1 | |
| S3 | reducer | 1 | |

#### Logic build network:
```python
# Pseudocode
def build_network(segments_df, fittings_df, target_Pa_per_m=1.0):
    network = DuctNetwork()
    for _, row in segments_df.iterrows():
        fittings = get_fittings_for_segment(fittings_df, row.segment_id)
        duct = Duct.create(
            flow_rate=Q_(row.flow_l_s, 'L/s'),
            length=Q_(row.length_m, 'm'),
            fittings=fittings,   # list of Fitting(ID, zeta)
            ...
        )
        network.add_conduit(duct, start_node=row.from_node, end_node=row.to_node)
    return network
```

---

### MODULE 2: Fitting Database (`core/fitting_db.py`)

**Nhiệm vụ**: Lookup zeta từ fitting type → trả về `Fitting(ID, zeta)` cho python-hvac

#### ⚡ Chiến lược fitting — Hybrid: Fixed default + Zeta Override

```
Kỹ sư tra ASHRAE DFDB / Duct Checker Pro bên ngoài
              ↓
     Có zeta chính xác?
       YES ──────────────→ Nhập vào ô "zeta override" trong UI → dùng luôn
       NO ──────────────→ Tool dùng fixed conservative value từ JSON
```

**Lý do không nội suy:**
- Nội suy ASHRAE DFDB cần nhập bảng 2D thủ công → khê + dễ sai
- Cào PDF ASHRAE → format nhảy lung tung → không tin được
- Fixed conservative value đủ cho 90% dự án thực tế
- Kỹ sư muốn chính xác → tra tool chuyên dụng → paste zeta vào là xong

#### Fitting defaults (conservative SMACNA values):

```json
// data/fitting_smacna.json
{
  "elbow_90_rect_vane": {
    "description": "Co 90° ống chữ nhật — có turning vane",
    "zeta": 0.25,
    "note": "SMACNA conservative, turning vanes standard"
  },
  "elbow_90_rect_no_vane": {
    "description": "Co 90° ống chữ nhật — không turning vane",
    "zeta": 1.20,
    "note": "SMACNA conservative, worst case"
  },
  "elbow_90_circ_r1D": {
    "description": "Co 90° ống tròn — r/D = 1.0",
    "zeta": 0.33,
    "note": "SMACNA, r/D=1.0 thông dụng nhất"
  },
  "elbow_90_circ_r15D": {
    "description": "Co 90° ống tròn — r/D = 1.5",
    "zeta": 0.24,
    "note": "SMACNA, r/D=1.5"
  },
  "elbow_45_rect": {
    "description": "Co 45° ống chữ nhật",
    "zeta": 0.15,
    "note": "SMACNA, xấp xỉ 0.5 × co90"
  },
  "tee_main_rect": {
    "description": "Chạc 3 — đường thẳng (main through)",
    "zeta": 0.10,
    "note": "SMACNA Tee, main leg"
  },
  "tee_branch_rect": {
    "description": "Chạc 3 — nhánh rẽ (branch)",
    "zeta": 0.90,
    "note": "SMACNA Tee, branch leg conservative"
  },
  "tee_main_circ": {
    "description": "Chạc 3 tròn — đường thẳng",
    "zeta": 0.10,
    "note": "SMACNA"
  },
  "tee_branch_circ": {
    "description": "Chạc 3 tròn — nhánh rẽ",
    "zeta": 0.90,
    "note": "SMACNA"
  },
  "reducer_gradual": {
    "description": "Thu nhỏ từ từ (góc ≤ 30°)",
    "zeta": 0.05,
    "note": "SMACNA gradual contraction"
  },
  "reducer_abrupt": {
    "description": "Thu nhỏ đột ngột",
    "zeta": 0.10,
    "note": "SMACNA abrupt contraction"
  },
  "expander_gradual": {
    "description": "Mở rộng từ từ (góc ≤ 15°)",
    "zeta": 0.10,
    "note": "SMACNA gradual expansion"
  },
  "expander_abrupt": {
    "description": "Mở rộng đột ngột",
    "zeta": 0.50,
    "note": "SMACNA abrupt expansion, conservative"
  },
  "vcd_open": {
    "description": "Van VCD mở hoàn toàn (0°)",
    "zeta": 0.50,
    "note": "Typical volume control damper fully open"
  },
  "vcd_20deg": {
    "description": "Van VCD mở 20°",
    "zeta": 1.50,
    "note": "Partial open"
  },
  "flexible_per_m": {
    "description": "Ống mềm (per 1m thẳng)",
    "zeta": 0.15,
    "note": "Thực nghiệm, nhân với số mét"
  },
  "cap_end": {
    "description": "Bịt đầu ống (end cap)",
    "zeta": 1.00,
    "note": "Full dynamic pressure loss"
  },
  "entry_sharp": {
    "description": "Miệng vào sắc cạnh",
    "zeta": 0.50,
    "note": "Sharp edge entry SMACNA"
  },
  "exit_duct": {
    "description": "Miệng ra tự do (duct exit)",
    "zeta": 1.00,
    "note": "Full velocity pressure loss at exit"
  },
  "custom": {
    "description": "Tự nhập zeta (tra từ ASHRAE DFDB hoặc catalog)",
    "zeta": 0.0,
    "note": "Override — nhập tay từ ASHRAE DFDB / Duct Checker Pro"
  }
}
```

#### Fitting lookup + override function:
```python
def get_fitting(fitting_type: str, zeta_override: float = None) -> Fitting:
    """
    Trả về Fitting object cho python-hvac.
    
    - Nếu zeta_override được nhập (tra từ ASHRAE DFDB bên ngoài) → dùng luôn
    - Nếu không → dùng giá trị default conservative từ JSON
    
    Ví dụ:
        get_fitting('elbow_90_rect_vane')           # dùng default 0.25
        get_fitting('elbow_90_circ_r1D', zeta_override=0.27)  # tra DFDB xong nhập vào
        get_fitting('custom', zeta_override=1.35)   # fitting đặc biệt không có trong DB
    """
    db = load_fitting_db()  # load từ fitting_smacna.json
    zeta = zeta_override if zeta_override is not None else db[fitting_type]['zeta']
    return Fitting(ID=fitting_type, zeta=zeta)
```

#### UI Fitting Input trong Excel (Sheet 2 — Fittings):

| segment_id | fitting_type | quantity | zeta_override | note |
|---|---|---|---|---|
| S1 | elbow_90_rect_vane | 2 | | dùng default |
| S2 | tee_branch_rect | 1 | | dùng default |
| S3 | elbow_90_circ_r1D | 1 | 0.27 | tra ASHRAE DFDB r/D=1.5 |
| S3 | custom | 1 | 1.35 | transition đặc biệt |

> 💡 **Workflow thực tế**: Mở Duct Checker Pro / ASHRAE DFDB song song → tra zeta → điền vào cột `zeta_override` → tool dùng luôn, không cần nội suy.

---

### MODULE 3: Solver (`core/solver.py`)

**Nhiệm vụ**: Chạy python-hvac → extract kết quả thô → trả về DataFrame

#### Output DataFrame structure:
```python
# Kết quả mỗi đoạn ống
{
    'segment_id': str,
    'from_node': str,
    'to_node': str,
    'flow_l_s': float,
    'duct_type': str,           # circular / rectangular
    # Sizing kết quả
    'width_mm': float,          # chữ nhật: width
    'height_mm': float,         # chữ nhật: height
    'diameter_mm': float,       # tròn: diameter
    'aspect_ratio': float,      # W/H, cảnh báo nếu > 4
    # Performance
    'velocity_m_s': float,
    'pressure_drop_Pa': float,
    'pressure_drop_per_m': float,
    'fitting_loss_Pa': float,
    'total_loss_Pa': float,
    'is_critical_path': bool,
    # Flags
    'velocity_ok': bool,        # False nếu vượt limit
    'aspect_ratio_ok': bool,    # False nếu > 4:1
    'warning_msg': str
}
```

---

### MODULE 4: Sanity Check (`core/sanity_check.py`)

**Nhiệm vụ**: Kiểm tra kết quả, sinh warnings có màu

#### Các check cần thực hiện:

```python
VELOCITY_LIMITS = {
    'commercial': {'main': 8.0, 'branch': 5.0, 'flex': 3.0},   # m/s
    'smoke_exhaust': {'main': 15.0, 'branch': 12.0},
    'industrial': {'main': 20.0, 'branch': 15.0}
}

checks = [
    # 1. Velocity check
    ('velocity', lambda row: row.velocity_m_s <= get_limit(row),
     '⚠️ Vận tốc {:.1f} m/s vượt giới hạn {:.1f} m/s → Cân nhắc tăng size'),

    # 2. Aspect ratio check  
    ('aspect_ratio', lambda row: row.aspect_ratio <= 4.0,
     '⚠️ Aspect ratio {:.1f}:1 vượt 4:1 → Cần gia cường hoặc đổi kích thước'),

    # 3. Pa/m check
    ('friction', lambda row: 0.5 <= row.pressure_drop_per_m <= 1.5,
     '⚠️ Ma sát {:.2f} Pa/m ngoài dải 0.7-1.0 khuyến cáo'),

    # 4. Flexible duct velocity
    ('flex_velocity', lambda row: row.velocity_m_s <= 3.0 if row.is_flex else True,
     '⚠️ Ống mềm vận tốc {:.1f} m/s > 3.0 m/s → Tăng đường kính'),
]
```

---

### MODULE 5: Tree Diagram UI (`ui/page_tree.py`)

**Nhiệm vụ**: Hiển thị sơ đồ cây + cho phép click node để xem chi tiết

#### Thiết kế visual:

```
Node color:    ● Xanh = OK    ● Vàng = Warning    ● Đỏ = Vượt limit
Edge color:    ━ Xanh = OK    ━ Vàng = Warning    ━ Đỏ = Lỗi
Edge width:    Tỉ lệ với lưu lượng (ống to = đường to)
Edge label:    "500 l/s | 800×400 | 6.5 m/s"
Node label:    Tên node (AHU, N1, N2... hoặc tên phòng)
```

#### Thư viện dùng:
```python
# Option A: streamlit-agraph (recommend)
from streamlit_agraph import agraph, Node, Edge, Config

nodes = [Node(id="AHU", label="AHU", color="#00cc00", size=25)]
edges = [Edge(source="AHU", target="N1",
              label="500 l/s | 800×400",
              color="#ff9900")]  # vàng nếu warning
agraph(nodes=nodes, edges=edges, config=Config(directed=True))
```

#### Click interaction:
- Click vào edge → hiện popup chi tiết đoạn ống đó
- Click vào node → hiện fitting list tại node đó

---

### MODULE 6: Grille Sizing (`ui/page_grille.py`)

**Nhiệm vụ**: Module 2 — tính kích thước miệng gió độc lập

#### Input:
- Lưu lượng (l/s)
- Loại miệng gió: Diffuser 4 hướng / Linear 2-slot / Linear 3-slot / Grille bar / Louver
- Mục đích: Cấp lạnh / Hồi gió / Thải gió / Lấy gió ngoài

#### Output:
- Kích thước cổ (neck size)
- Kích thước mặt (face size) gợi ý
- Face velocity tính toán
- Số lượng + đường kính flexible duct recommend
- ✅/⚠️ check face velocity trong dải cho phép

#### Logic từ hvacdesign.vn:
```python
GRILLE_PARAMS = {
    'diffuser_rect': {'face_area_ratio': 0.70, 'v_face_min': 1.5, 'v_face_max': 2.5},
    'single_blade':  {'face_area_ratio': 0.75, 'v_face_min': 1.0, 'v_face_max': 2.5},
    'linear_slot':   {'face_area_ratio': 0.38, 'v_face_min': 1.5, 'v_face_max': 2.0},
    'linear_bar':    {'face_area_ratio': 0.65, 'v_face_min': 1.5, 'v_face_max': 2.5},
    'louver_supply': {'face_area_ratio': 0.50, 'v_face_min': 0.0, 'v_face_max': 2.0},
    'louver_exhaust':{'face_area_ratio': 0.50, 'v_face_min': 0.0, 'v_face_max': 2.5},
}

FLEX_DUCT_TABLE = {
    'diffuser_rect': [(12, 1, 100), (36, 1, 150), (79, 1, 200), ...],
    'linear_2slot':  [(12, 1, 100), (39, 1, 150), (79, 2, 150), ...],
    'linear_3slot':  [(39, 1, 150), (85, 1, 200), (165, 2, 200), ...],
}
# Format: (max_flow_l_s, num_flex, diameter_mm)
```

---

### MODULE 7: Results Export (`ui/page_results.py`)

**Nhiệm vụ**: Hiển thị bảng kết quả + export

#### UI Layout:
```
┌─────────────────────────────────────────────────┐
│  📊 KẾT QUẢ SIZING                              │
│  Tổng áp suất tuyến dài nhất: 245 Pa  [OK ✅]  │
│  Số đoạn có cảnh báo: 2 ⚠️                      │
├─────────────────────────────────────────────────┤
│  Segment │ Size      │ V(m/s)│ ΔP(Pa)│ Status  │
│  S1      │ 800×500   │ 6.2   │ 45.2  │ ✅      │
│  S2      │ 600×400   │ 5.1   │ 28.1  │ ✅      │
│  S3      │ Ø250      │ 8.9   │ 32.4  │ ⚠️ V↑  │
├─────────────────────────────────────────────────┤
│  [📥 Export Excel]  [📥 Export PDF]             │
└─────────────────────────────────────────────────┘
```

#### Excel export format (openpyxl):
- Sheet 1: Bảng sizing đầy đủ (có màu highlight warning)
- Sheet 2: Tóm tắt hệ thống (total pressure drop, fan selection hint)
- Sheet 3: Grille schedule (nếu dùng Module 2)

---

## 🚀 Thứ tự thực thi (Build Order)

```
Phase 1 — Foundation (build trước)
├── requirements.txt
├── data/fitting_smacna.json        ← Fitting DB
├── data/duct_schedule_rect.json    ← Standard sizes
├── data/template_input.xlsx        ← Template cho user
└── core/fitting_db.py              ← Lookup function

Phase 2 — Engine wrap
├── core/network_builder.py         ← Excel → DuctNetwork
├── core/solver.py                  ← Chạy python-hvac, extract results
└── core/sanity_check.py            ← Warning logic

Phase 3 — UI
├── ui/page_input.py                ← Upload Excel + manual form
├── ui/page_tree.py                 ← Tree diagram
├── ui/page_results.py              ← Bảng kết quả + export
└── ui/page_grille.py               ← Module 2 miệng gió

Phase 4 — Integration
└── app.py                          ← Ghép tất cả lại, Streamlit tabs
```

---

## 📦 requirements.txt

```
# Backend engine
python-hvac>=0.1.0          # hoặc cài từ local clone

# UI
streamlit>=1.32.0
streamlit-agraph>=0.0.45    # Tree diagram

# Data
pandas>=2.0.0
openpyxl>=3.1.0             # Excel read/write
numpy>=1.26.0

# Utils
pint>=0.23                  # Unit handling (dependency của python-hvac)
coolprop>=6.6.0             # Fluid properties (dependency)
```

---

## ⚠️ Lưu ý quan trọng cho Gemini khi implement

### 1. Import python-hvac đúng cách
```python
# Cài từ local clone (không có trên PyPI chuẩn)
# pip install -e ./python-hvac

from hvac.fluid_flow import Duct, DuctNetwork, Circular, Rectangular
from hvac.fluid_flow.conduit.conduit import Fitting
from hvac import Quantity
```

### 2. Unit system — LUÔN dùng pint Quantity
```python
from hvac import Quantity as Q_
# Đúng:
flow = Q_(500, 'L/s')
length = Q_(5.0, 'm')
# Sai: truyền số float trực tiếp
```

### 3. DuctNetwork solve pattern
```python
network = DuctNetwork()
# Thêm conduits trước
network.add_conduit(duct, loop_ID='loop1', ...)
# Sau đó mới solve
network.solve()
# Extract results
for conduit_id, duct in network.conduits.items():
    velocity = duct.velocity.to('m/s').magnitude
    pressure_drop = duct.pressure_drop.to('Pa').magnitude
```

### 4. Fitting zeta → Fitting object
```python
# zeta là dynamic pressure loss coefficient từ SMACNA
fitting_elbow = Fitting(ID='elbow_90', zeta=0.25)
# Fitting loss = zeta × dynamic pressure = zeta × 0.5 × ρ × V²
```

### 5. Streamlit state management
```python
# Dùng st.session_state để giữ network object giữa các tab
if 'network_result' not in st.session_state:
    st.session_state.network_result = None
```

---

## 🧪 Test Case mẫu

Hệ thống supply air đơn giản:
```
AHU → [S1: 500 l/s, 5m] → N1
                            ├── [S2: 300 l/s, 3m] → N2 → Diffuser 1
                            └── [S3: 200 l/s, 4m] → N3 → Diffuser 2

Settings: Equal Friction 1.0 Pa/m, Rectangular duct, Galvanized steel
Fittings: S1=2×elbow90, S2=1×tee_branch+1×elbow90, S3=1×tee_branch
```

**Expected output:**
- S1: ~800×400, ~6.2 m/s ✅
- S2: ~600×300, ~5.5 m/s ✅  
- S3: ~500×250, ~4.8 m/s ✅
- Critical path: AHU→N1→N2 (dài và lưu lượng lớn hơn)

---

## 📝 Prompt gợi ý cho Gemini

```
Implement HVAC Duct Sizing Tool theo kế hoạch trong file này.

Ưu tiên thực thi theo thứ tự Phase 1 → 2 → 3 → 4.

Quan trọng:
- KHÔNG viết lại logic fluid flow, CHỈ wrap python-hvac
- Test case mẫu ở cuối file để verify output
- Streamlit UI tiếng Việt (label, warning message)
- Warning màu đỏ/vàng/xanh theo mức độ

Fitting strategy:
- KHÔNG nội suy ASHRAE DFDB (quá phức tạp, dễ sai)
- Dùng fixed conservative zeta từ fitting_smacna.json làm default
- Hỗ trợ zeta_override trong Excel input — kỹ sư tự tra ASHRAE DFDB/Duct Checker Pro rồi nhập vào
- Hàm get_fitting(type, zeta_override=None) → ưu tiên override, fallback về default

Bắt đầu bằng Phase 1:
1. Tạo data/fitting_smacna.json với 20 fitting types (đã có trong plan)
2. Tạo core/fitting_db.py với get_fitting() function
3. Tạo data/template_input.xlsx với 2 sheets (Segments + Fittings có cột zeta_override)
```
