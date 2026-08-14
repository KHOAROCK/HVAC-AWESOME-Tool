## Current Position
- **Active Focus**: HVAC Core Sizing & Utilities (Grilles, Duct Sizing).
- **Archived**: Psychrometric Design Module (v1.0 - Integrated).

---

## 📦 ARCHIVED MODULE: PSYCHROMETRIC DESIGN (v1.0)
*Status: Feature-Complete but Paused. Stored for future UI/UX optimization.*

### 1. Core Idea & Aesthetics
- **Visual Stack**: Replaced static Matplotlib with interactive Plotly (`plotly.graph_objects`).
- **Aesthetic**: "Dark Premium" theme matching the main dashboard (`#0f172a`).
- **Interaction**: 
    - Hover tooltips for precise point data.
    - Fixed axis ranges (`fixedrange=True`) to prevent "bay màu" (zoom stability).
    - Scroll-zoom disabled for web-app stability.

### 2. Engineering Logic (The "Core IDEA")
- **One-Stage AC Process**: Implemented `Outdoor + Return -> Mixed -> Coil -> Supply -> Room`.
- **Line Logic**: 
    - **GSHF**: Mapped as `Mixed -> ADP` (Total coil capacity).
    - **ESHF**: Mapped as `Room -> ADP` (Effective sensible load balance).
    - **RSHF**: Mapped as `Supply -> Room` (Room load slope).
- **ADP Solver**: Iterative search on the saturation curve using `python-hvac`.

### 3. Handoff Notes for Future Re-activation
- **Overlapping Labels**: Points **S** and **ADP** are often too close. Need "Smart Labeling" to push annotations apart.
- **Auto-Bounding**: Current chart range is static (0-50°C). Future update should auto-crop to the process bounding box.
- **Files Involved**:
    - `utils/psychrometric_engine.py` (Physics)
    - `utils/psychrometric_chart.py` (Plotly Engine)
    - `utils/psychrometric_design.py` (Streamlit UI & Orchestration)

---

## Milestone Progress
- [x] Modernize Psychrometric Visualization (Plotly Integration).
- [ ] Professional Excel Export Integration (Pending).
- [ ] Critical Path Detection for ESP Calculator (Pending).

## Session Context
- Focus: Archiving Psychrometric Module to shift focus back to core HVAC pipe/duct sizing.
- System: Duct Calculator (v4.5).
