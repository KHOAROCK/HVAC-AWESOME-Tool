# AutoCAD Smart Drafting Bridge — Master Implementation Spec

> **Source of truth.** Merged from original ROADMAP + supplementary spec + gap analysis G1–G12.
> Supersedes `Road_map_bosung.md` (retained as archive only).
> Last updated: 2026-05-15

---

## 0. Mục tiêu cuối

Xây một **Python bridge chạy độc lập** (không dùng Streamlit) để kết nối:

```
DUCT_CALCULATOR core (ventilation_calc, size_suggester, esp_engine…)
    ↓
DuctCalcBridge
    ↓
Drawing mode router
    ↓
┌──────────────────┬──────────────────┬──────────────────┬──────────────────┐
│ primitive_com     │ ipc_primitive     │ mcp_tool          │ lisp_nam          │
│ pyautocad         │ FileIPCBackend    │ MCP JSON-RPC      │ SendCommand       │
│ AddLine/AddText   │ create_line/text  │ mep.draw_duct     │ B1/E01/B2…        │
└──────────────────┴──────────────────┴──────────────────┴──────────────────┘
    ↓
AutoCAD / AutoCAD LT
```

Bridge phục vụ 3 use case chính:
1. **UC1 — Auto Duct Sizing từ Room Text**
2. **UC2 — Batch Room Schedule Export**
3. **UC3 — Duct Network Drawing** (future — deprioritized for v1)

---

## 1. Scope phiên bản v1

### Included
- Scan `Text`/`MText` trong AutoCAD
- Parse room name + area từ text tiếng Việt
- Match room type với `FRESH_AIR_DB`
- Gọi `calc_fresh_air_room()` + `suggest_rectangular()`
- Vẽ duct symbol + annotation vào CAD
- Tạo HVAC-specific layers
- Xuất schedule dạng MText
- CLI chạy độc lập
- COM backend qua `pyautocad`
- Abstract backend để thêm IPC / MCP / Lisp Nam

### Not included (v1)
- Room boundary polyline recognition
- Full ESP network calculation
- Fitting loss auto route / pathfinding
- UI Streamlit
- Interactive AutoCAD command prompt nâng cao

### Priority
> **V1 tập trung test core Python** (parser, matcher, calculation).
> Drawing automation là phần mở rộng, không block core testing.

---

## 2. Folder structure

```
Projects/01.DUCT_CALCULATOR/
├── bridge/                      ← NEW — cần tạo hoàn toàn
│   ├── __init__.py
│   ├── autocad_bridge.py        # DuctCalcBridge main class
│   ├── models.py                # RoomData, RoomCalculationResult, TextEntity
│   ├── room_parser.py           # parse_room_text()
│   ├── room_matcher.py          # match_room_type()
│   ├── backends/
│   │   ├── __init__.py
│   │   ├── base.py              # AutoCADBackend ABC (bridge-level)
│   │   ├── com_backend.py       # PyAutoCADBackend
│   │   ├── ipc_backend.py       # Wraps autocad_mcp FileIPCBackend
│   │   ├── mcp_tool_backend.py  # Calls MCP JSON-RPC tools
│   │   └── lisp_nam_backend.py  # SendCommand HVAC15
│   ├── schedule.py
│   ├── config.py
│   └── cli.py
├── core/                        ← EXISTS — source of calculation truth
│   ├── ventilation_calc.py      # calc_fresh_air_room(), calc_vbz()…
│   ├── ventilation_db.py        # FRESH_AIR_DB, EXHAUST_DB
│   ├── size_suggester.py        # suggest_rectangular(), suggest_round()
│   ├── solver.py                # DuctSolver
│   ├── fitting_db.py            # get_material_roughness()
│   ├── esp_engine.py
│   ├── terminal_sizing.py
│   └── …
```

---

## 3. Dependencies

```toml
comtypes = ">=1.4"
pyautocad = { git = "https://github.com/reclosedev/pyautocad.git" }
pandas = ">=2.0"
openpyxl = ">=3.1"
```

### Note: `pyautocad` constructor
Spec dùng compatibility wrapper vì local fork có thể khác upstream:
```python
def _connect_autocad(create_if_not_running: bool):
    try:
        return Autocad(create_if_not_exists=create_if_not_running)
    except TypeError:
        return Autocad(create_if_not_running=create_if_not_running)
```

---

## 4. Data models

