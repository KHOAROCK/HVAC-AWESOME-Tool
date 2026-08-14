import math

from .db_manager import DBManager

def get_grille_info(grille_type):
    """Return dictionary with grille configuration"""
    db = DBManager.get_grilles()
    return db.get(grille_type, db.get("tuy_chinh"))

class TerminalSizer:
    @staticmethod
    def calculate_face_velocity(airflow_l_s, neck_width_mm, neck_height_mm, free_area_percent):
        """
        Calculate face velocity based on airflow and neck dimensions.
        """
        neck_area_m2 = (neck_width_mm / 1000.0) * (neck_height_mm / 1000.0)
        eff_free_area_m2 = neck_area_m2 * (free_area_percent / 100.0)
        
        if eff_free_area_m2 == 0:
            return 0
            
        # Airflow in m3/s = L/s / 1000
        airflow_m3_s = airflow_l_s / 1000.0
        face_velocity_m_s = airflow_m3_s / eff_free_area_m2
        
        return face_velocity_m_s

    @staticmethod
    def evaluate_grille(face_velocity_m_s, v_max):
        """
        Returns status (Success, Warning) and a recommendation string based on max velocity.
        """
        if face_velocity_m_s <= v_max:
            status = "success"
            msg = f"LOW NOISE – Recommended. Nằm trong giới hạn cho phép (≤ {v_max} m/s)."
        else:
            status = "warning"
            msg = f"HIGH NOISE – Vượt ngưỡng khuyến nghị (Nên ≤ {v_max} m/s). Cân nhắc tăng kích thước cổ hoặc dùng loại khác."
            
        return status, msg

    @staticmethod
    def calc_flex_duct_diameter(q_m3h: float, v_flex_ms: float = 4.0) -> int:
        """Tính Ø ống mềm → round lên size chuẩn gần nhất (mm)."""
        if q_m3h <= 0:
            return 100
        q_m3s = q_m3h / 3600.0
        area = q_m3s / v_flex_ms
        d_mm = math.sqrt(4 * area / math.pi) * 1000
        std_sizes = [100, 125, 150, 160, 200, 250, 315]
        return next((s for s in std_sizes if s >= d_mm), std_sizes[-1])

    @staticmethod
    def calc_slot_flex_splits(q_m3h: float, slot_type: str) -> dict:
        """Tính số ống mềm cần thiết cho 2-slot / 3-slot."""
        max_dia = 150 if slot_type == "slot_2" else 200
        if q_m3h <= 0:
            return {"n_ducts": 1, "q_each": 0, "dia_mm": 100, "max_dia": max_dia}
            
        n = 1
        while True:
            d = TerminalSizer.calc_flex_duct_diameter(q_m3h / n)
            if d <= max_dia:
                return {"n_ducts": n, "q_each": q_m3h / n, "dia_mm": d, "max_dia": max_dia}
            n += 1

    # Dữ liệu thực chiến: Lưu lượng (L/s) -> Ø (mm) | L lý tưởng (m)
    FLEX_DUCT_STANDARDS = [
        {"max_ls": 12,  "dia": 100, "l_max": 1.0},
        {"max_ls": 36,  "dia": 150, "l_max": 1.5},
        {"max_ls": 79,  "dia": 200, "l_max": 2.0},
        {"max_ls": 144, "dia": 250, "l_max": 3.0},
        {"max_ls": 235, "dia": 300, "l_max": 3.0},
        {"max_ls": 355, "dia": 350, "l_max": 3.0},
        {"max_ls": 510, "dia": 400, "l_max": 4.0},
    ]

    @staticmethod
    def get_flex_suggestion(q_ls: float) -> dict | None:
        """Trả về size ống mềm phù hợp và chiều dài lý tưởng."""
        if q_ls <= 0:
            return None
        for item in TerminalSizer.FLEX_DUCT_STANDARDS:
            if q_ls <= item["max_ls"]:
                return item
        # Nếu vượt quá Ø400
        return {"max_ls": 510, "dia": 400, "l_max": 4.0, "overflow": True}
