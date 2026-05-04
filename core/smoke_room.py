from dataclasses import dataclass, asdict
import math
from utils.helpers import clamp, validate_positive

RHO_ROOM_SMOKE=0.612; FAN_MARGIN=1.1; MAKEUP_RATIO=0.9

@dataclass
class SmokeRoomResult:
    A:float|None; has_sprinkler:bool; Pf_calc:float|None; Pf_used:float; y:float; Ks:float; G_kgh:float; Q_room_m3h:float; G_duct_m3h:float; Q_total_m3h:float; Q_fan_m3h:float; Q_makeup_m3h:float; requires_H5_warning:bool
    def to_dict(self): return asdict(self)

def calculate_smoke_room(A, has_sprinkler, y=2.5, Ks=1.0):
    validate_positive('y',y); validate_positive('Ks',Ks); Pf_calc=None; warn=y>4
    if has_sprinkler: Pf=12.0
    else:
        if A is None: raise ValueError('A required')
        validate_positive('A',A); Pf_calc=0.38*math.sqrt(A); Pf=clamp(Pf_calc,4,12); warn = warn or Pf_calc>12
    G=678.8*Pf*(y**1.5)*Ks; Q=G/RHO_ROOM_SMOKE; Gd=0.1*Q; Qt=Q+Gd; Qf=Qt*FAN_MARGIN; Qm=Qf*MAKEUP_RATIO
    return SmokeRoomResult(None if A is None else float(A),bool(has_sprinkler),Pf_calc,Pf,float(y),float(Ks),G,Q,Gd,Qt,Qf,Qm,warn)