```python
@dataclass
class RoomData:
    room_type: str
    area_m2: float
    source_text: str
    insertion_point: tuple[float, float, float]
    entity_id: str | None = None
    source_layer: str | None = None
    matched_room_type: str | None = None
    match_confidence: float = 0.0
    match_method: str | None = None

@dataclass
class RoomCalculationResult:
    room: RoomData
    vot_ls: float
    vot_m3h: float
    duct_width_mm: int
    duct_height_mm: int
    velocity_m_s: float
    friction_pa_m: float
    equiv_diameter_mm: float
    target_pa_m_used: float
    status: str = "ok"
    warning: str | None = None

@dataclass
class TextEntity:
    text: str
    insertion_point: tuple[float, float, float]
    layer: str
    handle: str | None
    object_name: str
```

---

## 5. Room text parsing spec

### Supported inputs
```
PHÒNG NGỦ - 25m2          | PHONG NGU - 25 m2
PHÒNG NGỦ 25m²            | Phòng ngủ: 25 m2
PN-01 | PHÒNG NGỦ | 25m2  | OFFICE - 48.5 m2
Văn phòng 120 m²           | WC NAM - 12,5 m2
```

### Area regex
```python
AREA_PATTERN = re.compile(
    r"(?P<area>\d+(?:[.,]\d+)?)\s*(?P<unit>m2|m\^2|m²|sqm|sq\.m)",
    re.IGNORECASE | re.VERBOSE,
)
```

### Parse algorithm
```
Input raw text → normalize MText markers → normalize Unicode NFC
→ find area pattern → convert comma decimal → room name = text before area
→ cleanup separators → return RoomData
```

---

## 6. Room type matching

### Priority order
1. Exact match → 2. Case-insensitive → 3. Accent-insensitive → 4. Alias map → 5. Optional fuzzy → 6. Unknown (warn/skip)

### Vietnamese alias map
```python
VI_ROOM_ALIAS_MAP = {
    "PHONG NGU": "BEDROOM", "PHÒNG NGỦ": "BEDROOM",
    "PHONG KHACH": "LIVING ROOM", "PHÒNG KHÁCH": "LIVING ROOM",
    "VAN PHONG": "OFFICE", "VĂN PHÒNG": "OFFICE",
    "WC": "TOILET", "WC NAM": "TOILET", "WC NU": "TOILET",
    "NHA VE SINH": "TOILET", "NHÀ VỆ SINH": "TOILET",
    "BEP": "KITCHEN", "BẾP": "KITCHEN",
    "HANH LANG": "CORRIDOR", "HÀNH LANG": "CORRIDOR",
}
```

---

## 7. Backend abstraction (Bridge-level)

Bridge defines its own `AutoCADBackend` ABC mirroring what bridge needs:
```python
class AutoCADBackend(ABC):
    def connect(self) -> None: ...
    def is_connected(self) -> bool: ...
    def get_active_document_name(self) -> str: ...
    def iter_text_entities(self) -> Iterable[TextEntity]: ...
    def create_layer(self, name, color=None, linetype=None, lineweight=None): ...
    def draw_line(self, start, end, layer): ...
    def draw_rectangle(self, x, y, width, height, layer): ...
    def draw_text(self, text, x, y, height, layer): ...
    def draw_mtext(self, text, x, y, width, height, layer): ...
    def get_drawing_extents(self) -> tuple[float, float, float, float]: ...
    def start_undo_mark(self) -> None: ...
    def end_undo_mark(self) -> None: ...
    def save(self) -> None: ...
```

### Undo mark notes
- COM backend: `StartUndoMark()`/`EndUndoMark()` in `try/finally`
- IPC/LT backend: no-op v1

---

## 8. Drawing backend strategy — 4 modes

### Mode 1: `primitive_com` (DEFAULT v1)
```
Bridge → pyautocad COM → AddLine/AddText/AddMText
```
Use for: text annotation, warning/error markers, schedule MText, simple symbols, smoke tests.

### Mode 2: `ipc_primitive`
```
Bridge → bridge/backends/ipc_backend.py
       → autocad_mcp.backends.file_ipc.FileIPCBackend
       → mcp_dispatch.lsp → AutoCAD entities
```
Use for: AutoCAD LT users needing primitive entities (create_line, create_text, layer_create).

### Mode 3: `mcp_tool`
```
Bridge → MCP client → server.py → mep.draw_duct → backend → AutoCAD
```
Use for: semantic MEP operations (draw_duct, draw_elbow, draw_transition, draw_grille).
**Rule:** Do NOT import `server.py` tool functions directly. Call through MCP JSON-RPC boundary.

