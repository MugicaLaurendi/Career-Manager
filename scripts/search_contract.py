import duckdb
import math
import random
import pandas as pd
from datetime import datetime
from pathlib import Path
from math import radians, sin, cos, sqrt, asin

from scripts.config import CONFIG


QUANTITY_OF_CONTRACTS = CONFIG["contracts"]["quantity"]

CONTRACT_TYPES_TUPLE = tuple(CONFIG["contracts"]["types"])

CONTRACT_REWARDS = CONFIG["contracts"]["reward_per_nm"]

DESTINATION_CATEGORIES = tuple(CONFIG["contracts"]["destination_categories"])
WEATHERS = CONFIG["contracts"]["weathers"]
CARGO_WEIGHT_LBS = CONFIG["contracts"]["cargo_weight_lbs"]
PASSENGERS = CONFIG["contracts"]["passengers"]
PASSENGERS_WEIGHT_LBS = CONFIG["contracts"]["passengers_weight_lbs"]

CONTRACT_TEMPLATE = [        
        'contract_category',
        'departure_airport',
        'arrival_airport',
        'arrival_airport_category',
        'distance_nm',
        'cargo',
        'informations',
        'latitude',
        'longitude',
        'altitude_ft',
        'country_code',
        'city_name',
        'departure_hour',
        'departure_weather',
        'reward',
        'user_id'
    ]


def compute_bounding_box(lat_origin, lon_origin, distance_nm):

    # Absolute constant: 1 degree of latitude = 60 nautical miles
    nm_per_degree_lat = 60.0

    # 1. Compute the latitude delta
    delta_lat = distance_nm / nm_per_degree_lat
    
    # 2. Compute the longitude delta (depends on the current latitude)
    # The closer to the poles, the closer together the meridians are
    delta_lon = distance_nm / (nm_per_degree_lat * math.cos(math.radians(lat_origin)))

    # 3. Compute the box coordinates
    lat_min = lat_origin - delta_lat
    lat_max = lat_origin + delta_lat
    lon_min = lon_origin - delta_lon
    lon_max = lon_origin + delta_lon

    return {
        "lat_min": round(lat_min, 6),
        "lat_max": round(lat_max, 6),
        "lon_min": round(lon_min, 6),
        "lon_max": round(lon_max, 6)
    }


def distance_gps(lat1, lon1, lat2, lon2):
    # Mean Earth radius in nautical miles
    # 1 nautical mile = 1.852 km
    R = 6371.0 / 1.852   # ≈ 3440.065 NM

    # Convert degrees to radians
    lat1, lon1, lat2, lon2 = map(radians, [lat1, lon1, lat2, lon2])

    # Differences
    dlat = lat2 - lat1
    dlon = lon2 - lon1

    # Haversine formula
    a = sin(dlat / 2)**2 + cos(lat1) * cos(lat2) * sin(dlon / 2)**2
    c = 2 * asin(sqrt(a))

    # Distance in nautical miles (NM)
    return round(R * c)

def search_airport(airport_icao):
    # CSV file path from the project root folder
    project_root = Path(__file__).resolve().parent.parent
    csv_path_airports = project_root / "data" / "airports.csv"
    if not csv_path_airports.exists():
        raise FileNotFoundError(f"File not found: {csv_path_airports}")

    # In-memory connection
    con = duckdb.connect()

    # Query to get the coordinates of the origin airport
    query = (f"""
        SELECT latitude_deg, longitude_deg
        FROM read_csv_auto('{csv_path_airports.as_posix()}')
        WHERE ident = '{airport_icao}' ;
    """)
    result_origin = con.execute(query).fetchall()
    
    if not result_origin:
        raise ValueError(f"Airport '{airport_icao}' not found in the database")
    
    lat_airport, lon_airport = result_origin[0]

    return [(airport_icao, lat_airport, lon_airport)]


