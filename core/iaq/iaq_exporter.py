import io
import tempfile
import zipfile
import json
from pathlib import Path
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.drawing.image import Image as OpenpyxlImage
from openpyxl.utils import get_column_letter

from .iaq_visualizer import (
    plot_iaq_score_bar,
    plot_fresh_air_gap,
    plot_peak_co2_comparison,
    plot_co2_transient,
    export_iaq_charts,
)


def generate_iaq_excel_report(results: list, default_outdoor_co2: float = 420.0) -> bytes:
    """
    Generates a highly professional Excel workbook for the IAQ analysis results.
    Includes Overview sheet with styled tables and KPI cards, Visual Analytics sheet with embedded charts,
    Detailed Recommendations sheet, and Transient CO2 simulation data sheet.
    """
    STATUS_VI = {
        "Good": "Tốt",
        "Acceptable": "Chấp nhận được",
        "Poor": "Kém",
        "Critical": "Nguy kịch",
        "No Data": "Không có dữ liệu",
    }
    PRIORITY_VI = {
        "High": "Cao",
        "Medium": "Trung bình",
        "Low": "Thấp",
    }
    wb = Workbook()
    
    # Remove default sheet
    default_sheet = wb.active
    if default_sheet is not None:
        wb.remove(default_sheet)
        
    # Styles
    font_family = "Segoe UI"
    font_regular = Font(name=font_family, size=11)
    font_bold = Font(name=font_family, size=11, bold=True)
    font_title = Font(name=font_family, size=16, bold=True, color="1F4E78")
    font_section = Font(name=font_family, size=13, bold=True, color="1F4E78")
    font_header = Font(name=font_family, size=11, bold=True, color="FFFFFF")
    font_kpi_val = Font(name=font_family, size=18, bold=True, color="1F4E78")
    font_kpi_lbl = Font(name=font_family, size=9, italic=True, color="595959")
    
    fill_header = PatternFill(start_color="1F4E78", end_color="1F4E78", fill_type="solid")
    fill_kpi = PatternFill(start_color="F2F4F7", end_color="F2F4F7", fill_type="solid")
    fill_zebra = PatternFill(start_color="F9FAFB", end_color="F9FAFB", fill_type="solid")
    
    # Color-coded fills for status and score
    fill_status_good = PatternFill(start_color="C6EFCE", end_color="C6EFCE", fill_type="solid") # soft green
    font_status_good = Font(name=font_family, size=11, color="006100", bold=True)
    
    fill_status_accept = PatternFill(start_color="FFEB9C", end_color="FFEB9C", fill_type="solid") # soft yellow
    font_status_accept = Font(name=font_family, size=11, color="9C6500", bold=True)
    
    fill_status_poor = PatternFill(start_color="FDD0A2", end_color="FDD0A2", fill_type="solid") # soft orange
    font_status_poor = Font(name=font_family, size=11, color="7F2704", bold=True)
    
    fill_status_critical = PatternFill(start_color="FFC7CE", end_color="FFC7CE", fill_type="solid") # soft red
    font_status_critical = Font(name=font_family, size=11, color="9C0006", bold=True)
    
    thin_border = Border(
        left=Side(style='thin', color='D9D9D9'),
        right=Side(style='thin', color='D9D9D9'),
        top=Side(style='thin', color='D9D9D9'),
        bottom=Side(style='thin', color='D9D9D9')
    )
    
    align_center = Alignment(horizontal='center', vertical='center')
    align_left = Alignment(horizontal='left', vertical='center')
    align_right = Alignment(horizontal='right', vertical='center')
    align_wrap = Alignment(horizontal='left', vertical='center', wrap_text=True)

    # Prepare summaries DataFrame
    summaries = [r["summary"] for r in results]
    summary_df = pd.DataFrame(summaries)
    
    # Calculate KPIs
    total_rooms = len(results)
    avg_score = summary_df["score"].mean() if total_rooms > 0 else 0.0
    oa_deficits = sum(1 for r in results if r["fresh_air_gap"]["status"] == "Insufficient")
    high_pri_rooms = sum(1 for r in results if r["recommendation"]["priority"] == "High")
    
    # ==========================================
    # SHEET 1: IAQ Overview
    # ==========================================
    ws_ov = wb.create_sheet(title="IAQ Overview")
    ws_ov.views.sheetView[0].showGridLines = True
    
    # Title
    ws_ov["A1"] = "BÁO CÁO PHÂN TÍCH CHẤT LƯỢNG KHÔNG KHÍ TRONG NHÀ (IAQ)"
    ws_ov["A1"].font = font_title
    ws_ov.row_dimensions[1].height = 30
    
    # Date
    ws_ov["A2"] = f"Ngày xuất báo cáo: {pd.Timestamp.now().strftime('%Y-%m-%d %H:%M:%S')} | Outdoor CO₂: {default_outdoor_co2:.0f} ppm"
    ws_ov["A2"].font = Font(name=font_family, size=10, italic=True)
    
    # Setup KPI Cards
    def make_kpi_card(ws, start_col, label, value, color_font=None):
        # Card bounds: 2 columns wide, 2 rows high (rows 4 & 5)
        c1, c2 = start_col, start_col + 1
        ws.merge_cells(start_row=4, start_column=c1, end_row=4, end_column=c2)
        ws.merge_cells(start_row=5, start_column=c1, end_row=5, end_column=c2)
        
        lbl_cell = ws.cell(row=4, column=c1)
        lbl_cell.value = label
        lbl_cell.font = font_kpi_lbl
        lbl_cell.alignment = align_center
        lbl_cell.fill = fill_kpi
        
        val_cell = ws.cell(row=5, column=c1)
        val_cell.value = value
        val_cell.font = color_font or font_kpi_val
        val_cell.alignment = align_center
        val_cell.fill = fill_kpi
        
        # Apply borders & fills to all cells in merged range
        for r in range(4, 6):
            for c in range(c1, c2 + 1):
                cell = ws.cell(row=r, column=c)
                cell.border = thin_border
                cell.fill = fill_kpi
                
    make_kpi_card(ws_ov, 1, "TỔNG SỐ PHÒNG", total_rooms)
    make_kpi_card(ws_ov, 3, "ĐIỂM IAQ TRUNG BÌNH", round(avg_score, 1))
    
    danger_font = Font(name=font_family, size=18, bold=True, color="C00000")
    make_kpi_card(ws_ov, 5, "PHÒNG THIẾU GIÓ TƯƠI", oa_deficits, danger_font if oa_deficits > 0 else None)
    make_kpi_card(ws_ov, 7, "CẢNH BÁO QUAN TRỌNG", high_pri_rooms, danger_font if high_pri_rooms > 0 else None)
    
    ws_ov.row_dimensions[4].height = 18
    ws_ov.row_dimensions[5].height = 28
    
    # Reference Note
    ws_ov.merge_cells("A6:N6")
    ws_ov["A6"] = "Tiêu chuẩn tham chiếu: Hướng dẫn kỹ thuật trong thiết kế, xây dựng và vận hành tòa nhà đảm bảo chất lượng môi trường không khí bên trong các công trình dân dụng theo TCVN 13521:2022"
    ws_ov["A6"].font = Font(name=font_family, size=9.5, italic=True, color="595959")
    ws_ov["A6"].alignment = align_left
    ws_ov.row_dimensions[6].height = 20
    
    # Table Header
    headers = [
        "Tên Phòng", "Loại Phòng", "Thể Tích (m³)", "Gió tươi Y/C (m³/h)", "Gió tươi Thực tế (m³/h)", 
        "Bội số tươi (h⁻¹)", "Bội số cấp (h⁻¹)", "Peak CO₂ (ppm)", "PM2.5 (µg/m³)", 
        "Nhiệt độ (°C)", "Độ ẩm (%)", "Điểm IAQ", "Đánh giá chung", "Mức ưu tiên"
    ]
    
    header_row = 8
    ws_ov.row_dimensions[header_row].height = 25
    for c_idx, h in enumerate(headers, 1):
        cell = ws_ov.cell(row=header_row, column=c_idx, value=h)
        cell.font = font_header
        cell.fill = fill_header
        cell.alignment = align_center
        cell.border = thin_border
        
    # Table Data
    start_row = 9
    for r_idx, row_data in enumerate(summaries, start_row):
        ws_ov.row_dimensions[r_idx].height = 22
        
        # Room info
        ws_ov.cell(row=r_idx, column=1, value=row_data["room_name"]).alignment = align_left
        ws_ov.cell(row=r_idx, column=2, value=row_data["room_type"]).alignment = align_center
        
        # Numbers
        ws_ov.cell(row=r_idx, column=3, value=row_data["volume_m3"]).number_format = '#,##0.0'
        ws_ov.cell(row=r_idx, column=4, value=row_data["required_oa_m3h"]).number_format = '#,##0.0'
        ws_ov.cell(row=r_idx, column=5, value=row_data["actual_oa_m3h"]).number_format = '#,##0.0'
        
        ws_ov.cell(row=r_idx, column=6, value=row_data["oa_ach"]).number_format = '0.000'
        ws_ov.cell(row=r_idx, column=7, value=row_data["supply_ach"]).number_format = '0.000' if row_data["supply_ach"] is not None else ""
        
        pm25_val = row_data.get("pm25_ugm3")
        temp_val = row_data.get("temperature_c")
        rh_val = row_data.get("rh_percent")
        
        ws_ov.cell(row=r_idx, column=8, value=row_data.get("peak_co2_ppm")).number_format = '#,##0' if row_data.get("peak_co2_ppm") is not None else ""
        ws_ov.cell(row=r_idx, column=9, value=pm25_val).number_format = '0.0' if pm25_val is not None else ""
        ws_ov.cell(row=r_idx, column=10, value=temp_val).number_format = '0.0' if temp_val is not None else ""
        ws_ov.cell(row=r_idx, column=11, value=rh_val).number_format = '0' if rh_val is not None else ""

        
        # Score & Statuses
        ws_ov.cell(row=r_idx, column=12, value=row_data["score"]).number_format = '0.0'
        
        # Color coding status
        status_val = row_data["overall_status"]
        status_cell = ws_ov.cell(row=r_idx, column=13, value=STATUS_VI.get(status_val, status_val))
        status_cell.alignment = align_center
        ostatus = row_data["overall_status"]
        if ostatus == "Good":
            status_cell.fill = fill_status_good
            status_cell.font = font_status_good
        elif ostatus == "Acceptable":
            status_cell.fill = fill_status_accept
            status_cell.font = font_status_accept
        elif ostatus == "Poor":
            status_cell.fill = fill_status_poor
            status_cell.font = font_status_poor
        else:
            status_cell.fill = fill_status_critical
            status_cell.font = font_status_critical
            
        # Priority
        pri_val = row_data["recommendation_priority"]
        pri_cell = ws_ov.cell(row=r_idx, column=14, value=PRIORITY_VI.get(pri_val, pri_val))
        pri_cell.alignment = align_center
        pri = row_data["recommendation_priority"]
        if pri == "Low":
            pri_cell.font = Font(name=font_family, size=11, color="595959")
        elif pri == "Medium":
            pri_cell.font = font_status_accept
        else:
            pri_cell.font = font_status_critical
            pri_cell.fill = fill_status_critical
            
        # Set alignment & borders for all cells
        for c_idx in range(1, 15):
            cell = ws_ov.cell(row=r_idx, column=c_idx)
            cell.border = thin_border
            if c_idx >= 3 and c_idx <= 12:
                cell.alignment = align_right
                
            # Zebra striping on non-colored cells
            if r_idx % 2 == 0 and c_idx != 13 and (c_idx != 14 or pri != "High"):
                cell.fill = fill_zebra

    # Auto-fit column widths
    for col in ws_ov.columns:
        max_len = 0
        col_letter = get_column_letter(col[0].column)
        for cell in col:
            # Skip title, date, KPI cards, and reference note rows in width calculation (rows 1 to 7)
            if cell.row in [1, 2, 3, 4, 5, 6, 7]:
                continue
            if cell.value is not None:
                max_len = max(max_len, len(str(cell.value)))
        ws_ov.column_dimensions[col_letter].width = max(max_len + 3, 12)

    # ==========================================
    # SHEET 2: Visual Analytics (Embedded Charts)
    # ==========================================
    ws_va = wb.create_sheet(title="Visual Analytics")
    ws_va.views.sheetView[0].showGridLines = True
    
    ws_va["A1"] = "BIỂU ĐỒ PHÂN TÍCH CHẤT LƯỢNG KHÔNG KHÍ (IAQ)"
    ws_va["A1"].font = font_title
    ws_va.row_dimensions[1].height = 30
    
    # Save Matplotlib figures to temporary files and insert
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_path = Path(tmpdir)
        
        # 1. IAQ Score Chart
        fig_score = plot_iaq_score_bar(results)
        score_path = tmp_path / "iaq_score.png"
        fig_score.savefig(score_path, dpi=120, bbox_inches="tight")
        ws_va.add_image(OpenpyxlImage(str(score_path)), "B3")
        
        # 2. Fresh Air Gap Chart
        fig_gap = plot_fresh_air_gap(results)
        gap_path = tmp_path / "fresh_air_gap.png"
        fig_gap.savefig(gap_path, dpi=120, bbox_inches="tight")
        ws_va.add_image(OpenpyxlImage(str(gap_path)), "B29")
        
        # 3. Peak CO2 Chart
        fig_co2 = plot_peak_co2_comparison(results)
        co2_path = tmp_path / "peak_co2.png"
        fig_co2.savefig(co2_path, dpi=120, bbox_inches="tight")
        ws_va.add_image(OpenpyxlImage(str(co2_path)), "B55")
        
        # 4. Transient CO2 for first simulated room if available
        sim_results = [r for r in results if r.get("co2_simulation")]
        if sim_results:
            fig_trans = plot_co2_transient(sim_results[0])
            trans_path = tmp_path / "co2_transient.png"
            fig_trans.savefig(trans_path, dpi=120, bbox_inches="tight")
            ws_va.add_image(OpenpyxlImage(str(trans_path)), "B81")
            
        # Set spacing column widths
        ws_va.column_dimensions["A"].width = 5
        ws_va.column_dimensions["B"].width = 120

        # ==========================================
        # SHEET 3: Detailed Recommendations
        # ==========================================
        ws_re = wb.create_sheet(title="Khuyến Nghị Kỹ Thuật")
        ws_re.views.sheetView[0].showGridLines = True
        
        ws_re["A1"] = "DANH SÁCH KHUYẾN NGHỊ KỸ THUẬT CHI TIẾT THEO PHÒNG"
        ws_re["A1"].font = font_title
        ws_re.row_dimensions[1].height = 30
        
        # Reference Note
        ws_re.merge_cells("A2:H2")
        ws_re["A2"] = "Tiêu chuẩn tham chiếu: Hướng dẫn kỹ thuật trong thiết kế, xây dựng và vận hành tòa nhà đảm bảo chất lượng môi trường không khí bên trong các công trình dân dụng theo TCVN 13521:2022"
        ws_re["A2"].font = Font(name=font_family, size=9.5, italic=True, color="595959")
        ws_re["A2"].alignment = align_left
        ws_re.row_dimensions[2].height = 20
        
        cur_row = 4
        for r in results:
            ws_re.row_dimensions[cur_row].height = 24
            ws_re.merge_cells(start_row=cur_row, start_column=1, end_row=cur_row, end_column=8)
            
            r_name = r["summary"]["room_name"]
            priority = r["recommendation"]["priority"]
            priority_vi = PRIORITY_VI.get(priority, priority)
            
            title_cell = ws_re.cell(row=cur_row, column=1, value=f"Phòng: {r_name} (Mức ưu tiên: {priority_vi})")
            title_cell.font = font_bold
            title_cell.alignment = align_left
            
            if priority == "High":
                title_cell.fill = fill_status_critical
                title_cell.font = Font(name=font_family, size=11, bold=True, color="C00000")
            elif priority == "Medium":
                title_cell.fill = fill_status_accept
                title_cell.font = font_status_accept
            else:
                title_cell.fill = fill_kpi
                title_cell.font = font_bold
                
            for c in range(1, 9):
                ws_re.cell(row=cur_row, column=c).border = thin_border
                
            cur_row += 1
            
            # Recommendations list
            actions = r["recommendation"]["actions"]
            for action in actions:
                ws_re.cell(row=cur_row, column=1, value="  • ").alignment = align_center
                ws_re.cell(row=cur_row, column=1).font = font_bold
                
                ws_re.merge_cells(start_row=cur_row, start_column=2, end_row=cur_row, end_column=8)
                act_cell = ws_re.cell(row=cur_row, column=2, value=action)
                act_cell.font = font_regular
                act_cell.alignment = align_wrap
                
                # Dynamic row height based on text length to avoid clipping
                char_limit = 100
                num_lines = max(1, len(action) // char_limit + 1)
                ws_re.row_dimensions[cur_row].height = num_lines * 18 + 4
                
                for c in range(1, 9):
                    ws_re.cell(row=cur_row, column=c).border = thin_border
                    
                cur_row += 1
                
            # Metadata caption
            ws_re.row_dimensions[cur_row].height = 18
            ws_re.merge_cells(start_row=cur_row, start_column=1, end_row=cur_row, end_column=8)
            overall_vi = STATUS_VI.get(r['summary']['overall_status'], r['summary']['overall_status'])
            cap_cell = ws_re.cell(
                row=cur_row, 
                column=1, 
                value=f"Chỉ số: Điểm IAQ: {r['summary']['score']:.1f} | Đánh giá chung: {overall_vi} | Peak CO₂: {r['summary']['peak_co2_ppm']} ppm"
            )
            cap_cell.font = Font(name=font_family, size=9, italic=True, color="7F7F7F")
            cap_cell.alignment = align_left
            
            for c in range(1, 9):
                ws_re.cell(row=cur_row, column=c).border = thin_border
                
            cur_row += 2 # gap row
            
        ws_re.column_dimensions["A"].width = 6
        ws_re.column_dimensions["B"].width = 25
        ws_re.column_dimensions["C"].width = 25
        ws_re.column_dimensions["D"].width = 25
        ws_re.column_dimensions["E"].width = 20
        ws_re.column_dimensions["F"].width = 20
        ws_re.column_dimensions["G"].width = 20
        ws_re.column_dimensions["H"].width = 20

        # ==========================================
        # SHEET 4: Transient CO2 Summary Statistics (Quartiles)
        # ==========================================
        simulated_rooms = [r for r in results if r.get("co2_simulation")]
        if simulated_rooms:
            ws_tr = wb.create_sheet(title="Thống Kê Mô Phỏng CO₂")
            ws_tr.views.sheetView[0].showGridLines = True
            
            ws_tr["A1"] = "BẢNG THỐNG KÊ TỨ PHÂN VỊ NỒNG ĐỘ CO₂ (ppm)"
            ws_tr["A1"].font = font_title
            ws_tr.row_dimensions[1].height = 30
            
            # Headers
            headers_tr = [
                "Phòng", "Tối thiểu (Min) (ppm)", "Tứ phân vị Q1 (25%) (ppm)", 
                "Trung vị Median (50%) (ppm)", "Tứ phân vị Q3 (75%) (ppm)", 
                "Tối đa (Max) (ppm)", "Trung bình (Avg) (ppm)", 
                "Thời gian > 800 ppm (Phút)", "Thời gian > 1000 ppm (Phút)", "Thời gian > 1500 ppm (Phút)"
            ]
            ws_tr.row_dimensions[3].height = 25
            for col_i, h in enumerate(headers_tr, 1):
                cell = ws_tr.cell(row=3, column=col_i, value=h)
                cell.font = font_bold
                cell.fill = fill_kpi
                cell.border = thin_border
                cell.alignment = align_center
                
            tr_row = 4
            for r in simulated_rooms:
                r_name = r["summary"]["room_name"]
                points = r["co2_simulation"]["points"]
                
                co2_vals = [pt["co2_ppm"] for pt in points]
                if co2_vals:
                    series = pd.Series(co2_vals)
                    co2_min = series.min()
                    co2_q1 = series.quantile(0.25)
                    co2_median = series.median()
                    co2_q3 = series.quantile(0.75)
                    co2_max = series.max()
                    co2_mean = series.mean()
                else:
                    co2_min = co2_q1 = co2_median = co2_q3 = co2_max = co2_mean = 0.0
                
                ws_tr.cell(row=tr_row, column=1, value=r_name).alignment = align_left
                ws_tr.cell(row=tr_row, column=2, value=co2_min).alignment = align_right
                ws_tr.cell(row=tr_row, column=3, value=co2_q1).alignment = align_right
                ws_tr.cell(row=tr_row, column=4, value=co2_median).alignment = align_right
                ws_tr.cell(row=tr_row, column=5, value=co2_q3).alignment = align_right
                ws_tr.cell(row=tr_row, column=6, value=co2_max).alignment = align_right
                ws_tr.cell(row=tr_row, column=7, value=co2_mean).alignment = align_right
                
                # Over-threshold minutes
                ws_tr.cell(row=tr_row, column=8, value=r["co2_simulation"].get("minutes_over_800", 0)).alignment = align_right
                ws_tr.cell(row=tr_row, column=9, value=r["co2_simulation"].get("minutes_over_1000", 0)).alignment = align_right
                ws_tr.cell(row=tr_row, column=10, value=r["co2_simulation"].get("minutes_over_1500", 0)).alignment = align_right
                
                # Format numbers
                for col_i in range(2, 8):
                    ws_tr.cell(row=tr_row, column=col_i).number_format = '#,##0.0'
                for col_i in range(8, 11):
                    ws_tr.cell(row=tr_row, column=col_i).number_format = '#,##0'
                    
                for col_i in range(1, 11):
                    ws_tr.cell(row=tr_row, column=col_i).border = thin_border
                    
                tr_row += 1
                
            ws_tr.column_dimensions["A"].width = 25
            ws_tr.column_dimensions["B"].width = 22
            ws_tr.column_dimensions["C"].width = 24
            ws_tr.column_dimensions["D"].width = 24
            ws_tr.column_dimensions["E"].width = 24
            ws_tr.column_dimensions["F"].width = 22
            ws_tr.column_dimensions["G"].width = 22
            ws_tr.column_dimensions["H"].width = 24
            ws_tr.column_dimensions["I"].width = 24
            ws_tr.column_dimensions["J"].width = 24

        # Save to buffer
        out_buf = io.BytesIO()
        wb.save(out_buf)
        return out_buf.getvalue()

def generate_iaq_zip_package(results: list, default_outdoor_co2: float = 420.0) -> bytes:
    """
    Creates a zip archive containing the styled Excel report, all generated charts (PNG),
    and the raw JSON results, returned as bytes for download.
    """
    zip_buffer = io.BytesIO()
    with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zip_file:
        # 1. Add Excel report
        excel_data = generate_iaq_excel_report(results, default_outdoor_co2)
        zip_file.writestr("IAQ_Analysis_Report.xlsx", excel_data)
        
        # 2. Add Charts
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_path = Path(tmpdir)
            chart_paths = export_iaq_charts(results, tmp_path)
            for name, path_str in chart_paths.items():
                p = Path(path_str)
                if p.exists():
                    zip_file.write(p, f"charts/{p.name}")
                    
        # 3. Add Raw JSON
        raw_json = json.dumps(results, indent=2, ensure_ascii=False)
        zip_file.writestr("iaq_raw_results.json", raw_json)
        
    return zip_buffer.getvalue()

