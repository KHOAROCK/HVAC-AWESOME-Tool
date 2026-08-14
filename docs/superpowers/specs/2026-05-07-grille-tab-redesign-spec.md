# Grille Tab Redesign — Spec

**Date:** 2026-05-07
**Scope:** Tab "🌀 Diffuser & Grille" trong HVAC Duct Calculator
**Source:** Tài liệu KS. Vương Cam / hvacdesign.vn

---

## 1. Mục tiêu

Tích hợp quy cách kỹ thuật miệng gió (từ hình ảnh tài liệu) trực tiếp vào tab tính toán, thay vì để người dùng tra bảng riêng. Cụ thể:

1. **Chuẩn hóa `grille_db.json`** — xóa entries rác, thêm fields kỹ thuật đầy đủ
2. **UI: Gợi ý theo loại trần** — auto-recommend loại miệng dựa vào ceiling type
3. **UI: Quy cách card** — hiển thị thông số kỹ thuật ngay tại điểm chọn
4. **UI: Adaptive neck input** — form input thay đổi theo loại miệng được chọn
5. **Logic: Flex duct splitter** — tính số ống mềm cần thiết cho slot types

---

## 2. Data Layer — `grille_db.json` Rebuild

### 2.1 Xóa hoàn toàn các entries sau:
- `"MG 4 HUONG "` (trailing space, User defined)
- `"SINGLE BLADE GRILLE"` (duplicate uppercase)
- `"MG SỌT TRỨNG 2"` (duplicate)
- `"MG SỌT TRỨNG "` (trailing space)
- `"2 SLOT / 3 SLOT ( CAO 3.3 M ) "`
- `"2 SLOT / 3 SLOT ( CAO 3.3-6  M ) "`

### 2.2 Rebuild với 8 entries chuẩn

Mỗi entry có structure:
```json
{
  "name_vi": "...",
  "name_en": "...",
  "offset_mm": int,
  "free_area_percent": float,
  "velocity_by_application": {
    "cap_lanh":  {"min": float, "max": float},
    "hoi_lanh":  {"min": float, "max": float},  // nếu applicable
    "thai_gio":  {"min": float, "max": float}   // nếu applicable
  },
  "ceiling_types": ["id_tran_1", "id_tran_2"],
  "size_hints": {
    "standard_ktm": ["600x600", "500x500"],  // gợi ý KTM
    "neck_rule": "KTM - 2×offset mỗi chiều"  // hoặc mô tả riêng
  },
  "slot_neck_h_mm": null,        // chỉ cho slot: 90 hoặc 140
  "slot_length_range_mm": null,  // chỉ cho slot: [800, 1200] hoặc [1200, 2000]
  "flex_duct_max_dia_mm": null,  // chỉ cho slot: 150 hoặc 200
  "linear_heights_mm": null,     // chỉ cho linear bar: [150, 200, 250]
  "notes": "..."
}
```

### 2.3 8 entries cuối cùng

| Key | name_vi | offset | FA% | slot_neck_h | flex_max |
|-----|---------|--------|-----|------------|---------|
| `diffuser_4_huong` | Diffuser 4 hướng | 150mm | 70% | — | — |
| `mieng_1_lop` | Miệng 1 lớp | 50mm | 75% | — | — |
| `sot_trung` | Sọt trứng | 50mm | 80% | — | — |
| `slot_2` | 2 Slot | 40mm | 38% | 90mm | Ø150 |
| `slot_3` | 3 Slot | 40mm | 38% | 140mm | Ø200 |
| `linear_grille_bar` | Linear Grille Bar | 50mm | 65% | — | — |
| `louver` | Louver ngoài trời | 50mm | 50% | — | — |
| `tuy_chinh` | Tùy chỉnh | — | user | — | — |

### 2.4 Velocity data (từ hình tài liệu)

**Diffuser 4 hướng:**
- Cấp lạnh: 1.5–2.5 m/s

**Miệng 1 lớp:**
- Hồi gió lạnh: 1.0–2.0 m/s
- Thải gió: 1.5–2.5 m/s

**Sọt trứng:**
- Hồi gió lạnh: 1.0–2.0 m/s
- Thải gió: 1.5–2.5 m/s

**2 Slot & 3 Slot:**
- Trần ≤ 3.3m: 1.5–2.0 m/s (ưu tiên 2.0 m/s)
- Trần 3.3–6m: 2.5–3.0 m/s
- Chiều dài: 2 slot L=800–1200mm | 3 slot L=1200–2000mm

**Linear Grille Bar:**
- Cấp/Hồi lạnh: 1.5–2.5 m/s
- H tiêu chuẩn: 150 / 200 / 250mm | L: 1200–2000mm

**Louver:**
- Gió tươi vào: 1.5–2.0 m/s
- Gió thải ra: 2.0–2.5 m/s

---

## 3. Core Layer — `terminal_sizing.py` Additions

### 3.1 `calc_flex_duct_diameter(q_m3h, v_flex_ms=4.0) -> int`
```
Input:  Q (m³/h), vận tốc tham chiếu trong ống mềm (~4.0 m/s)
Output: Ø tiêu chuẩn gần nhất (mm) từ [100, 125, 150, 160, 200, 250, 315]
Logic:  D = sqrt(4 × Q_m3s / π / v_flex) → round lên size chuẩn
```

### 3.2 `calc_slot_flex_splits(q_m3h, slot_type) -> dict`
```
Input:  Q (m³/h), slot_type = "slot_2" | "slot_3"
Output: {"n_ducts": int, "q_each_m3h": float, "dia_mm": int}
Logic:  
  - max_dia = 150 (slot_2) | 200 (slot_3)
  - n = 1; while calc_flex_duct_diameter(Q/n) > max_dia: n++
  - return result
```