def search_contract(airport_origin: str, contract_type_selected: list, destination_category_selected: list, dist_min: int, dist_max: int) -> pd.DataFrame:



    # CSV file path from the project root folder
    project_root = Path(__file__).resolve().parent.parent
    csv_path_airports = project_root / "data" / "airports.csv"
    if not csv_path_airports.exists():
        raise FileNotFoundError(f"File not found: {csv_path_airports}")

    # In-memory connection
    con = duckdb.connect()

    # Get the coordinates of the origin airport
    airport_origin_info = search_airport(airport_origin)
    lat_airport, lon_airport = airport_origin_info[0][1], airport_origin_info[0][2]

    # Compute the search boxes
    box_min = compute_bounding_box(lat_airport, lon_airport, dist_min)
    box_max = compute_bounding_box(lat_airport, lon_airport, dist_max)

    # Build the condition filtering the arrival airport categories
    if destination_category_selected == [] :
        destination_category_condition = "1=1"  # No airport category filter
    else:
        list_destination_category = [f"'{cat}'" for cat in destination_category_selected]
        destination_category_condition = f"type IN ({', '.join(list_destination_category)})"
        print(destination_category_condition)

    # Query to get the airports within the ring area
    query = (f"""
        SELECT ident, type, latitude_deg, longitude_deg, elevation_ft, iso_country, municipality
        FROM read_csv_auto('{csv_path_airports.as_posix()}')
        WHERE 
        (latitude_deg BETWEEN {box_max['lat_min']} AND {box_max['lat_max']} 
         AND longitude_deg BETWEEN {box_max['lon_min']} AND {box_max['lon_max']})
        AND NOT 
        (latitude_deg BETWEEN {box_min['lat_min']} AND {box_min['lat_max']} 
         AND longitude_deg BETWEEN {box_min['lon_min']} AND {box_min['lon_max']})
         AND {destination_category_condition}
    """)
    airports_df = con.execute(query).df()


    # Number of contracts to select per mission category
    quantity_to_select_by_category = min(QUANTITY_OF_CONTRACTS, len(airports_df)) // len(CONTRACT_TYPES_TUPLE)


    # Initialize the contracts dataframe
    contracts_df = pd.DataFrame(data= None, columns=CONTRACT_TEMPLATE)
    print(contracts_df)
    
    # Generate contracts for each mission type
    for contract_type in contract_type_selected:
            selected_airports = airports_df.sample(n=quantity_to_select_by_category, replace=False) if len(airports_df) >= quantity_to_select_by_category else airports_df.sample(n=quantity_to_select_by_category, replace=True)
            for id, row in selected_airports.iterrows():
                contract = pd.DataFrame([{
                    'contract_category': contract_type,
                    'departure_airport': airport_origin,
                    'arrival_airport': row['ident'],
                    'arrival_airport_category': row['type'],
                    'distance_nm': None,
                    'cargo': None,
                    'informations': None,
                    'latitude': row['latitude_deg'],
                    'longitude': row['longitude_deg'],
                    'altitude_ft': row['elevation_ft'],
                    'country_code': row['iso_country'],
                    'city_name': row['municipality'],
                    'departure_hour': None,
                    'departure_weather': None,
                    'reward': None,
                    'user_id': None
                }])
                contracts_df = pd.concat([contracts_df, contract], ignore_index=True)
    print(contracts_df)


    for index, row in contracts_df.iterrows():

            
        # -------------------------------------------------- CARGO --------------------------------------------------   
        
        if row['contract_category'] == "Cargo":
    
            # Compute the distance to each arrival airport
            distance = distance_gps(lat_airport, lon_airport, row['latitude'], row['longitude'])

            # Compute the reward of each contract
            reward = distance * CONTRACT_REWARDS[row['contract_category']]
        
            # Add the departure hour and weather (random values)
            departure_hour = f"{random.randint(0, 23)}:{random.randint(0, 59):02d}"
            departure_weather = random.choice(WEATHERS)

            # Add the cargo
            cargo = f"{random.randint(*CARGO_WEIGHT_LBS)} lbs"  # Cargo weight in pounds


        # -------------------------------------------------- PASSENGER --------------------------------------------------   

        if row['contract_category'] == "Passenger":
    
            # Compute the distance to each arrival airport
            distance = distance_gps(lat_airport, lon_airport, row['latitude'], row['longitude'])

            # Compute the reward of each contract
            reward = distance * CONTRACT_REWARDS[row['contract_category']]
        
            # Add the departure hour and weather (random values)
            departure_hour = f"{random.randint(0, 23)}:{random.randint(0, 59):02d}"
            departure_weather = random.choice(WEATHERS)

            # Add the passengers
            cargo = f" {random.randint(*PASSENGERS)} persons ({random.randint(*PASSENGERS_WEIGHT_LBS)} lbs)"  # Number of passengers and total weight


        # ---------------- Update the contracts dataframe ----------------

        contracts_df.loc[index] = {
            'contract_category': row['contract_category'],
            'departure_airport': row['departure_airport'],
            'arrival_airport': row['arrival_airport'],
            'arrival_airport_category': row['arrival_airport_category'],
            'distance_nm': distance,
            'cargo': cargo,
            'informations': row['informations'],
            'latitude': row['latitude'],
            'longitude': row['longitude'],
            'altitude_ft': row['altitude_ft'],
            'country_code': row['country_code'],
            'city_name': row['city_name'],
            'departure_hour': departure_hour,
            'departure_weather': departure_weather,
            'reward': reward,
            'user_id': row['user_id']
        }

    


    print(f"{datetime.now()} - {len(contracts_df)} contracts found from {airport_origin} with the selected criteria.")
    return contracts_df
