"""
page_esp_calculator.py — Tab tính toán ESP (External Static Pressure)
v4.0 — FIX TRIỆT ĐỂ FLICKER/DATA LOSS
"""

from __future__ import annotations
import streamlit as st
import pandas as pd
import io
from core.esp_engine import (
    calculate_table,
    get_hdp_options,
    get_quick_options,
    get_hdp_fitting,
    _load_hdp_db,
)
from core.physics_engine import calc_air_density
from data.experience_tables import (
    FITTING_DISPLAY_NAMES,
    SYSTEM_FITTING_MAP,
    SUPPLY_FITTING_PA,
)
from utils.cad_bridge import AutoCADBridge, DuctTopologySolver


# ─────────────────────────────────────────────
# Constants
# ─────────────────────────────────────────────
EMPTY_ROW = {
    "id": "",
    "description": "",
    "item_key": "",
    "q_m3h": 0.0,
    "w_mm": 0.0,
    "h_mm": 0.0,
    "d_mm": 0.0,
    "length_m": 0.0,
    "qty": 1,
    "manual_pa": 0.0,
}

def map_raw_key_to_option(raw_key: str, mode: str, system: str) -> str:
    if not raw_key:
        return ""
    if mode == "pro":
        options = get_hdp_options()
        for opt in options:
            if opt.split(" | ")[0] == raw_key:
                return opt
        # Fallback
        quick_opts = get_quick_options(system)
        for opt in quick_opts:
            if opt.split(" | ")[0] == raw_key:
                return opt
        return raw_key
    else:
        options = get_quick_options(system)
        for opt in options:
            if opt.split(" | ")[0] == raw_key:
                return opt
        return raw_key

VƯƠNG_CAM_SAMPLE = [
    {
        "id": "1",
        "description": "FAL + filter",
        "item_key": "HDP-36",
        "q_m3h": 4536,
        "w_mm": 550,
        "h_mm": 350,
        "d_mm": 0,
        "length_m": 0,
        "qty": 1,
        "manual_pa": 25,
        "note": "Fixed 25 Pa",
    },
    {
        "id": "2",
        "description": "Giảm size",
        "item_key": "HDP-8",
        "q_m3h": 4536,
        "w_mm": 550,
        "h_mm": 350,
        "d_mm": 0,
        "length_m": 0,
        "qty": 1,
        "manual_pa": 1,
        "note": "",
    },
    {
        "id": "3",
        "description": "Tiêu âm 0.8m (×2)",
        "item_key": "HDP-41",
        "q_m3h": 4536,
        "w_mm": 550,
        "h_mm": 350,
        "d_mm": 0,
        "length_m": 0,
        "qty": 1,
        "manual_pa": 32,
        "note": "2×16=32 Pa",
    },
    {
        "id": "4",
        "description": "Vuông → Tròn (×2)",
        "item_key": "HDP-11",
        "q_m3h": 4536,
        "w_mm": 550,
        "h_mm": 350,
        "d_mm": 0,
        "length_m": 0,
        "qty": 1,
        "manual_pa": 2,
        "note": "2×1=2 Pa",
    },
    {
        "id": "5",
        "description": "Giảm size",
        "item_key": "HDP-8",
        "q_m3h": 3024,
        "w_mm": 550,
        "h_mm": 350,
        "d_mm": 0,
        "length_m": 0,
        "qty": 1,
        "manual_pa": 1,
        "note": "",
    },
    {
        "id": "6",
        "description": "Gót giày — nhánh",
        "item_key": "HDP-14",
        "q_m3h": 2268,
        "w_mm": 550,
        "h_mm": 350,
        "d_mm": 0,
        "length_m": 0,
        "qty": 1,
        "manual_pa": 12,
        "note": "",
    },
    {
        "id": "7",
        "description": "Co 90° (×2)",
        "item_key": "HDP-3",
        "q_m3h": 756,
        "w_mm": 350,
        "h_mm": 250,
        "d_mm": 0,
        "length_m": 0,
        "qty": 1,
        "manual_pa": 2,
        "note": "2×1=2 Pa",
    },
    {
        "id": "8",
        "description": "Vuông → Tròn",
        "item_key": "HDP-11",
        "q_m3h": 756,
        "w_mm": 350,
        "h_mm": 250,
        "d_mm": 0,
        "length_m": 0,
        "qty": 1,
        "manual_pa": 1,
        "note": "",
    },
    {
        "id": "9",
        "description": "VCD tròn",
        "item_key": "HDP-30",
        "q_m3h": 756,
        "w_mm": 0,
        "h_mm": 0,
        "d_mm": 250,
        "length_m": 0,
        "qty": 1,
        "manual_pa": 15,
        "note": "",
    },
    {
        "id": "10",
        "description": "Ống mềm 1.3m",
        "item_key": "HDP-48",
        "q_m3h": 756,
        "w_mm": 0,
        "h_mm": 0,
        "d_mm": 250,
        "length_m": 0,
        "qty": 1,
        "manual_pa": 1.5,
        "note": "1.3m × 5 Pa/m",
    },
    {
        "id": "11",
        "description": "Ma sát dọc đường",
        "item_key": "HDP-1",
        "q_m3h": 4536,
        "w_mm": 550,
        "h_mm": 350,
        "d_mm": 0,
        "length_m": 30.3,
        "qty": 1,
        "manual_pa": 0,
        "note": "30.3 m × 1 Pa/m",
    },
]


# ─────────────────────────────────────────────
# State Management
# ─────────────────────────────────────────────


def _init_state():
    """Khởi tạo session state — chỉ chạy 1 lần."""
    defaults = {
        "esp_rows_supply": [],
        "esp_rows_return": [],
        "esp_rows_exhaust": [],
        "esp_mode": "pro",
        "esp_active_sections": ["supply"],
        "esp_floor": 1,
        "esp_temp": 20.0,
        "esp_safety": 1.10,
        "esp_editor_ver_supply": 0,
        "esp_editor_ver_return": 0,
        "esp_editor_ver_exhaust": 0,
        "esp_safety_supply": 1.05,
        "esp_safety_return": 1.05,
        "esp_safety_exhaust": 1.10,
        "esp_cad_scanned_ducts": [],
        "esp_cad_scanned_blocks": [],
        "esp_cad_flat_rows": [],
        "esp_cad_target_system": "supply",
        "esp_cad_solve_method": "manual",
        "esp_cad_q_mode": "total",
        "esp_cad_q_total": 4536.0,
        "esp_cad_q_grille": 756.0,
        "esp_cad_cluster_tolerance": 1000.0,
        "esp_unit_friction": 1.0,
    }

    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v