### Mode 4: `lisp_nam` (OPTIONAL)
```
Bridge → pyautocad doc.SendCommand("B1\n…") → Lisp Nam/HVAC15 command
```
Use for: HVAC fitting commands not yet wrapped by mcp_dispatch.lsp.

### CLI draw modes
```python
parser.add_argument("--draw-mode",
    choices=["primitive_com", "ipc_primitive", "mcp_tool", "lisp_nam"],
    default="primitive_com")
```

---

## 9. COM backend spec (PyAutoCADBackend)

### Rectangle: use AddLine x4 (avoid COM array issues)
### Text iteration: loop "Text" then "MText" separately
### Full implementation spec: see original sections 8.1–8.4

---

## 10. Layer strategy

```python
LAYER_CONFIG = {
    "HVAC_DUCT_SIZE":     {"color": 4,  "linetype": "Continuous", "lineweight": 25},
    "HVAC_DUCT_TEXT":     {"color": 3,  "linetype": "Continuous", "lineweight": 13},
    "HVAC_DUCT_SCHEDULE": {"color": 7,  "linetype": "Continuous", "lineweight": 13},
    "HVAC_DUCT_WARNING":  {"color": 30, "linetype": "Continuous", "lineweight": 13},
    "HVAC_DUCT_ERROR":    {"color": 1,  "linetype": "Continuous", "lineweight": 25},
}
```
- Layer chưa có → tạo. Đã có → giữ nguyên. Override chỉ khi `force_layer_update=True`.

---

## 11. Drawing scale & symbol strategy

V1 default: **fixed symbol mode**
```python
DUCT_SYMBOL_MODE = "fixed"
DUCT_SYMBOL_WIDTH = 1000
DUCT_SYMBOL_HEIGHT = 600
TEXT_HEIGHT = 250
ROOM_ANCHOR_OFFSET_X = 800
ROOM_ANCHOR_OFFSET_Y = 300
ANNOTATION_OFFSET_Y = 250
```
Annotation ghi kích thước thật: `300x200 | 1.8 m/s | 0.95 Pa/m | 75 L/s`

---

## 12. Main bridge class

```python
class DuctCalcBridge:
    def __init__(self, backend="com", target_pa_m=1.0,
                 unknown_room_policy="warn_skip", default_room_type=None): ...
    def connect(self): ...
    def ensure_layers(self): ...
    def scan_rooms(self) -> list[RoomData]: ...
    def calculate_room(self, room) -> RoomCalculationResult: ...
    def calc_and_draw_ducts(self, rooms) -> list[RoomCalculationResult]: ...
    def draw_duct_annotation(self, result): ...
    def draw_room_warning(self, room, message): ...
    def draw_room_error(self, room, message): ...
    def export_schedule(self, results): ...
```

### Calculation fallback
```python
TARGET_PA_M_FALLBACKS = [1.0, 1.2, 1.5, 2.0]
```

---

## 13. Schedule export

- Schedule đặt **ngoài vùng bản vẽ** (min_y - 5000), KHÔNG đặt tại (0,0)
- Format: MText table trên layer `HVAC_DUCT_SCHEDULE`

---

## 14. CLI spec

```bash
python -m bridge.cli --backend com --mode all --target-pa-m 1.0
python -m bridge.cli --backend com --draw-mode primitive_com
python -m bridge.cli --backend ipc --draw-mode ipc_primitive
```

---

## 15. Error handling policy

| Scenario | Behavior |
|----------|----------|
| AutoCAD chưa mở | Raise rõ ràng: "Hãy mở AutoCAD Full…" |
| Text không có area | Skip silently / log debug |
| Room type unknown | Default: `warn_skip` (vẽ warning, không tính bừa) |
| No duct candidate | Fallback Pa/m, nếu vẫn fail → vẽ error, continue |
| One room error | Không stop batch |

---

## 16. UC3 — Duct Network Drawing (FUTURE)

UC3 có 3 mode khi implement:
- `primitive` — AddLine centerline + annotation
- `mcp_mep` — mep.draw_duct / mep.draw_elbow
- `lisp_nam` — B1/E01/B2/EEX/EEY

**Deprioritized** — focus core Python testing trước.

---

## 17. Lisp Nam / HVAC15 Command Mapping (Reference)

