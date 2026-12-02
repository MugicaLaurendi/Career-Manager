import math

import pandas as pd

from scripts.config import CONFIG


WEAR_PER_FLIGHT_HOUR = CONFIG["maintenance"]["wear_per_flight_hour"]
MAINTENANCE_PRICE_RATIO = CONFIG["maintenance"]["price_ratio"]
MAINTENANCE_MIN_PRICE = CONFIG["maintenance"]["min_price"]


def get_maintenance_level(aircraft):
    """Maintenance level in %, between 0 and 100."""

    level = aircraft["maintenance_level"]
    return 0.0 if pd.isna(level) else min(max(float(level), 0.0), 100.0)


def get_flight_wear(distance_nm, aircraft):
    """Maintenance points lost over the trip, 0 if the cruise speed is unknown (balloons)."""

    speed = aircraft["cruise_speed_kts"]
    if pd.isna(speed) or speed <= 0:
        return 0.0
    return float(distance_nm) / float(speed) * WEAR_PER_FLIGHT_HOUR


def get_maintenance_price(aircraft):
    """Price in dollars of one maintenance point."""

    price = aircraft["purchase_price"]
    return MAINTENANCE_MIN_PRICE if pd.isna(price) else max(float(price) * MAINTENANCE_PRICE_RATIO, MAINTENANCE_MIN_PRICE)


def get_maintenance_cost(points, aircraft):
    """Price in whole dollars (the wallet is an integer)."""

    return math.ceil(round(points * get_maintenance_price(aircraft), 4))