def _generate_auto_id(section_type: str, floor: int, index: int) -> str:
    prefix = {"supply": "S", "return": "R", "exhaust": "E"}.get(section_type, "X")
    return f"{prefix}{floor}-{index}"


def _sync_ids(section_type: str):
    """Cập nhật lại ID theo thứ tự dòng."""
    key = f"esp_rows_{section_type}"
    floor = st.session_state.esp_floor
    for i, row in enumerate(st.session_state[key]):
        row["id"] = _generate_auto_id(section_type, floor, i + 1)


def _bump_version(section_type: str):
    """Tăng version counter của editor để force reset key."""
    ver_key = f"esp_editor_ver_{section_type}"
    st.session_state[ver_key] = st.session_state.get(ver_key, 0) + 1


# ─────────────────────────────────────────────
# Callbacks
# ─────────────────────────────────────────────


def _cb_add_row(section_type: str):
    key = f"esp_rows_{section_type}"
    new_row = EMPTY_ROW.copy()
    st.session_state[key].append(new_row)
    _sync_ids(section_type)
    _bump_version(section_type)


def _cb_clear_section(section_type: str):
    st.session_state[f"esp_rows_{section_type}"] = []
    _bump_version(section_type)


def _cb_load_sample():
    st.session_state.esp_rows_supply = [r.copy() for r in VƯƠNG_CAM_SAMPLE]
    st.session_state.esp_active_sections = ["supply"]
    _sync_ids("supply")
    _bump_version("supply")


def _cb_clear_all():
    for s in ["supply", "return", "exhaust"]:
        st.session_state[f"esp_rows_{s}"] = []
        _bump_version(s)


def _cb_resync_ids():
    for s in ["supply", "return", "exhaust"]:
        _sync_ids(s)
        _bump_version(s)


def _export_project_json() -> str:
    """Đóng gói toàn bộ dữ liệu ESP vào JSON string."""
    import json
    data = {
        "mode": st.session_state.esp_mode,
        "floor": st.session_state.esp_floor,
        "temp": st.session_state.esp_temp,
        "active_sections": st.session_state.esp_active_sections,
        "sections": {
            "supply": {
                "rows": st.session_state.esp_rows_supply,
                "safety": st.session_state.get("esp_safety_supply", 1.05)
            },
            "return": {
                "rows": st.session_state.esp_rows_return,
                "safety": st.session_state.get("esp_safety_return", 1.05)
            },
            "exhaust": {
                "rows": st.session_state.esp_rows_exhaust,
                "safety": st.session_state.get("esp_safety_exhaust", 1.10)
            }
        }
    }
    return json.dumps(data, ensure_ascii=False, indent=2)


def _import_project_json(file):
    """Khôi phục dữ liệu từ file JSON (Hỗ trợ cả format cũ và mới)."""
    import json
    try:
        file.seek(0)
        data = json.load(file)
        
        st.session_state.esp_mode = data.get("mode", "pro")
        st.session_state.esp_floor = data.get("floor", 1)
        st.session_state.esp_temp = data.get("temp", 20.0)
        
        sections = data.get("sections", {})
        if not sections and "rows" in data:
            sections = {"supply": {"rows": data.get("rows", []), "safety": data.get("safety", 1.05)}}
            st.session_state.esp_active_sections = ["supply"]
        else:
            st.session_state.esp_active_sections = data.get("active_sections", ["supply"])

        for s in ["supply", "return", "exhaust"]:
            sec_data = sections.get(s, {})
            rows = sec_data.get("rows", [])
            
            clean_rows = []
            for r in rows:
                new_r = EMPTY_ROW.copy()
                # Chỉ lấy các key có trong EMPTY_ROW hiện tại để tránh lỗi schema
                new_r.update({k: v for k, v in r.items() if k in EMPTY_ROW})
                clean_rows.append(new_r)
            
            st.session_state[f"esp_rows_{s}"] = clean_rows
            st.session_state[f"esp_safety_{s}"] = sec_data.get("safety", 1.05 if s != "exhaust" else 1.10)
            _bump_version(s)
            _sync_ids(s)
        
        st.toast("✅ Đã khôi phục dữ liệu dự án!", icon="🚀")
        return True
    except Exception as e:
        st.error(f"❌ Lỗi khi đọc file: {str(e)}")
        return False


def _cb_perform_import():
    """Callback xử lý import trước khi widget render."""
    file = st.session_state.get("esp_project_uploader")
    if file:
        _import_project_json(file)


def _cb_editor_changed(section_type: str):
    """Đồng bộ dữ liệu từ editor state vào session_state."""
    ver = st.session_state.get(f"esp_editor_ver_{section_type}", 0)
    editor_key = f"editor_{section_type}_v{ver}"
    editor_state = st.session_state.get(editor_key)

    if editor_state is None:
        return

    key = f"esp_rows_{section_type}"
    rows = [r.copy() for r in st.session_state[key]]

    # Cập nhật các dòng bị sửa
    for idx_str, changes in editor_state.get("edited_rows", {}).items():
        idx = int(idx_str)
        if 0 <= idx < len(rows):
            rows[idx].update(changes)

    # Cập nhật các dòng mới thêm (nếu dùng tính năng native của data_editor)
    for new_row_data in editor_state.get("added_rows", []):
        new_row = EMPTY_ROW.copy()
        new_row.update(new_row_data)
        rows.append(new_row)

    # Xử lý các dòng bị xóa
    deleted = sorted(editor_state.get("deleted_rows", []), reverse=True)
    for idx in deleted:
        if 0 <= idx < len(rows):
            rows.pop(idx)

    st.session_state[key] = rows
    _sync_ids(section_type)

    had_structural = bool(editor_state.get("added_rows")) or bool(
        editor_state.get("deleted_rows")
    )
    if had_structural:
        _bump_version(section_type)


def parse_size_string(size_str: str) -> tuple[float, float, float]:
    """Parse size string like '700x800' or 'Ø250' into (w, h, d)."""
    if not size_str or size_str.strip() == "-":
        return 0.0, 0.0, 0.0
    
    size_str = size_str.strip().lower()
    
    # Try parsing circular first
    if "ø" in size_str or "phi" in size_str or size_str.startswith("ø") or size_str.startswith("d"):
        digits = "".join(c for c in size_str if c.isdigit() or c == ".")
        try:
            return 0.0, 0.0, float(digits)
        except ValueError:
            return 0.0, 0.0, 0.0
            
    # Try parsing rectangular
    for sep in ["x", "*"]:
        if sep in size_str:
            parts = size_str.split(sep)
            if len(parts) >= 2:
                w_str = "".join(c for c in parts[0] if c.isdigit() or c == ".")
                h_str = "".join(c for c in parts[1] if c.isdigit() or c == ".")
                try:
                    return float(w_str), float(h_str), 0.0
                except ValueError:
                    pass
                    
    # Fallback as circular
    digits = "".join(c for c in size_str if c.isdigit() or c == ".")
    if digits:
        try:
            return 0.0, 0.0, float(digits)
        except ValueError:
            pass
            
    return 0.0, 0.0, 0.0