```python
LISP_NAM_COMMANDS = {
    "duct_straight": "B1", "transition": "B2", "boot": "B3",
    "rect_to_round": "B4", "elbow": "E01", "tee_3way": "EEX",
    "branch_butterfly": "EEY", "offset_duct": "BZ",
    "linear_grille": "Grill", "eggcrate_grille": "Grillv",
    "four_way_diffuser": "Diff", "vcd_obd": "VCD",
    "insulated_flex_v": "S1", "insulated_flex_h": "S2",
    "non_insulated_flex_v": "R1", "non_insulated_flex_h": "R2",
    "turning_vane": "HG",
}
```

---

# Gap Analysis

## G1 — IPC Backend must reuse FileIPCBackend from autocad-mcp

`bridge/backends/ipc_backend.py` phải **wrap** `autocad_mcp.backends.file_ipc.FileIPCBackend` (28KB, đầy đủ create_line/text/mtext/layer_create). Không viết lại từ đầu.

## G2 — MCP Tool `mep` đã tồn tại

`server.py` tool `mep` đã có: draw_duct, draw_elbow, draw_transition, draw_boot, draw_sq_to_round, draw_offset, draw_tee, draw_butterfly, draw_damper, draw_grille, draw_flex. Bridge nên tận dụng khi ở `mcp_tool` mode.

## G3 — python-hvac sys.path hardcode

`size_suggester.py` line 13-15 hardcodes:
```python
REPO_PATH = r"d:\01.ANTIGRAVITY_SKILLS\05_MEP\Repositories\python-hvac"
```
Cần resolve bằng `pyproject.toml` dependency hoặc environment variable trước khi bridge import.

## G4 — Return type compatibility ✅ VERIFIED
- `calc_fresh_air_room()` returns `vot_ls`, `vot_m3h` — khớp ROADMAP
- `SizeCandidate` has `width_mm`, `height_mm`, `velocity_m_s`, `friction_pa_m` — khớp ROADMAP

## G5 — `bridge/` folder chưa tồn tại
Phải tạo hoàn toàn. Checklist trong Phase 1.

## G6 — COM backend trong autocad-mcp vs bridge
ROADMAP spec `bridge/backends/com_backend.py` (bridge-level pyautocad wrapper).
Khác với potential `autocad-mcp/backends/com_backend.py` (MCP-level).
Hai thứ independent — bridge-level wraps pyautocad trực tiếp, không đi qua MCP.

## G7 — Phase 0 thiếu: verify imports
Trước Phase 1, phải verify:
```python
from core.ventilation_calc import calc_fresh_air_room  # works?
from core.size_suggester import suggest_rectangular     # python-hvac path?
```

## G8 — Lisp Nam / HVAC15 Command Backend Integration

Optional drawing mode cho HVAC fitting commands. Xem section 17.
Default: `primitive_com`. Lisp Nam chỉ khi user bật `--draw-mode lisp_nam`.
Nếu Lisp Nam chưa load → fallback primitive.

## G9 — mcp_dispatch.lsp đã wrap B1/E01/B2 ✅ RESOLVED

**Phát hiện từ code inspection:**
- `mcp_dispatch.lsp` lines 1279–1328: đã có `mcp-cmd-mep-draw-duct` gọi `c:b1`, `mcp-cmd-mep-draw-elbow` gọi `c:e01`, `mcp-cmd-mep-draw-transition` gọi `c:b2` — tất cả **non-interactive**.
- `file_ipc.py` lines 486–590: đã có `_send_acad_command()` + `mep_draw_duct()`, `mep_draw_elbow()`, `mep_draw_transition()`, `mep_draw_boot()`, `mep_draw_sq_to_round()`, `mep_draw_offset()`, `mep_draw_tee()`, `mep_draw_butterfly_tee()`, `mep_draw_damper()`, `mep_draw_grille()`, `mep_draw_flex()`, `mep_draw_turning_vanes()`.

**Decision:**
- **B1, E01, B2**: ưu tiên `mcp_tool` / `ipc_primitive` mode (đã có non-interactive wrapper)
- **EEX, EEY, B3, B4, BZ, Grill, Grillv, Diff, VCD, S1/S2/R1/R2, HG**: `file_ipc.py` dùng `_send_acad_command()` (COM SendCommand) — hoạt động nhưng fire-and-forget
- `lisp_nam` backend chỉ cần thiết nếu muốn gọi SendCommand **trực tiếp từ bridge** mà không qua MCP server

## G10 — SendCommand() fire-and-forget limitation

`doc.SendCommand()` không có return value. Python không biết command thành/bại.

**Rules:**
- `lisp_nam` mode = "best-effort drawing backend"
- Không dùng cho logic cần feedback chính xác
- Mỗi lần gọi phải log: `[LISP_NAM] SendCommand: B1 …`
- Fallback: `lisp_nam` fail → `primitive_com`

