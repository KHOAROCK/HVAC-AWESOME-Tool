from dataclasses import dataclass, asdict
import math
from typing import Dict
from data.lookup_tables import DOOR_LEAK_AREA, DOOR_STD_PERIMETER, PRESSURIZATION_SUBTYPES
from utils.helpers import validate_positive, validate_non_negative

DISCHARGE_COEFF=0.83; DOOR_VELOCITY=1.3; FAN_MARGIN=1.1

@dataclass
class DoorGroup: door_type:str; total_count:int; open_count:int=0

@dataclass
class PressurizationResult:
    subtype:str; W_m:float; H_m:float; perimeter_m:float; A_door_m2:float; delta_p:float; n_open:int; aleak_by_type:Dict[str,float]; AE_total_m2:float; Q1_m3s:float; Q2_m3s:float; Q_total_m3s:float; Q_total_m3h:float; Q_fan_m3h:float; Q_prd_m3s:float; A_prd_m2:float; prd_square_size_mm:float; q_per_grille_m3h:float; door_force_N:float; door_force_status:str
    def to_dict(self): return asdict(self)

def aleak_actual(door_type,W_m,H_m):
    if door_type not in DOOR_LEAK_AREA: raise ValueError('unknown door_type')
    return DOOR_LEAK_AREA[door_type]*(2*(W_m+H_m)/DOOR_STD_PERIMETER)

def default_values_for_subtype(subtype): return PRESSURIZATION_SUBTYPES[subtype].copy()

def calculate_pressurization(subtype,W_m,H_m,door_groups,delta_p=None,n_open=None,n_floors_or_grilles=1,F_dc=45.0,handle_distance_from_hinge_m=0.1):
    dft=default_values_for_subtype(subtype); delta_p=float(dft['delta_p'] if delta_p is None else delta_p); n_open=int(dft['n_open'] if n_open is None else n_open)
    for name,val in [('W_m',W_m),('H_m',H_m),('delta_p',delta_p),('n_floors_or_grilles',n_floors_or_grilles)]: validate_positive(name,val)
    validate_non_negative('n_open', n_open)
    groups=[]
    for g in door_groups:
        dg=g if isinstance(g,DoorGroup) else DoorGroup(**g); validate_non_negative('total_count',dg.total_count); validate_non_negative('open_count',dg.open_count)
        if dg.open_count>dg.total_count: raise ValueError('open_count cannot exceed total_count')
        groups.append(dg)
    per=2*(W_m+H_m); Adoor=W_m*H_m; aleaks={k:aleak_actual(k,W_m,H_m) for k in DOOR_LEAK_AREA}
    AE=sum((g.total_count-g.open_count)*aleaks[g.door_type] for g in groups)
    Q1=DISCHARGE_COEFF*AE*math.sqrt(delta_p); Q2=n_open*Adoor*DOOR_VELOCITY; Qt=Q1+Q2; Qh=Qt*3600; Qf=Qt*FAN_MARGIN*3600
    Qprd=Qt-Q1; Aprd=Qprd/(DISCHARGE_COEFF*math.sqrt(delta_p)) if Qprd>0 else 0; size=math.sqrt(Aprd)*1000 if Aprd>0 else 0; qgr=Qf/int(n_floors_or_grilles)
    dd=float(handle_distance_from_hinge_m)
    if W_m<=dd: raise ValueError('W_m must be > handle distance')
    force=F_dc+(delta_p*Adoor*W_m)/(2*(W_m-dd)); status='ĐỎ - vượt 100 N, cần PRD hoặc VFD' if force>100 else ('VÀNG - gần ngưỡng 100 N' if force>80 else 'XANH - đạt')
    return PressurizationResult(subtype,float(W_m),float(H_m),per,Adoor,delta_p,n_open,aleaks,AE,Q1,Q2,Qt,Qh,Qf,Qprd,Aprd,size,qgr,force,status)
