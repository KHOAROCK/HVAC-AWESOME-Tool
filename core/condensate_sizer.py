import numpy as np
from hvac import Quantity as Q_
from hvac.fluids.humid_air import HumidAir

# Pipe Capacity Table (L/h) at 1% Slope
# Based on Manning's formula for ~10-20% filling as per HVAC standards
DRAIN_PIPE_CAPACITY = {
    21: 34.0,
    27: 60.0,
    34: 105.0,
    42: 205.0,
    60: 420.0
}

# HCMC Climate Data (Monthly Average Tdb, RH) - Typical year
HCMC_CLIMATE = {
    1: {"Tdb": 26.0, "RH": 70.0},
    2: {"Tdb": 27.0, "RH": 68.0},
    3: {"Tdb": 28.5, "RH": 65.0},
    4: {"Tdb": 30.0, "RH": 68.0},
    5: {"Tdb": 29.0, "RH": 78.0},
    6: {"Tdb": 28.0, "RH": 82.0},
    7: {"Tdb": 27.5, "RH": 83.0},
    8: {"Tdb": 27.5, "RH": 83.0},
    9: {"Tdb": 27.0, "RH": 85.0},
    10: {"Tdb": 27.0, "RH": 84.0},
    11: {"Tdb": 26.5, "RH": 80.0},
    12: {"Tdb": 26.0, "RH": 75.0}
}

class CondensateSizer:
    @staticmethod
    def calculate_by_hp(kw_cooling, count=1, is_inverter=True):
        """
        Rule of Thumb calculation.
        1 HP (2.8kW) ~ 5 L/h.
        Inverter factor: 0.85
        """
        # 1 HP approx 2.8 kW (Inverter) or 2.5 kW (Non)
        hp = kw_cooling / (2.8 if is_inverter else 2.5)
        rate = 5.0 # L/h per HP
        flow = hp * count * rate
        if is_inverter:
            flow *= 0.85
        return flow

    @staticmethod
    def calculate_psychrometric(airflow_m3_h, t_in, rh_in, t_out=14.0, rh_out=95.0):
        """
        Gnn = 3600 * m * rho * (d1 - d2)
        m: m3/s
        """
        m_dot_s = airflow_m3_h / 3600.0
        
        state1 = HumidAir(Tdb=Q_(t_in, 'degC'), RH=Q_(rh_in, 'pct'))
        state2 = HumidAir(Tdb=Q_(t_out, 'degC'), RH=Q_(rh_out, 'pct'))
        
        rho = state1.rho.to('kg/m**3').m
        d1 = state1.W.to('kg/kg').m
        d2 = state2.W.to('kg/kg').m
        
        # Condensate flow in kg/h (approx L/h)
        gnn = 3600 * m_dot_s * rho * (d1 - d2)
        
        # Cross-check cooling capacity (kW)
        # Q = m_dot * (h1 - h2)
        h1 = state1.h.to('J/kg').m
        h2 = state2.h.to('J/kg').m
        q_cool = m_dot_s * rho * (h1 - h2) / 1000.0 # kW
        
        return max(0, gnn), q_cool

    @staticmethod
    def get_pipe_size(flow_l_h, safety_factor=0.8):
        """
        Find minimum pipe size from table.
        """
        usable_flow = flow_l_h / safety_factor
        for size in sorted(DRAIN_PIPE_CAPACITY.keys()):
            if DRAIN_PIPE_CAPACITY[size] >= usable_flow:
                return size
        return 60 # Default max

    @staticmethod
    def calculate_monthly_accumulation(airflow_m3_h, fresh_air_ratio, t_room=25.0, rh_room=50.0):
        """
        Calculate yearly accumulation based on mixing fresh air and return air.
        """
        results = {}
        for month, climate in HCMC_CLIMATE.items():
            t_out = climate["Tdb"]
            rh_out = climate["RH"]
            
            # Mixing State
            # Simple linear mixing for approximate accumulation
            # state_mix = MixingProcess(...)
            # But we can do it manually for speed:
            out_state = HumidAir(Tdb=Q_(t_out, 'degC'), RH=Q_(rh_out, 'pct'))
            ret_state = HumidAir(Tdb=Q_(t_room, 'degC'), RH=Q_(rh_room, 'pct'))
            
            # Enthalpy and Humidity Ratio mixing
            h1 = (1 - fresh_air_ratio) * ret_state.h.to('J/kg').m + fresh_air_ratio * out_state.h.to('J/kg').m
            w1 = (1 - fresh_air_ratio) * ret_state.W.to('kg/kg').m + fresh_air_ratio * out_state.W.to('kg/kg').m
            
            # Now we have state1 (mix)
            state_mix = HumidAir(h=Q_(h1, 'J/kg'), W=Q_(w1, 'kg/kg'))
            
            # State 2 (after coil)
            state2 = HumidAir(Tdb=Q_(14.0, 'degC'), RH=Q_(95.0, 'pct'))
            
            m_dot_s = airflow_m3_h / 3600.0
            rho = state_mix.rho.to('kg/m**3').m
            d1 = state_mix.W.to('kg/kg').m
            d2 = state2.W.to('kg/kg').m
            
            gnn = 3600 * m_dot_s * rho * (d1 - d2)
            results[month] = max(0, gnn)
            
        return results