## G11 — Command input sequence must be verified per command

Mỗi Lisp Nam command phải test thực tế trước khi automation.
**Acceptance:** command automation-ready chỉ khi:
- Can be fully completed by SendCommand string
- Does not require manual mouse click
- Creates expected CAD geometry
- Does not block AutoCAD waiting for user input

Verification matrix nên tạo trong Phase 0B.

## G12 — Split ipc_primitive vs mcp_tool rõ ràng

| Mode | Path | Use case |
|------|------|----------|
| `ipc_primitive` | Bridge → FileIPCBackend → mcp_dispatch.lsp | Primitive entities cho LT |
| `mcp_tool` | Bridge → MCP JSON-RPC → server.py → mep tools | Semantic MEP operations |

**Rule:** Không import `server.py` tool function trực tiếp. Giữ đúng runtime boundary.

---

# Implementation Phases

## Phase 0 — Setup & smoke test imports
- [ ] Verify `from core.ventilation_calc import calc_fresh_air_room`
- [ ] Verify `from core.size_suggester import suggest_rectangular`
- [ ] Resolve python-hvac sys.path (G3)
- [ ] Create `bridge/` folder structure

## Phase 0B — Lisp Nam smoke test (OPTIONAL)
- [ ] Load Lisp Nam/HVAC15 trong AutoCAD
- [ ] Test thủ công B1, E01, Grill
- [ ] Test Python: `acad.doc.SendCommand("B1\n")`
- [ ] Fill verification matrix (G11)

## Phase 1 — Parser + matcher unit tests
- [ ] `room_parser.py` + `room_matcher.py`
- [ ] Tests cho Vietnamese text formats
- [ ] Test cases: `PHÒNG NGỦ - 25m2`, `WC NAM - 12,5 m2`, `VĂN PHÒNG 120 m²`, no area → None

## Phase 2 — COM backend smoke test
- [ ] `PyAutoCADBackend` — connect, list Text/MText, print parsed rooms
- [ ] Verify pyautocad constructor signature
- [ ] Verify `iter_objects()`, `AddText()`, `AddLine()`

## Phase 3 — Calculation integration
- [ ] Import `calc_fresh_air_room` + `suggest_rectangular`
- [ ] Calculate room results with fallback target Pa/m

## Phase 4 — CAD drawing
- [ ] Layer creation, fixed duct symbol, text annotation
- [ ] Warning/error markers, undo mark group

## Phase 5 — Schedule export
- [ ] `build_schedule_mtext()`, `get_drawing_extents()`
- [ ] Schedule placement below drawing

## Phase 6 — IPC / MCP backends (FUTURE)
- [ ] `ipc_backend.py` wrapping FileIPCBackend
- [ ] `mcp_tool_backend.py` calling MCP JSON-RPC
- [ ] `lisp_nam_backend.py` (optional)

---

# Acceptance Criteria

### Functional
- Script runs without Streamlit
- Can connect to AutoCAD Full via COM
- Can scan Text/MText, parse Vietnamese room strings
- Can calculate fresh air and duct size
- Can draw duct symbol and annotation
- Can export schedule outside drawing origin
- Unknown room types do not crash batch

### Stability
- One room error → continue batch
- Undo mark wrapped in try/finally
- IPC backend no-op for undo if unsupported
- No hardcoded schedule at (0,0)

### CAD Hygiene
- Objects go to HVAC-specific layers
- Existing layers not overwritten unless forced
- Annotation readable with fixed symbol mode

---

# Final Decisions Locked

| Decision | Value |
|----------|-------|
| Default draw mode | `primitive_com` |
| Default unknown room policy | `warn_skip` |
| Duct symbol mode | `fixed` (v1) |
| Rectangle drawing | `AddLine x4` |
| Schedule placement | Below drawing extents |
| COM undo | `StartUndoMark()`/`EndUndoMark()` try/finally |
| IPC undo | no-op v1 |
| Lisp Nam | Optional, not required for core |
| python-hvac | Must resolve sys.path before Phase 1 |

---

# Handoff note

Trước khi code COM backend, check 2 điểm local:
```python
python -c "import inspect; from pyautocad import Autocad; print(inspect.signature(Autocad))"
```
```python
from pyautocad import Autocad
acad = Autocad()
print(acad.doc.Name)
for obj in acad.iter_objects("Text"):
    print(obj.TextString)
```
Nếu local fork khác upstream → update wrapper, không sửa bridge architecture.
