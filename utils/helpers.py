import math

def clamp(v, lo, hi): return max(lo, min(float(v), hi))
def validate_positive(name, v):
    if v <= 0: raise ValueError(f"{name} must be > 0")
def validate_non_negative(name, v):
    if v < 0: raise ValueError(f"{name} must be >= 0")
def fmt_m3h(v): return f"{float(v):,.0f} m³/h"
def fmt_m3s(v): return f"{float(v):,.3f} m³/s"
def fmt_kgh(v): return f"{float(v):,.0f} kg/h"
def fmt_pa(v): return f"{float(v):,.1f} Pa"
def fmt_mm(v): return f"{float(v):,.0f} mm"
def fmt_m2(v): return f"{float(v):.4f} m²"
def fmt_n(v): return f"{float(v):.3f}"
