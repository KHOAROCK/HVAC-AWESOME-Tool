import math

from .db_manager import DBManager

def get_grille_info(grille_type):
    """Return dictionary with grille configuration"""
    db = DBManager.get_grilles()
    return db.get(grille_type, db.get("Other grille"))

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
    def evaluate_grille(grille_type, face_velocity_m_s):
        """
        Returns status (Success, Warning) and a recommendation string based on grille type.
        """
        info = get_grille_info(grille_type)
        v_min = info['v_face_min']
        v_max = info['v_face_max']
        
        if face_velocity_m_s <= v_max:
            status = "success"
            msg = f"LOW NOISE – Recommended. Nằm trong giới hạn cho phép (≤ {v_max} m/s)."
        else:
            status = "warning"
            msg = f"HIGH NOISE – Vượt ngưỡng khuyến nghị (Nên ≤ {v_max} m/s). Cân nhắc tăng kích thước cổ hoặc dùng loại khác."
            
        return status, msg
