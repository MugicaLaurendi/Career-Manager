import duckdb

from scripts.paths import DATABASE_PATH, prepare_user_dir


SCHEMA = """
    CREATE SEQUENCE IF NOT EXISTS users_aircrafts_id_seq;
    CREATE SEQUENCE IF NOT EXISTS user_id_seq;
    CREATE SEQUENCE IF NOT EXISTS loans_id_seq;
    CREATE SEQUENCE IF NOT EXISTS bank_transactions_id_seq;

    CREATE TABLE IF NOT EXISTS contracts_accepted (
        contract_category VARCHAR,
        departure_airport VARCHAR,
        arrival_airport VARCHAR,
        arrival_airport_category VARCHAR,
        distance_nm INTEGER,
        cargo VARCHAR,
        informations VARCHAR,
        latitude FLOAT,
        longitude FLOAT,
        altitude_ft FLOAT,
        country_code VARCHAR,
        city_name VARCHAR,
        departure_hour VARCHAR,
        departure_weather VARCHAR,
        reward INTEGER,
        user_id INTEGER
    );

    CREATE TABLE IF NOT EXISTS contracts_historical (
        status VARCHAR,
        reward INTEGER,
        date DATE,
        contract_category VARCHAR,
        departure_airport VARCHAR,
        arrival_airport VARCHAR,
        arrival_airport_category VARCHAR,
        distance_nm INTEGER,
        cargo VARCHAR,
        informations VARCHAR,
        latitude FLOAT,
        longitude FLOAT,
        altitude_ft FLOAT,
        country_code VARCHAR,
        city_name VARCHAR,
        departure_hour VARCHAR,
        departure_weather VARCHAR,
        user_id INTEGER
        
    );

    -- Added later (NULL for older saves): estimated flight time and distance actually flown
    -- (a contract with intermediate stops only counts its last leg, the stops are logged as "fly to")
    ALTER TABLE contracts_historical ADD COLUMN IF NOT EXISTS flight_time_h FLOAT;
    ALTER TABLE contracts_historical ADD COLUMN IF NOT EXISTS flown_nm INTEGER;

    CREATE TABLE IF NOT EXISTS users_aircrafts (
        id INTEGER PRIMARY KEY DEFAULT nextval('users_aircrafts_id_seq'),
        user_id INTEGER,
        id_aircraft INTEGER,
        aircraft_model VARCHAR,
        hangar_location VARCHAR,
        fuel_level FLOAT,
        maintenance_level FLOAT,
        purchase_date DATE,
        manufacturer VARCHAR,
        category VARCHAR,
        engine_type VARCHAR,
        max_speed_kts INTEGER,
        cruise_speed_kts INTEGER,
        range_nm INTEGER,
        avg_fuel_consumption_gal_h FLOAT,
        service_ceiling_ft INTEGER,
        max_payload_kg INTEGER,
        max_passengers INTEGER,
        purchase_price INTEGER
    );

    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY DEFAULT nextval('user_id_seq'),
        username VARCHAR,
        wallet INTEGER,
        current_aircraft INTEGER,
        current_location VARCHAR
    );

    CREATE TABLE IF NOT EXISTS loans (
        id INTEGER PRIMARY KEY DEFAULT nextval('loans_id_seq'),
        user_id INTEGER,
        start_date DATE,
        amount INTEGER,
        remaining INTEGER,
        rate_percent INTEGER,
        interest_paid BIGINT
    );

    CREATE TABLE IF NOT EXISTS bank_transactions (
        id INTEGER PRIMARY KEY DEFAULT nextval('bank_transactions_id_seq'),
        user_id INTEGER,
        date TIMESTAMP,
        category VARCHAR,
        description VARCHAR,
        amount INTEGER,
        balance INTEGER
    );
"""


def init_database():
    """Prepare the save folder and create missing tables (existing ones are left untouched)."""

    prepare_user_dir()
    with duckdb.connect(str(DATABASE_PATH)) as con:
        con.execute(SCHEMA)