def _cb_cad_flat_editor_changed():
    """Callback syncs changes from the Flat Scan editor back to session state."""
    editor_state = st.session_state.get("cad_flat_editor")
    if editor_state is None:
        return
    
    rows = [r.copy() for r in st.session_state.get("esp_cad_flat_rows", [])]
    
    # 1. Edits
    for idx_str, changes in editor_state.get("edited_rows", {}).items():
        idx = int(idx_str)
        if 0 <= idx < len(rows):
            if "size_str" in changes:
                w, h, d = parse_size_string(changes["size_str"])
                changes["w_mm"] = w
                changes["h_mm"] = h
                changes["d_mm"] = d
            rows[idx].update(changes)
            
    # 2. Additions
    for new_row_data in editor_state.get("added_rows", []):
        new_row = {
            "system": "supply",
            "description": "Cấu kiện mới",
            "item_key": "",
            "raw_key": "",
            "size_str": "-",
            "w_mm": 0.0,
            "h_mm": 0.0,
            "d_mm": 0.0,
            "length_m": 0.0,
            "qty": 1,
            "layer": "Manual Input",
            "note": "Added manually"
        }
        if "size_str" in new_row_data:
            w, h, d = parse_size_string(new_row_data["size_str"])
            new_row_data["w_mm"] = w
            new_row_data["h_mm"] = h
            new_row_data["d_mm"] = d
            
        new_row.update(new_row_data)
        rows.append(new_row)
        
    # 3. Deletions
    deleted = sorted(editor_state.get("deleted_rows", []), reverse=True)
    for idx in deleted:
        if 0 <= idx < len(rows):
            rows.pop(idx)
            
    st.session_state.esp_cad_flat_rows = rows


# ─────────────────────────────────────────────
# UI Helpers
# ─────────────────────────────────────────────


def _status_box(label, value, unit="", color="#00d4ff"):
    return f"""<div style="background:#1a1c24;padding:12px 16px;border-radius:10px;
border-left:4px solid {color};margin-bottom:8px;">
<span style="color:#aaa;font-size:0.78rem;text-transform:uppercase;letter-spacing:.04em">{label}</span><br/>
<span style="color:{color};font-size:1.3rem;font-weight:bold">{value}</span>
<span style="color:#888;font-size:0.9rem"> {unit}</span></div>"""


def _big_result_box(label, value, unit, color="#00d4ff"):
    return f"""<div style="background:linear-gradient(135deg,#1a1c24,#12141d);
padding:20px 24px;border-radius:14px;border:2px solid {color};
box-shadow:0 0 24px {color}44;text-align:center;margin-top:8px;">
<p style="color:#aaa;margin:0;font-size:0.85rem;text-transform:uppercase;letter-spacing:.06em">{label}</p>
<p style="color:{color};font-size:2.8rem;font-weight:800;margin:4px 0">{value}</p>
<p style="color:#888;margin:0;font-size:0.9rem">{unit}</p></div>"""


# ─────────────────────────────────────────────
# Section Renderer
# ─────────────────────────────────────────────


def render_section(section_type: str) -> dict:
    labels = {
        "supply": "CẤP GIÓ (S)",
        "return": "HỒI GIÓ (R)",
        "exhaust": "THẢI GIÓ (E)",
    }
    colors = {"supply": "#2ecc71", "return": "#f1c40f", "exhaust": "#e74c3c"}
    key = f"esp_rows_{section_type}"
    ver = st.session_state.get(f"esp_editor_ver_{section_type}", 0)
    editor_key = f"editor_{section_type}_v{ver}"
    mode = st.session_state.esp_mode

    with st.expander(f"📦 BẢNG NHẬP LIỆU: {labels[section_type]}", expanded=True):
        tb1, tb2, tb3 = st.columns([1, 1, 4])
        with tb1:
            st.button(
                "➕ Thêm dòng",
                key=f"btn_add_{section_type}_{ver}",
                on_click=_cb_add_row,
                args=(section_type,),
                use_container_width=True,
            )
        with tb2:
            st.button(
                "🗑️ Xóa section",
                key=f"btn_clr_{section_type}_{ver}",
                on_click=_cb_clear_section,
                args=(section_type,),
                use_container_width=True,
                type="secondary",
            )
        with tb3:
            st.number_input(
                "🛡️ Hệ số an toàn (Safety Factor)",
                min_value=1.0,
                max_value=2.0,
                step=0.01,
                key=f"esp_safety_{section_type}",
            )

        if mode == "pro":
            item_options = [""] + get_hdp_options()
        else:
            item_options = [""] + get_quick_options(section_type)

        rows = st.session_state[key]
        if rows:
            df_input = pd.DataFrame(rows)
            for col, default in EMPTY_ROW.items():
                if col not in df_input.columns:
                    df_input[col] = default
            df_input = df_input[list(EMPTY_ROW.keys())]
        else:
            df_input = pd.DataFrame(columns=list(EMPTY_ROW.keys()))

        col_config = {
            "id": st.column_config.TextColumn("ID", width="small", disabled=True),
            "description": st.column_config.TextColumn(
                "Mô tả / Hạng mục", width="medium"
            ),
            "item_key": st.column_config.SelectboxColumn(
                "Phụ kiện (DB)", options=item_options, width="large"
            ),
            "q_m3h": st.column_config.NumberColumn(
                "Q (m³/h)", format="%.0f", min_value=0
            ),
            "w_mm": st.column_config.NumberColumn("W (mm)", format="%.0f", min_value=0),
            "h_mm": st.column_config.NumberColumn("H (mm)", format="%.0f", min_value=0),
            "d_mm": st.column_config.NumberColumn("D (mm)", format="%.0f", min_value=0),
            "length_m": st.column_config.NumberColumn(
                "L (m)", format="%.1f", min_value=0
            ),
            "qty": st.column_config.NumberColumn("SL", min_value=1, step=1),
            "manual_pa": st.column_config.NumberColumn(
                "Pa (thủ công)", format="%.1f", min_value=0
            ),
        }

        st.data_editor(
            df_input,
            column_config=col_config,
            num_rows="dynamic",
            hide_index=True,
            use_container_width=True,
            key=editor_key,
            on_change=_cb_editor_changed,
            args=(section_type,),
        )

        current_rows = st.session_state[key]
        safe_rows = []
        for r in current_rows:
            safe_r = {}
            for k, v in r.items():
                if isinstance(v, float) and (v != v):
                    safe_r[k] = EMPTY_ROW.get(k, 0)
                elif v is None:
                    safe_r[k] = EMPTY_ROW.get(k, 0)
                else:
                    safe_r[k] = v
            safe_rows.append(safe_r)

        if not safe_rows:
            return {
                "rows": [],
                "total_friction_pa": 0,
                "total_local_pa": 0,
                "subtotal_pa": 0,
                "safety_factor": 1.0,
                "design_esp_pa": 0,
            }

        safety = st.session_state.get(f"esp_safety_{section_type}", 1.05)
        res = calculate_table(
            rows=safe_rows,
            mode=mode,
            system=section_type,
            safety_factor=safety,
            rho=calc_air_density(st.session_state.esp_temp),
            unit_friction=st.session_state.get("esp_unit_friction", 1.0),
        )

        c1, c2 = st.columns([2, 1])
        with c1:
            if res["rows"]:
                calc_df = pd.DataFrame(res["rows"])[
                    ["id", "final_description", "q_m3h", "velocity_ms", "total_pa", "warning"]
                ]
                calc_df.columns = ["ID", "Hạng mục / Phụ kiện", "Q (m³/h)", "V (m/s)", "Tổng (Pa)", "⚠️"]
                st.dataframe(
                    calc_df, use_container_width=True, hide_index=True, height=200
                )
        with c2:
            st.markdown(
                _status_box(
                    f"Sub-total {labels[section_type]}",
                    f"{res['subtotal_pa']:.2f}",
                    "Pa",
                    colors[section_type],
                ),
                unsafe_allow_html=True,
            )


    return res


