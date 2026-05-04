import json
import os

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(PROJECT_ROOT, "data")

def load_json(filename):
    with open(os.path.join(DATA_DIR, filename), 'r', encoding='utf-8') as f:
        return json.load(f)

from .db_manager import DBManager

def get_material_roughness(material_key):
    """Returns roughness in mm"""
    db = DBManager.get_materials()
    return db.get(material_key, {}).get("roughness_mm", 0.15)

def get_fitting_zeta(fitting_key, zeta_override=None):
    """Returns zeta value, priority to override"""
    if zeta_override is not None:
        return float(zeta_override)
    db = load_json("fitting_smacna.json")
    return db.get(fitting_key, {}).get("zeta", 0.0)

def convert_flow(value, from_unit, to_unit):
    """
    l/s <-> m3/h
    1 l/s = 3.6 m3/h
    """
    if from_unit == to_unit:
        return value
    if from_unit == "l/s" and to_unit == "m3/h":
        return value * 3.6
    if from_unit == "m3/h" and to_unit == "l/s":
        return value / 3.6
    return value

def round_to_even(value, step=50):
    """Rounds value to nearest even step (e.g., 50mm)"""
    return round(value / step) * step
