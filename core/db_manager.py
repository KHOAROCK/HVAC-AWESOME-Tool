import json
import os

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(PROJECT_ROOT, "data")

DEFAULT_GRILLES = {
    "Diffuser Rectangular": {
        "offset_mm": 150,
        "free_area_percent": 70,
        "v_face_min": 1.5,
        "v_face_max": 2.5,
        "application": "Cấp lạnh",
        "description": "Miệng gió khuếch tán"
    },
    "Single blade grille": {
        "offset_mm": 50,
        "free_area_percent": 75,
        "v_face_min": 1.0,
        "v_face_max": 2.5,
        "application": "Hồi gió lạnh / Thải gió",
        "description": "Miệng gió 1 lớp"
    },
    "Louver": {
        "offset_mm": 50,
        "free_area_percent": 50,
        "v_face_min": 0.5,
        "v_face_max": 2.5,
        "application": "Thải gió ra ngoài trời / Lấy gió ngoài trời vào",
        "description": "Miệng lấy/thải gió ngoài trời"
    },
    "Linear Slot": {
        "offset_mm": 40,
        "free_area_percent": 38,
        "v_face_min": 1.5,
        "v_face_max": 2.0,
        "application": "Cấp/hồi gió lạnh",
        "description": "Miệng gió dài dạng khe"
    },
    "Linear grille bar": {
        "offset_mm": 50,
        "free_area_percent": 65,
        "v_face_min": 1.5,
        "v_face_max": 2.5,
        "application": "Cấp/hồi gió lạnh",
        "description": "Miệng gió dài thổi ngang"
    },
    "Other grille": {
        "offset_mm": 50,
        "free_area_percent": 50,
        "v_face_min": 1.0,
        "v_face_max": 3.0,
        "application": "Tùy chỉnh",
        "description": "Loại khác (tùy theo catalogue)"
    }
}

DEFAULT_MATERIALS = {
    "Galvanized Steel": {"roughness_mm": 0.15},
    "Stainless Steel": {"roughness_mm": 0.05},
    "Flexible Duct": {"roughness_mm": 0.9},
    "Concrete": {"roughness_mm": 1.0}
}

class DBManager:
    GRILLE_FILE = os.path.join(DATA_DIR, "grille_db.json")
    MATERIAL_FILE = os.path.join(DATA_DIR, "material_roughness.json")

    @staticmethod
    def load_json(path, default):
        if not os.path.exists(path):
            return default
        try:
            with open(path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception:
            return default

    @staticmethod
    def save_json(path, data):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=4, ensure_ascii=False)

    # --- Grilles ---
    @classmethod
    def get_grilles(cls):
        return cls.load_json(cls.GRILLE_FILE, DEFAULT_GRILLES)

    @classmethod
    def add_grille(cls, name, data):
        db = cls.get_grilles()
        db[name] = data
        cls.save_json(cls.GRILLE_FILE, db)

    @classmethod
    def delete_grille(cls, name):
        db = cls.get_grilles()
        if name in db:
            del db[name]
            cls.save_json(cls.GRILLE_FILE, db)

    @classmethod
    def reset_grilles(cls):
        cls.save_json(cls.GRILLE_FILE, DEFAULT_GRILLES)

    # --- Materials ---
    @classmethod
    def get_materials(cls):
        return cls.load_json(cls.MATERIAL_FILE, DEFAULT_MATERIALS)

    @classmethod
    def add_material(cls, name, roughness_mm):
        db = cls.get_materials()
        db[name] = {"roughness_mm": roughness_mm}
        cls.save_json(cls.MATERIAL_FILE, db)

    @classmethod
    def delete_material(cls, name):
        db = cls.get_materials()
        if name in db:
            del db[name]
            cls.save_json(cls.MATERIAL_FILE, db)

    @classmethod
    def reset_materials(cls):
        cls.save_json(cls.MATERIAL_FILE, DEFAULT_MATERIALS)