# ─────────────────────────────────────────────
# Excel Export
# ─────────────────────────────────────────────


def _export_excel_v3(merged_rows: list[dict], summary: dict) -> bytes:
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    from openpyxl.utils import get_column_letter

    wb = Workbook()
    ws = wb.active
    ws.title = "ESP Calculation"

    thin = Side(style="thin", color="AAAAAA")
    border = Border(left=thin, right=thin, top=thin, bottom=thin)
    BLUE_HEADER = PatternFill("solid", fgColor="1F3864")
    ORANGE_FILL = PatternFill("solid", fgColor="F4B942")
    header_font = Font(name="Calibri", bold=True, size=9, color="FFFFFF")
    center_align = Alignment(horizontal="center", vertical="center", wrap_text=True)

    ws.merge_cells("A1:M1")
    ws["A1"] = "HVAC SYSTEM PRESSURE LOSS CALCULATION"
    ws["A1"].font = Font(name="Calibri", bold=True, size=16, color="FF0000")
    ws["A1"].alignment = center_align

    headers = [
        "No.",
        "ID",
        "Description",
        "Q (m3/h)",
        "W (mm)",
        "H (mm)",
        "D (mm)",
        "V (m/s)",
        "Pa/m",
        "L (m)",
        "Fric. (Pa)",
        "Local (Pa)",
        "Total (Pa)",
    ]
    for i, h in enumerate(headers, 1):
        cell = ws.cell(4, i, h)
        cell.fill = BLUE_HEADER
        cell.font = header_font
        cell.alignment = center_align
        cell.border = border
        ws.column_dimensions[get_column_letter(i)].width = 10 if i != 3 else 30

    curr_row = 5
    row_no = 0
    for r in merged_rows:
        if r.get("is_header"):
            ws.merge_cells(f"A{curr_row}:M{curr_row}")
            cell = ws.cell(curr_row, 1, r["title"])
            cell.fill = ORANGE_FILL
            cell.font = Font(bold=True)
            cell.alignment = Alignment(horizontal="left")
            curr_row += 1
            continue

        row_no += 1
        vals = [
            row_no,
            r.get("id"),
            r.get("final_description"),
            r.get("q_m3h"),
            r.get("w_mm"),
            r.get("h_mm"),
            r.get("d_mm"),
            r.get("velocity_ms"),
            r.get("dp_per_m"),
            r.get("length_m"),
            r.get("friction_pa"),
            r.get("local_pa"),
            r.get("total_pa"),
        ]
        for i, v in enumerate(vals, 1):
            cell = ws.cell(curr_row, i, v)
            cell.border = border
            cell.font = Font(size=9)
            cell.alignment = center_align
        curr_row += 1

    curr_row += 1
    sum_labels = [
        ("TOTAL FRICTION LOSS:", summary["total_friction_pa"]),
        ("TOTAL LOCAL LOSS:", summary["total_local_pa"]),
        ("SUB-TOTAL LOSS:", summary["subtotal_pa"]),
        (f"SAFETY FACTOR (×{summary['safety_factor']}):", summary["safety_factor"]),
        ("DESIGN ESP (Pa):", summary["design_esp_pa"]),
    ]
    for label, val in sum_labels:
        ws.cell(curr_row, 11, label).font = Font(bold=True)
        ws.cell(curr_row, 13, val).font = Font(bold=True)
        curr_row += 1

    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return buf.read()


# ─────────────────────────────────────────────
# MAIN RENDER
# ─────────────────────────────────────────────


