from dataclasses import dataclass, asdict
import numpy as np
from data.lookup_tables import SMOKE_CORRIDOR_N_TABLE
from utils.helpers import clamp, validate_positive, validate_non_negative

RHO_SMOKE=0.6; RHO_AIR=1.2; FAN_MARGIN=1.1; MAKEUP_RATIO=0.9

@dataclass
class SmokeCorridorResult:
    building_type:str; B:float; H_input:float; H_used:float; n:float; Kd:float; G1_kgh:float; Q1_m3h:float; G_valve_kgh:float; G_valve_m3h:float; G_duct_m3h:float; Q_total_m3h:float; Q_fan_m3h:float; Q_makeup_m3h:float; h_was_clamped:bool
    def to_dict(self): return asdict(self)

def interpolate_n(B, building_type):
    validate_positive('B', B); t=SMOKE_CORRIDOR_N_TABLE; key='n_nha_o' if building_type=='Nhà ở' else 'n_cong_co'; return float(np.interp(B,t['B_points'],t[key]))

def calculate_smoke_corridor(building_type, B, H_input, Kd=1.0, Av=0.315, delta_p_valve=200.0, n_closed=0):
    if building_type not in ['Nhà ở','Nhà công cộng']: raise ValueError('invalid building_type')
    validate_positive('B',B); validate_positive('H_input',H_input); validate_positive('Av',Av); validate_positive('delta_p_valve',delta_p_valve); validate_non_negative('n_closed',n_closed)
    H_used=clamp(H_input,2.0,2.5); n=interpolate_n(B,building_type)
    if building_type=='Nhà ở': Kd_used=1.0; G1=3420*B*n*(H_used**1.5)
    else: Kd_used=float(Kd); G1=4300*B*n*(H_used**1.5)*Kd_used
    Q1=G1/RHO_SMOKE; Gv=40.3*((Av*delta_p_valve)**1.5)*int(n_closed); Gvm3=Gv/RHO_AIR; Gd=0.1*Q1; Qt=Q1+Gvm3+Gd; Qf=Qt*FAN_MARGIN; Qm=Qf*MAKEUP_RATIO
    return SmokeCorridorResult(building_type,float(B),float(H_input),H_used,n,Kd_used,G1,Q1,Gv,Gvm3,Gd,Qt,Qf,Qm,abs(H_used-float(H_input))>1e-9)
