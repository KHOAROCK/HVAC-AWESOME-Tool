from dataclasses import dataclass, asdict
import math
from utils.helpers import validate_positive, validate_non_negative

ZONE_LIMIT_M2=3000.0; CO_SENSOR_RADIUS_M=14.0

@dataclass
class CarParkZoneResult:
    zone_name:str; S_m2:float; H_m:float; ach_low:float; ach_high:float; Q_exhaust_6ach_m3h:float; Q_exhaust_9ach_m3h:float; Q_fresh_6ach_m3h:float; Q_fresh_9ach_m3h:float; n_co_sensors:int; zone_area_warning:bool

@dataclass
class CarParkResult:
    S_total_m2:float; n_zone_min:int; emergency_required:bool; classification:str; condition_opening_height_ok:bool; condition_opening_area_ok:bool; condition_distance_ok:bool; zones:list[CarParkZoneResult]; P1_pa:float; P2_pa:float; ramp_natural_ventilation:bool; fresh_air_note:str
    def to_dict(self): return asdict(self)

def adjusted_ach(base,H_m): validate_positive('H_m',H_m); return base*(H_m/2.5) if H_m>2.5 else base

def calculate_car_park(zones, opening_height_m, opening_area_m2, farthest_distance_m, P1_pa, fresh_air_ratio=0.9, ramp_natural_ventilation=False):
    if not 0.75<=fresh_air_ratio<=0.9: raise ValueError('fresh_air_ratio 0.75-0.9')
    for name,v in [('opening_height_m',opening_height_m),('opening_area_m2',opening_area_m2),('farthest_distance_m',farthest_distance_m),('P1_pa',P1_pa)]: validate_non_negative(name,v)
    total=sum(float(z['S_m2']) for z in zones)
    for z in zones: validate_positive('zone S_m2',z['S_m2']); validate_positive('zone H_m',z['H_m'])
    nmin=math.ceil(total/ZONE_LIMIT_M2) if total>=4000 else 1; c1=opening_height_m>=2.2; c2=(opening_area_m2/total)>=0.002 if total>0 else False; c3=farthest_distance_m<=18; emergency=not(c1 and c2 and c3)
    classification='Không cần thông gió sự cố - chỉ tính 6 ACH' if not emergency else 'Cần thông gió sự cố - tính 6 ACH và 9 ACH'
    outs=[]
    for i,z in enumerate(zones,1):
        S=float(z['S_m2']); H=float(z['H_m']); a6=adjusted_ach(6,H); a9=adjusted_ach(9,H); Q6=S*H*a6; Q9=S*H*a9
        outs.append(CarParkZoneResult(z.get('zone_name',f'Zone {i}'),S,H,a6,a9,Q6,Q9,0 if ramp_natural_ventilation else fresh_air_ratio*Q6,0 if ramp_natural_ventilation else fresh_air_ratio*Q9,math.ceil(S/(math.pi*CO_SENSOR_RADIUS_M**2)),S>ZONE_LIMIT_M2))
    P2=P1_pa*(9/6)**2 if P1_pa else 0; note='Ram dốc thông thoáng tự nhiên: không cần quạt cấp gió tươi' if ramp_natural_ventilation else f'Gió tươi = {fresh_air_ratio:.0%} gió thải'
    return CarParkResult(total,nmin,emergency,classification,c1,c2,c3,outs,float(P1_pa),P2,bool(ramp_natural_ventilation),note)
