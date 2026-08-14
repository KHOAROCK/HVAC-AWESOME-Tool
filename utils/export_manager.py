import pandas as pd
import io
from openpyxl.styles import Font, PatternFill, Border, Side

class ExportManager:
    def __init__(self, session_state):
        self.state = session_state
        if "export_data" not in self.state:
            self.state.export_data = {
                "vent_fresh": [],
                "vent_exhaust": [],
                "smoke_room": [],
                "smoke_corridor": [],
                "pressurization": [],
                "car_park": [],
                "duct_network": []
            }

    def add_item(self, category: str, data: dict):
        if category in self.state.export_data:
            self.state.export_data[category].append(data)

    def clear_category(self, category: str):
        if category in self.state.export_data:
            self.state.export_data[category] = []
            
    def clear_all(self):
        for k in self.state.export_data.keys():
            self.state.export_data[k] = []

    def get_counts(self):
        return {k: len(v) for k, v in self.state.export_data.items()}

    def _apply_styles(self, writer, sheet_name):
        workbook = writer.book
        worksheet = workbook[sheet_name]
        
        header_fill = PatternFill(start_color="1F4E78", end_color="1F4E78", fill_type="solid")
        header_font = Font(color="FFFFFF", bold=True)
        thin_border = Border(left=Side(style='thin'), right=Side(style='thin'), top=Side(style='thin'), bottom=Side(style='thin'))

        for cell in worksheet[1]:
            cell.fill = header_fill
            cell.font = header_font
            cell.border = thin_border
            
        for row in worksheet.iter_rows(min_row=2):
            for cell in row:
                cell.border = thin_border

        for col in worksheet.columns:
            max_length = 0
            column = col[0].column_letter 
            for cell in col:
                try:
                    if len(str(cell.value)) > max_length:
                        max_length = len(str(cell.value))
                except:
                    pass
            adjusted_width = (max_length + 2)
            worksheet.column_dimensions[column].width = min(adjusted_width, 50)

    def generate_excel(self) -> bytes:
        output = io.BytesIO()
        sheet_mapping = {
            "vent_fresh": "Gió tươi",
            "vent_exhaust": "Gió thải",
            "smoke_room": "Hút khói phòng",
            "smoke_corridor": "Hút khói hành lang",
            "pressurization": "Tạo áp",
            "car_park": "Hầm xe",
            "duct_network": "Mạng ống gió"
        }

        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            has_data = False
            for key, sheet_name in sheet_mapping.items():
                if self.state.export_data[key]:
                    has_data = True
                    df = pd.DataFrame(self.state.export_data[key])
                    df.to_excel(writer, sheet_name=sheet_name, index=False)
                    self._apply_styles(writer, sheet_name)
                    
            if not has_data:
                pd.DataFrame({"Message": ["Chưa có dữ liệu nào được đưa vào Export"]}).to_excel(writer, sheet_name="Export", index=False)

        return output.getvalue()