---

## 4. UI Layer — `page_grille_sizing.py` Tab 1 Redesign

### 4.1 Layout tổng thể

```
render_grille_sizing()
└── tab_size (Tab 1 — "📐 Kích Thước & Lưu Lượng")
    │
    ├── [SECTION A] 🏗️ Gợi ý theo loại trần (mặc định MỞ, collapsible)
    │    ├── Selectbox: ceiling_type (5 options)
    │    └── Recommendation card (auto-render, màu highlight)
    │
    ├── Selectbox: Loại miệng gió
    │    └── 📌 Quy cách card (render ngay dưới dropdown)
    │
    ├── [SECTION B] Inputs kích thước cổ (adaptive)
    │    ├── Nếu diffuser/1-lớp/sọt trứng → W × H (auto-suggest)
    │    ├── Nếu slot_2 → L (800–1200) + H=90mm readonly
    │    ├── Nếu slot_3 → L (1200–2000) + H=140mm readonly
    │    ├── Nếu linear bar → L + selectbox H∈{150,200,250}
    │    └── Nếu tùy chỉnh → W × H + free_area % manual
    │
    ├── [SECTION C] Tính toán lưu lượng & vận tốc (giữ nguyên logic cũ)
    │    ├── Năng suất chuẩn card
    │    ├── Chia nhanh số lượng miệng
    │    └── Kiểm tra vận tốc (green/red)
    │
    └── [SECTION D] 🔌 Flex Duct Check (chỉ hiện khi slot_2 / slot_3)
         ├── Tính Ø đơn → so với giới hạn
         ├── Nếu vượt → auto-suggest n_ducts
         └── Result card: "Cần 2 ống Ø200 (400 m³/h/ống)"
```

### 4.2 Ceiling type → Recommendation mapping

| ceiling_type key | Label | Supply gợi ý | Return gợi ý |
|----------------|-------|-------------|-------------|
| `lapphong_600x600` | Trần laphong thạch cao 600×600 | Diffuser 4 hướng KTM 600×600 | 1 lớp hoặc Sọt trứng KTM 600×600 |
| `thach_cao_chet` | Trần thạch cao chết | Linear Grille Bar hoặc 2/3 Slot | Linear Grille Bar hoặc 1 lớp |
| `giat_cap` | Trần thạch cao giật cấp | Linear Grille Bar (L dài) | 1 lớp |
| `giat_cap_nha_hang` | Trần giật cấp — Nhà hàng | 3 Slot dài | 1 lớp |
| `ngoai_troi` | Ngoài trời / Không trần giả | Louver | Louver |

### 4.3 Auto-select logic
- Khi user chọn ceiling type → `st.session_state["gs_type"]` được set về recommended grille type
- User vẫn có thể override bằng cách chọn lại dropdown
- Recommendation card dùng màu highlight khác để phân biệt "đang dùng khuyến nghị" vs "user override"

### 4.4 Quy cách card (dưới dropdown loại miệng)
Render một div HTML chứa:
- KTM > KTC: Xmm
- Free Area: X%
- Vận tốc: min–max m/s theo ứng dụng
- Size hints nếu có (slot dimensions, linear heights)
- Notes kỹ thuật

### 4.5 Adaptive neck input rules
- Tất cả types: KTM = KTC + offset × 2 (auto-display, không input)
- `slot_2`: input L (number_input, 800–1200), H = 90 (hiện readonly)
- `slot_3`: input L (number_input, 1200–2000), H = 140 (hiện readonly)
- `linear_grille_bar`: input L, selectbox H∈{150,200,250}
- `tuy_chinh`: input W, H, và free_area %

### 4.6 Flex Duct Check block (Section D)
- Chỉ visible khi `g_type in ["slot_2", "slot_3"]`
- Sử dụng `total_flow` từ Section C (đã nhập ở đó)
- Hiển thị:
  ```
  Lưu lượng: 800 m³/h → Ø đơn: Ø250 > Ø200 ⚠️
  → Chia đôi: 400 m³/h/ống → Ø200 ✅
  → Cần 2 ống mềm Ø200
  ```

---

## 5. Files thay đổi

| File | Loại | Mô tả |
|------|------|-------|
| `data/grille_db.json` | MODIFY | Rebuild hoàn toàn, 8 entries sạch |
| `core/terminal_sizing.py` | MODIFY | Thêm `calc_flex_duct_diameter()` + `calc_slot_flex_splits()` |
| `ui/page_grille_sizing.py` | MODIFY | Redesign Tab 1 hoàn toàn |

Tabs 2, 3, 4 (Noise, Duct Noise, Lookup) **KHÔNG thay đổi**.

---

## 6. Verification Plan

### Automated checks
- `calc_flex_duct_diameter(800 m³/h)` → Ø250 (verify với ví dụ tài liệu)
- `calc_flex_duct_diameter(400 m³/h)` → Ø200
- `calc_slot_flex_splits(800, "slot_3")` → `{n_ducts: 2, q_each: 400, dia_mm: 200}`
- `calc_slot_flex_splits(300, "slot_2")` → `{n_ducts: 1, ..., dia_mm: ≤150}`

### Manual UI checks
- Chọn "Trần lapphong 600×600" → tự động highlight Diffuser 4 hướng
- Chọn 3 Slot → Lx140 readonly hiện, Section D hiện
- Nhập Q=800 m³/h với 3 Slot → Flex checker hiện "Cần 2 ống Ø200"
- Chọn Tùy chỉnh → form full manual, không recommendation
