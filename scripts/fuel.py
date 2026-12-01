import math
from functools import lru_cache

import pandas as pd

from scripts.paths import DATA_DIR


FUEL_PRICE_PER_GAL = 6  # $ par gallon, tous types de carburant confondus


@lru_cache(maxsize=1)
def _fuel_capacities():
    df = pd.read_csv(DATA_DIR / "aircraft.csv", usecols=["id", "fuel_capacity_gal"])
    return dict(zip(df["id"], df["fuel_capacity_gal"]))


def get_fuel_capacity(id_aircraft):
    """Capacité du réservoir en gallons, 0 pour un appareil sans carburant (planeur, électrique, ballon)."""

    if pd.isna(id_aircraft):
        return 0.0
    capacity = _fuel_capacities().get(int(id_aircraft))
    return 0.0 if pd.isna(capacity) else float(capacity)


def get_fuel_consumption(distance_nm, aircraft):
    """Carburant nécessaire en gallons : temps de vol en croisière (h) x consommation (gal/h)."""

    speed = aircraft["cruise_speed_kts"]
    consumption = aircraft["avg_fuel_consumption_gal_h"]
    if get_fuel_capacity(aircraft["id_aircraft"]) == 0 or pd.isna(speed) or pd.isna(consumption) or speed <= 0:
        return 0.0
    return float(distance_nm) / float(speed) * float(consumption)


def get_fuel_remaining(aircraft):
    """Carburant à bord en gallons."""

    level = aircraft["fuel_level"]
    return 0.0 if pd.isna(level) else get_fuel_capacity(aircraft["id_aircraft"]) * float(level) / 100


def get_fuel_cost(gallons):
    """Prix en dollars entiers (le portefeuille est un entier)."""

    return math.ceil(round(gallons * FUEL_PRICE_PER_GAL, 4))