def render_esp_calculator():
    _init_state()

    st.markdown(
        """
    <h2 style="margin-bottom:0">⚡ ESP Calculator — Professional Edition v4.0</h2>
    <p style="color:#888;margin-top:4px;font-size:0.9rem">
        Tính toán áp suất tĩnh ngoài (External Static Pressure) — Mode Quick &amp; Pro<br>
        <span style="color:#2ecc71;font-size:0.8rem">✅ v4.0: Fix triệt để flicker/data loss — on_change callback pattern</span>
    </p>""",
        unsafe_allow_html=True,
    )

    with st.container(border=True):
        g1, g2, g3, g4, g5, g6 = st.columns([1.5, 1.2, 0.7, 0.9, 1.2, 1.0])
        with g1:
            st.multiselect(
                "📂 Hệ thống hiển thị",
                ["supply", "return", "exhaust"],
                default=st.session_state.esp_active_sections,
                format_func=lambda x: {
                    "supply": "🔵 Gió Cấp (S)",
                    "return": "🟡 Gió Hồi (R)",
                    "exhaust": "🔴 Gió Thải (E)",
                }[x],
                key="esp_active_sections",
            )
        with g2:
            st.selectbox(
                "⚙️ Chế độ tính",
                ["pro", "quick"],
                index=0 if st.session_state.esp_mode == "pro" else 1,
                format_func=lambda x: {
                    "pro": "🔬 Pro (HDP/ASHRAE)",
                    "quick": "⚡ Quick (Vương Cam)",
                }[x],
                key="esp_mode",
            )
        with g3:
            st.number_input(
                "🏢 Tầng", min_value=1, max_value=100, step=1, key="esp_floor"
            )
        with g4:
            st.number_input(
                "🌡️ Nhiệt độ (°C)",
                value=st.session_state.esp_temp,
                step=1.0,
                key="esp_temp",
            )
        with g5:
            st.number_input(
                "📏 Ma sát ống thẳng (Pa/m)",
                min_value=0.1,
                max_value=10.0,
                value=st.session_state.esp_unit_friction,
                step=0.1,
                key="esp_unit_friction",
                help="Trở lực ma sát cố định trên 1 mét ống thẳng rigid (Pa/m) áp dụng cho cả Mode Quick & Pro."
            )
        with g6:
            st.info("💡 Chỉnh SF riêng cho từng bảng bên dưới.")

    col_l1, col_l2, col_c = st.columns([1.5, 1, 2])
    with col_l1:
        st.button(
            "📋 Load mẫu Vương Cam (~130 Pa)",
            on_click=_cb_load_sample,
            use_container_width=True,
        )
    with col_l2:
        st.button(
            "🔄 Đánh số lại ID", on_click=_cb_resync_ids, use_container_width=True
        )
    with col_c:
        st.button(
            "🗑️ Xóa sạch tất cả",
            on_click=_cb_clear_all,
            type="secondary",
            use_container_width=True,
        )

    # --- PROJECT MANAGEMENT AREA ---
    with st.expander("💾 QUẢN LÝ DỰ ÁN (Tránh mất dữ liệu)", expanded=False):
        c_save, c_load = st.columns(2)
        with c_save:
            st.markdown("##### 📤 Xuất dữ liệu")
            json_str = _export_project_json()
            st.download_button(
                "💾 Tải file dự án (.json)",
                data=json_str,
                file_name=f"ESP_Project_Floor_{st.session_state.esp_floor}.json",
                mime="application/json",
                use_container_width=True,
                help="Lưu lại để không bị mất dữ liệu khi đổi tab hoặc tắt trình duyệt."
            )
        with c_load:
            st.markdown("##### 📥 Nhập dữ liệu")
            uploaded_file = st.file_uploader("Chọn file .json đã lưu", type=["json"], key="esp_project_uploader")
            if uploaded_file is not None:
                st.button(
                    "🚀 Khôi phục dữ liệu ngay",
                    use_container_width=True,
                    type="primary",
                    on_click=_cb_perform_import
                )
    # -------------------------------

    # --- AUTOCAD INTEGRATION AREA ---
    with st.expander("🔌 NHẬP DỮ LIỆU TỪ AUTOCAD (BẢN VẼ SỐ)", expanded=False):
        bridge = AutoCADBridge()
        is_connected = bridge.connect()
        
        # Connection status banner
        if is_connected:
            st.success("🟢 Kết nối AutoCAD thành công! Sẵn sàng quét đối tượng chọn vẽ.", icon="✅")
        else:
            st.warning("⚠️ Không tìm thấy AutoCAD đang chạy qua giao diện COM. Chế độ đọc file dự phòng khả dụng.", icon="⚡")
            
        c_scan, c_file = st.columns(2)
        with c_scan:
            scan_clicked = st.button("🔍 Quét đối tượng đang chọn trên CAD", use_container_width=True, type="primary", disabled=not is_connected)
            if scan_clicked:
                with st.spinner("Đang kết nối & quét bản vẽ..."):
                    handles = bridge.get_selected_handles()
                    parsed = bridge.scan_entities(handles)
                    matched_ducts = bridge.match_sizes_by_proximity(parsed)
                    st.session_state.esp_cad_scanned_ducts = matched_ducts
                    st.session_state.esp_cad_scanned_blocks = parsed["blocks"]
                    st.session_state.esp_cad_flat_rows = []
                    st.toast(f"✅ Đã quét thành công {len(matched_ducts)} đối tượng ống gió!")
                    st.rerun()
                    
        with c_file:
            file_clicked = st.button("📂 Quét từ file selected_handles.txt", use_container_width=True)
            if file_clicked:
                with st.spinner("Đang đọc handles và truy vấn CAD..."):
                    import os
                    fallback_path = os.path.join("d:/01.ANTIGRAVITY_SKILLS/05_MEP", "scratch", "selected_handles.txt")
                    if os.path.exists(fallback_path):
                        with open(fallback_path, "r", encoding="utf-8") as f:
                            handles = [line.strip() for line in f if line.strip()]
                        parsed = bridge.scan_entities(handles)
                        matched_ducts = bridge.match_sizes_by_proximity(parsed)
                        st.session_state.esp_cad_scanned_ducts = matched_ducts
                        st.session_state.esp_cad_scanned_blocks = parsed["blocks"]
                        st.session_state.esp_cad_flat_rows = []
                        st.toast(f"✅ Đọc thành công {len(matched_ducts)} đối tượng từ file lưu tạm!")
                        st.rerun()
                    else:
                        st.error("Không tìm thấy file scratch/selected_handles.txt!")

        # Scanned Results Summary & Critical Path Tracing
        if st.session_state.esp_cad_scanned_ducts:
            ducts = st.session_state.esp_cad_scanned_ducts
            blocks = st.session_state.esp_cad_scanned_blocks
            
            # Show nice metrics
            s1, s2, s3 = st.columns(3)
            s1.metric("Tổng đối tượng", len(ducts))
            s2.metric("Ống thẳng/Côn thu", sum(1 for d in ducts if d["type"] in ["RECT_DUCT", "TRANSITION"]))
            s3.metric("Ống mềm & Co cút", sum(1 for d in ducts if d["type"] in ["FLEX_DUCT", "ELBOW"]))
            
            st.markdown("---")
            st.markdown("#### 🏁 Dò Tìm Đường Tổn Thất Bất Lợi Nhất (Critical Path)")
            
            # Target System Selector & Flow Config
            c_sys, c_method, c_mode_sel = st.columns([1, 1.2, 1])
            with c_sys:
                st.selectbox(
                    "Hệ thống tính:",
                    ["supply", "return", "exhaust"],
                    index=["supply", "return", "exhaust"].index(st.session_state.esp_cad_target_system),
                    format_func=lambda x: {
                        "supply": "🔵 Gió Cấp (Supply)",
                        "return": "🟡 Gió Hồi (Return)",
                        "exhaust": "🔴 Gió Thải (Exhaust)"
                    }[x],
                    key="esp_cad_target_system"
                )
            with c_method:
                st.selectbox(
                    "📍 Phương pháp dựng tuyến:",
                    ["manual", "auto", "flat"],
                    index=["manual", "auto", "flat"].index(st.session_state.get("esp_cad_solve_method", "manual")),
                    format_func=lambda x: {
                        "manual": "📍 Tuyến ống chỉ định (Chỉ cấu kiện chọn)",
                        "auto": "🤖 Tự động tìm đường bất lợi (DFS)",
                        "flat": "📋 Quét phẳng danh sách gom nhóm (Flat Scan Mode)"
                    }[x],
                    key="esp_cad_solve_method",
                    help="Manual: Dựng chuỗi tuyến ống được chọn. Auto: Thuật toán DFS tìm đường đi dài nhất. Flat: Gom nhóm toàn bộ cấu kiện được chọn theo Layer hệ thống."
                )
            with c_mode_sel:
                st.selectbox(
                    "Phương thức tính lưu lượng:",
                    ["total", "grille"],
                    index=["total", "grille"].index(st.session_state.esp_cad_q_mode),
                    format_func=lambda x: "Tổng hệ thống (Q_total)" if x == "total" else "Từng miệng gió (Q_grille)",
                    key="esp_cad_q_mode"
                )
                
            c_flow_input, c_tol_input = st.columns([1, 1])
            with c_flow_input:
                if st.session_state.esp_cad_q_mode == "total":
                    st.number_input(
                        "Tổng lưu lượng hệ thống (m³/h):",
                        min_value=100.0,
                        max_value=100000.0,
                        value=st.session_state.esp_cad_q_total,
                        step=100.0,
                        key="esp_cad_q_total"
                    )
                else:
                    st.number_input(
                        "Lưu lượng mỗi miệng gió (m³/h):",
                        min_value=10.0,
                        max_value=5000.0,
                        value=st.session_state.esp_cad_q_grille,
                        step=50.0,
                        key="esp_cad_q_grille"
                    )
            with c_tol_input:
                st.number_input(
                    "Dung sai ghép nối nút CAD (mm):",
                    min_value=50.0,
                    max_value=5000.0,
                    value=st.session_state.esp_cad_cluster_tolerance,
                    step=50.0,
                    key="esp_cad_cluster_tolerance",
                    help="Khoảng cách tối đa để tự động ghép nối các cấu kiện bị đứt đoạn hoặc hở trên CAD (Ví dụ: 1000mm)."
                )
            
            # Run Solver
            solver = DuctTopologySolver(ducts, blocks)
            target_sys = st.session_state.esp_cad_target_system

            # Auto-detection of system helper based on layer name
            def get_system_by_layer(layer: str) -> str:
                layer_lower = str(layer).lower()
                if "fresh" in layer_lower or "fad" in layer_lower:
                    return "fresh"
                if "supply" in layer_lower or "sad" in layer_lower:
                    return "supply"
                if "return" in layer_lower or "rad" in layer_lower:
                    return "return"
                if "exhaust" in layer_lower or "ead" in layer_lower:
                    return "exhaust"
                return target_sys

            if st.session_state.get("esp_cad_solve_method", "manual") == "flat":
                # Check if st.session_state.esp_cad_flat_rows is empty, if so, compile it!
                if not st.session_state.get("esp_cad_flat_rows"):
                    flat_rows = []
                    
                    from utils.cad_bridge import sort_all_entities_geographically
                    sorted_entities = sort_all_entities_geographically(ducts, blocks, threshold=5000.0)
                    
                    # Process entities in geographical topological order
                    for ent in sorted_entities:
                        layer = ent.get("layer", "Unknown")
                        sys_type = get_system_by_layer(layer)
                        table_sys = sys_type if sys_type in ["supply", "return", "exhaust"] else "supply"
                        
                        fitting_key = ""
                        desc = ""
                        qty = ent.get("qty", 1)
                        length_m = ent.get("length_m", 0.0)
                        
                        if ent["entity_type"] == "duct":
                            d = ent
                            w = d.get("w_mm", 0.0)
                            h = d.get("h_mm", 0.0)
                            d_circ = d.get("d_mm", 0.0)
                            dtype = d.get("type", "UNKNOWN")
                            
                            if dtype == "FLEX_DUCT":
                                fitting_key = "ong_mem_pa_per_m"
                                desc = f"Ống mềm Ø{d_circ:.0f}"
                                qty = 1
                            elif dtype == "BOOT":
                                if table_sys == "supply":
                                    fitting_key = "got_giay_nhanh"
                                else:
                                    fitting_key = "got_giay_nhanh_30_50pct"
                                desc = "Gót giày - hướng ống nhánh"
                                qty = 1
                                length_m = 0.0
                            elif dtype == "ELBOW":
                                fitting_key = "co_90_bk_cong"
                                desc = "Co 90° bán kính cong"
                                length_m = 0.0
                            elif dtype == "TRANSITION":
                                fitting_key = "giam_size"
                                desc = "Giảm size / Côn thu"
                                length_m = 0.0
                            elif dtype == "PLENUM":
                                dim_long = max(w, h)
                                if dim_long >= 1000:
                                    fitting_key = "tieu_am_chuan_05m"
                                    desc = f"Hộp tiêu âm chuẩn - dài {dim_long/1000:.1f}m"
                                    qty = 2 if dim_long >= 2400 else 1
                                    length_m = 0.0
                                else:
                                    fitting_key = "tieu_am_chuan_05m"
                                    desc = f"Hộp box tiêu âm {w:.0f}x{h:.0f}"
                                    qty = 1
                                    length_m = 0.0
                            elif dtype == "RECT_DUCT":
                                fitting_key = "straight_duct"
                                desc = f"Ống thẳng {w:.0f}x{h:.0f}" if d_circ == 0 else f"Ống thẳng tròn Ø{d_circ:.0f}"
                                qty = 1
                            else:
                                fitting_key = "straight_duct"
                                desc = f"Ống thẳng {w:.0f}x{h:.0f}"
                                qty = 1
                            
                            ui_item_key = map_raw_key_to_option(fitting_key, st.session_state.esp_mode, table_sys)
                            
                            size_str = f"{w:.0f}x{h:.0f}" if d_circ == 0 else f"Ø{d_circ:.0f}"
                            if w == 0 and d_circ == 0:
                                size_str = "-"
                                
                            flat_rows.append({
                                "system": sys_type,
                                "description": desc,
                                "item_key": ui_item_key,
                                "raw_key": fitting_key,
                                "w_mm": w,
                                "h_mm": h,
                                "d_mm": d_circ,
                                "size_str": size_str,
                                "length_m": round(length_m, 2),
                                "qty": qty,
                                "layer": layer,
                                "note": f"CAD Layer: {layer}"
                            })
                            
                        elif ent["entity_type"] == "block":
                            b = ent
                            name_lower = b.get("name", "").lower()
                            qty = 1
                            
                            if "quat" in name_lower or "fan" in name_lower or "ahu" in name_lower or "fcu" in name_lower:
                                if table_sys == "supply":
                                    fitting_key = "louver_tuoi_filter"
                                    desc = f"Louver tươi + Filter ({b['name']})"
                                else:
                                    fitting_key = "louver_thai_lcct"
                                    desc = f"Louver thải + LCCT ({b['name']})"
                            elif "vcd" in name_lower or "damper" in name_lower:
                                fitting_key = "vcd_vuong_100"
                                desc = f"Van chỉnh lưu lượng VCD ({b['name']})"
                            elif "grill" in name_lower or "diffuser" in name_lower or "g600" in name_lower or "d450" in name_lower or "g550" in name_lower:
                                fitting_key = "mieng_gio_obd"
                                desc = f"Miệng gió kèm OBD ({b['name']})"
                            elif "louver" in name_lower or "louver_tuoi" in name_lower:
                                if table_sys == "supply":
                                    fitting_key = "louver_tuoi_filter"
                                    desc = "Louver tươi + Filter"
                                else:
                                    fitting_key = "louver_thai_lcct"
                                    desc = "Louver thải + LCCT"
                            elif "filter" in name_lower:
                                fitting_key = "louver_tuoi_filter"
                                desc = "Filter / Lưới lọc"
                            else:
                                continue
                                
                            ui_item_key = map_raw_key_to_option(fitting_key, st.session_state.esp_mode, table_sys)
                            
                            flat_rows.append({
                                "system": sys_type,
                                "description": desc,
                                "item_key": ui_item_key,
                                "raw_key": fitting_key,
                                "w_mm": 0.0,
                                "h_mm": 0.0,
                                "d_mm": 0.0,
                                "size_str": "-",
                                "length_m": 0.0,
                                "qty": qty,
                                "layer": layer,
                                "note": f"Block: {b['name']} | Layer: {layer}"
                            })
                    
                    st.session_state.esp_cad_flat_rows = flat_rows
                
                flat_rows = st.session_state.esp_cad_flat_rows
                if flat_rows:
                    st.info(f"💡 Đã quét phẳng và phân nhóm thành công **{len(flat_rows)} cấu kiện** dựa trên Layer. Bạn có thể chỉnh sửa trực tiếp hoặc xóa bớt rác dưới đây:")
                    
                    # Display preview dataframe using st.data_editor
                    df_input = pd.DataFrame(flat_rows)
                    visible_cols = ["system", "description", "item_key", "size_str", "length_m", "qty", "layer"]
                    for col in visible_cols:
                        if col not in df_input.columns:
                            df_input[col] = ""
                    df_input = df_input[visible_cols]
                    
                    item_options = [""] + list(set(
                        get_hdp_options() + 
                        get_quick_options("supply") + 
                        get_quick_options("return") + 
                        get_quick_options("exhaust")
                    ))
                    
                    col_config = {
                        "system": st.column_config.SelectboxColumn(
                            "Hệ thống",
                            options=["supply", "return", "exhaust", "fresh"],
                            width="small"
                        ),
                        "description": st.column_config.TextColumn(
                            "Tên thiết bị/Ống", width="medium"
                        ),
                        "item_key": st.column_config.SelectboxColumn(
                            "Phụ kiện (Database)", options=item_options, width="large"
                        ),
                        "size_str": st.column_config.TextColumn(
                            "Kích thước", width="small"
                        ),
                        "length_m": st.column_config.NumberColumn(
                            "Dài L (m)", format="%.2f", min_value=0.0
                        ),
                        "qty": st.column_config.NumberColumn(
                            "SL (Cái)", min_value=1, step=1
                        ),
                        "layer": st.column_config.TextColumn(
                            "CAD Layer", width="medium", disabled=True
                        ),
                    }
                    
                    st.data_editor(
                        df_input,
                        column_config=col_config,
                        num_rows="dynamic",
                        hide_index=True,
                        use_container_width=True,
                        key="cad_flat_editor",
                        on_change=_cb_cad_flat_editor_changed
                    )
                    
                    # Distribution buttons
                    c_dist1, c_dist2 = st.columns(2)
                    with c_dist1:
                        distribute_clicked = st.button("🚀 Tự động phân phối & Đổ vào các bảng tính (S, R, E)", type="primary", use_container_width=True)
                        if distribute_clicked:
                            # Clear target states first
                            st.session_state.esp_rows_supply = []
                            st.session_state.esp_rows_return = []
                            st.session_state.esp_rows_exhaust = []
                            
                            qty_supply = 0
                            qty_return = 0
                            qty_exhaust = 0
                            
                            for r in st.session_state.esp_cad_flat_rows:
                                row_data = {
                                    "id": "",
                                    "description": r["description"],
                                    "item_key": r["item_key"],
                                    "q_m3h": 0.0,  # Prefill flow rate with 0.0 as requested
                                    "w_mm": r["w_mm"],
                                    "h_mm": r["h_mm"],
                                    "d_mm": r["d_mm"],
                                    "length_m": r["length_m"],
                                    "qty": r["qty"],
                                    "manual_pa": 0.0,
                                }
                                if r["system"] in ["supply", "fresh"]:
                                    st.session_state.esp_rows_supply.append(row_data)
                                    qty_supply += 1
                                elif r["system"] == "return":
                                    st.session_state.esp_rows_return.append(row_data)
                                    qty_return += 1
                                elif r["system"] == "exhaust":
                                    st.session_state.esp_rows_exhaust.append(row_data)
                                    qty_exhaust += 1
                                    
                            for s in ["supply", "return", "exhaust"]:
                                _sync_ids(s)
                                _bump_version(s)
                            st.toast(f"✅ Đã phân phối thành công: Cấp (+{qty_supply}), Hồi (+{qty_return}), Thải (+{qty_exhaust})!")
                            st.rerun()
                            
                    with c_dist2:
                        force_import_clicked = st.button(f"📥 Đổ tất cả cấu kiện vào bảng {target_sys.upper()} (Ghi đè)", use_container_width=True)
                        if force_import_clicked:
                            st.session_state[f"esp_rows_{target_sys}"] = []
                            qty_added = 0
                            for r in st.session_state.esp_cad_flat_rows:
                                row_data = {
                                    "id": "",
                                    "description": r["description"],
                                    "item_key": r["item_key"],
                                    "q_m3h": 0.0,  # Prefill flow rate with 0.0 as requested
                                    "w_mm": r["w_mm"],
                                    "h_mm": r["h_mm"],
                                    "d_mm": r["d_mm"],
                                    "length_m": r["length_m"],
                                    "qty": r["qty"],
                                    "manual_pa": 0.0,
                                }
                                st.session_state[f"esp_rows_{target_sys}"].append(row_data)
                                qty_added += 1
                                
                            _sync_ids(target_sys)
                            _bump_version(target_sys)
                            st.toast(f"✅ Đã đổ thành công {qty_added} cấu kiện vào bảng tính {target_sys.upper()}!")
                            st.rerun()
                else:
                    st.error("Không tìm thấy cấu kiện nào hợp lệ trong danh sách chọn! Hãy kiểm tra các đối tượng được chọn trên CAD.")
            else:
                if st.session_state.get("esp_cad_solve_method", "manual") == "manual":
                    traced_rows, total_pa = solver.solve_selected_route(
                        system=target_sys,
                        q_mode=st.session_state.esp_cad_q_mode,
                        q_total=st.session_state.esp_cad_q_total,
                        q_grille=st.session_state.esp_cad_q_grille,
                        cluster_tolerance=st.session_state.esp_cad_cluster_tolerance,
                        unit_friction=st.session_state.esp_unit_friction
                    )
                else:
                    traced_rows, total_pa = solver.solve_critical_path(
                        system=target_sys,
                        q_mode=st.session_state.esp_cad_q_mode,
                        q_total=st.session_state.esp_cad_q_total,
                        q_grille=st.session_state.esp_cad_q_grille,
                        cluster_tolerance=st.session_state.esp_cad_cluster_tolerance,
                        unit_friction=st.session_state.esp_unit_friction
                    )
                
                if traced_rows:
                    st.info(f"💡 Đã phát hiện và tự động dựng thành công đường đi bất lợi nhất: **{len(traced_rows)} cấu kiện**, Tổng tổn thất: **{total_pa:.2f} Pa** (Chưa tính SF).")
                    
                    # Display interactive preview dataframe
                    preview_data = []
                    for i, r in enumerate(traced_rows):
                        size_str = f"{r['w_mm']:.0f}x{r['h_mm']:.0f}" if r["d_mm"] == 0 else f"Ø{r['d_mm']:.0f}"
                        preview_data.append({
                            "STT": i + 1,
                            "Cấu kiện": r["description"],
                            "Kích thước": size_str,
                            "Lưu lượng Q (m³/h)": r["q_m3h"],
                            "Chiều dài L (m)": r["length_m"],
                            "Mã Fitting": r["item_key"],
                            "Ghi chú": r["note"]
                        })
                    st.dataframe(pd.DataFrame(preview_data), use_container_width=True, hide_index=True)
                    
                    # Action Button to overwrite system state
                    import_clicked = st.button(f"🚀 Đổ đường bất lợi nhất vào bảng tính {target_sys.upper()}", type="primary", use_container_width=True)
                    if import_clicked:
                        st.session_state[f"esp_rows_{target_sys}"] = traced_rows
                        _sync_ids(target_sys)
                        _bump_version(target_sys)
                        st.toast(f"✅ Đã đổ thành công {len(traced_rows)} dòng vào bảng tính {target_sys.upper()}!")
                        st.rerun()
                else:
                    st.error("Không tìm thấy đường đi khả thi nối từ Quạt (Fan) đến Miệng gió (Grille). Hãy kiểm tra lại tính liên thông của bản vẽ vẽ trên CAD!")


    results_map = {}
    for section in st.session_state.esp_active_sections:
        results_map[section] = render_section(section)

    st.markdown("---")
    st.markdown("### 🏁 TỔNG HỢP CỘT ÁP HỆ THỐNG")

    total_friction = sum(r["total_friction_pa"] for r in results_map.values())
    total_local = sum(r["total_local_pa"] for r in results_map.values())
    subtotal = sum(r["subtotal_pa"] for r in results_map.values())
    design_esp = sum(r["design_esp_pa"] for r in results_map.values())

    c1, c2, c3, c4 = st.columns([1, 1, 1, 1.5])
    c1.markdown(
        _status_box("Tổng ma sát", f"{total_friction:.2f}", "Pa", "#2ecc71"),
        unsafe_allow_html=True,
    )
    c2.markdown(
        _status_box("Tổng cục bộ", f"{total_local:.2f}", "Pa", "#e67e22"),
        unsafe_allow_html=True,
    )
    c3.markdown(
        _status_box("Sub-total", f"{subtotal:.2f}", "Pa", "#9b59b6"),
        unsafe_allow_html=True,
    )

    label = "DESIGN ESP (Chọn quạt)"
    if "supply" in results_map and "return" in results_map:
        label = "TỔNG CỘT ÁP AHU (S+R)"
    c4.markdown(
        _big_result_box(label, f"{design_esp:.2f}", "Pa"), unsafe_allow_html=True
    )

    st.markdown("---")
    if st.button(
        "📊 Xuất báo cáo Excel (Gộp các hệ)", type="primary", use_container_width=True
    ):
        full_computed_rows = []
        for s in ["supply", "return", "exhaust"]:
            if s in results_map and results_map[s]["rows"]:
                full_computed_rows.append(
                    {"is_header": True, "title": s.upper() + " AIR DUCT"}
                )
                full_computed_rows.extend(results_map[s]["rows"])

        eff_safety = round(design_esp / subtotal, 3) if subtotal > 0 else 1.0
        global_summary = {
            "total_friction_pa": total_friction,
            "total_local_pa": total_local,
            "subtotal_pa": subtotal,
            "safety_factor": eff_safety,
            "design_esp_pa": design_esp,
        }
        excel_bytes = _export_excel_v3(full_computed_rows, global_summary)
        st.download_button(
            "⬇️ Tải xuống Excel",
            excel_bytes,
            "ESP_Professional_Report_v4.xlsx",
            use_container_width=True,
        )
