import math

import pandas as pd


WEAR_PER_FLIGHT_HOUR = 1  # points de maintenance (%) perdus par heure de vol
MAINTENANCE_PRICE_RATIO = 0.00001  # prix d'un point, en fraction du prix d'achat de l'avion
MAINTENANCE_MIN_PRICE = 50  # $ minimum par point


def get_maintenance_level(aircraft):
    """Niveau de maintenance en %, entre 0 et 100."""

    level = aircraft["maintenance_level"]
    return 0.0 if pd.isna(level) else min(max(float(level), 0.0), 100.0)


def get_flight_wear(distance_nm, aircraft):
    """Points de maintenance perdus sur le trajet, 0 si la vitesse de croisière est inconnue (ballons)."""

    speed = aircraft["cruise_speed_kts"]
    if pd.isna(speed) or speed <= 0:
        return 0.0
    return float(distance_nm) / float(speed) * WEAR_PER_FLIGHT_HOUR


def get_maintenance_price(aircraft):
    """Prix en dollars d'un point de maintenance."""

    price = aircraft["purchase_price"]
    return MAINTENANCE_MIN_PRICE if pd.isna(price) else max(float(price) * MAINTENANCE_PRICE_RATIO, MAINTENANCE_MIN_PRICE)


def get_maintenance_cost(points, aircraft):
    """Prix en dollars entiers (le portefeuille est un entier)."""

    return math.ceil(round(points * get_maintenance_price(aircraft), 4))
