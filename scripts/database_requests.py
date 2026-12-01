import duckdb
import numpy as np
import pandas as pd
import time
from contextlib import contextmanager
from pathlib import Path
from datetime import datetime

from scripts.paths import DATABASE_PATH as DATABASE_FILE
from scripts.fuel import get_fuel_capacity, get_fuel_consumption, get_fuel_cost, get_fuel_remaining
from scripts.maintenance import get_flight_wear, get_maintenance_cost, get_maintenance_level
from scripts.loans import LOAN_OFFERS, MAX_TOTAL_RATE, get_down_payment, get_interest


DATABASE_PATH = str(DATABASE_FILE)


def add_contract_accepted(contract_data, user_id):
    
    # Connexion en mémoire
    con = duckdb.connect(DATABASE_PATH)

    query = """
        INSERT INTO contracts_accepted (
            contract_category,
            departure_airport,
            arrival_airport,
            arrival_airport_category,
            distance_nm,
            cargo,
            informations,
            latitude,
            longitude,
            altitude_ft,
            country_code,
            city_name,
            departure_hour,
            departure_weather,
            reward,
            user_id
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """
    params = (
        contract_data.contract_category,
        contract_data.departure_airport,
        contract_data.arrival_airport,
        contract_data.arrival_airport_category,
        contract_data.distance_nm,
        contract_data.cargo,
        contract_data.informations,
        contract_data.latitude,
        contract_data.longitude,
        contract_data.altitude_ft,
        contract_data.country_code,
        contract_data.city_name,
        contract_data.departure_hour,
        contract_data.departure_weather,
        contract_data.reward,
        user_id,
    )
    result = con.execute(query, params).df()
    print(f"{datetime.now()} - Contract added for user {user_id}")


def get_contract_accepted(user_id):
    
    # Connexion en mémoire
    con = duckdb.connect(DATABASE_PATH)

    query = "SELECT * FROM contracts_accepted WHERE user_id = ?;"
    result = con.execute(query, (user_id,)).df()
    return result

def drop_contract_accepted(user_id):

    # Connexion en mémoire
    con = duckdb.connect(DATABASE_PATH)

    query = "DELETE FROM contracts_accepted WHERE user_id = ?;"
    result = con.execute(query, (user_id,)).df()
    return result

def add_contract_historical(contract_data, user_id, status):
    
    # Connexion en mémoire
    con = duckdb.connect(DATABASE_PATH)

    # Extract the first row if contract_data is a DataFrame
    if hasattr(contract_data, 'iloc'):
        contract_data = contract_data.iloc[0]

    query = """
        INSERT INTO contracts_historical (
            contract_category,
            departure_airport,
            arrival_airport,
            arrival_airport_category,
            distance_nm,
            cargo,
            informations,
            latitude,
            longitude,
            altitude_ft,
            country_code,
            city_name,
            departure_hour,
            departure_weather,
            reward,
            user_id,
            status,
            date
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """
    params = (
        contract_data['contract_category'],
        contract_data['departure_airport'],
        contract_data['arrival_airport'],
        contract_data['arrival_airport_category'],
        contract_data['distance_nm'],
        contract_data['cargo'],
        contract_data['informations'],
        contract_data['latitude'],
        contract_data['longitude'],
        contract_data['altitude_ft'],
        contract_data['country_code'],
        contract_data['city_name'],
        contract_data['departure_hour'],
        contract_data['departure_weather'],
        contract_data['reward'],
        user_id,
        status,
        datetime.now(),
    )
    # DuckDB cannot bind numpy scalars (e.g. numpy.int32) -> convert to native Python types
    params = tuple(p.item() if isinstance(p, np.generic) else p for p in params)
    result = con.execute(query, params).df()
    return result

def get_contract_historical(user_id):
    
    # Connexion en mémoire
    con = duckdb.connect(DATABASE_PATH)

    query = "SELECT * FROM contracts_historical WHERE user_id = ?;"
    result = con.execute(query, (user_id,)).df()
    return result

def get_all_users():

    # Connexion en mémoire
    con = duckdb.connect(DATABASE_PATH)

    query = "SELECT id, username FROM users ORDER BY username;"
    result = con.execute(query).df()
    return result

def create_user(username):

    username = username.strip()

    existing_users = get_all_users()
    if not existing_users.empty and username.lower() in existing_users['username'].str.lower().values:
        return None

    # Connexion en mémoire
    con = duckdb.connect(DATABASE_PATH)

    default_location = "LFCH"

    # La séquence user_id_seq n'est pas synchronisée avec les id insérés manuellement
    # dans les anciennes bases, on calcule donc l'id explicitement.
    next_id = con.execute("SELECT COALESCE(MAX(id), 0) + 1 FROM users;").fetchone()[0]
    con.execute(
        "INSERT INTO users (id, username, wallet, current_location) VALUES (?, ?, ?, ?);",
        (next_id, username, 0, default_location),
    )
    user_id = next_id
    income_to_wallet(user_id, 10000, "Starting balance", "New profile")

    starter_aircraft = pd.Series({
        'id': 20,
        'name': "Cessna 172 Skyhawk (G1000)",
        'manufacturer': "Cessna",
        'category': "General Aviation",
        'engine_type': "Piston",
        'max_speed_kts': 127,
        'cruise_speed_kts': 122,
        'range_nm': 640,
        'avg_fuel_consumption_gal_h': 9,
        'service_ceiling_ft': 14000,
        'max_payload_kg': 385,
        'max_passengers': 4,
        'price_usd': 745000,
    })
    aircraft_id = add_user_aircraft(user_id, default_location, starter_aircraft)

    con.execute("UPDATE users SET current_aircraft = ? WHERE id = ?;", (aircraft_id, user_id))

    print(f"{datetime.now()} - New profile created: '{username}' (user_id={user_id})")
    return user_id

def delete_user(user_id):

    # Connexion en mémoire
    con = duckdb.connect(DATABASE_PATH)

    for table, column in [
        ("contracts_accepted", "user_id"),
        ("contracts_historical", "user_id"),
        ("users_aircrafts", "user_id"),
        ("loans", "user_id"),
        ("bank_transactions", "user_id"),
        ("users", "id"),
    ]:
        con.execute(f"DELETE FROM {table} WHERE {column} = ?;", (user_id,))

    print(f"{datetime.now()} - Profile deleted (user_id={user_id})")

def get_user_intels(user_id):

    # Connexion en mémoire
    con = duckdb.connect(DATABASE_PATH)

    query = "SELECT username, wallet, current_aircraft, current_location FROM users WHERE id = ?;"
    result = con.execute(query, (user_id,)).df()
    return result

def get_user_location(user_id):

    # Connexion en mémoire
    con = duckdb.connect(DATABASE_PATH)

    query = "SELECT current_location FROM users WHERE id = ?;"
    result = con.execute(query, (user_id,)).df()
    return result

@contextmanager
def _transaction():
    """Connexion dont toutes les écritures sont validées ensemble, ou annulées en cas d'erreur."""

    with duckdb.connect(DATABASE_PATH) as con:
        con.begin()
        try:
            yield con
            con.commit()
        except Exception:
            con.rollback()
            raise

def _move_money(con, user_id, amount, category, description, allow_overdraft=False):
    """Modifie le portefeuille et enregistre le mouvement (amount négatif pour une dépense).

    Tout mouvement d'argent doit passer par ici. Renvoie False, sans rien écrire, si le portefeuille est insuffisant.
    """

    # DuckDB cannot bind numpy scalars -> convert to native Python types
    amount = int(amount)
    row = con.execute(
        "UPDATE users SET wallet = wallet + ? WHERE id = ? AND (? OR wallet + ? >= 0) RETURNING wallet;",
        (amount, user_id, amount >= 0 or allow_overdraft, amount),
    ).fetchone()
    if row is None:
        return False
    con.execute(
        "INSERT INTO bank_transactions (user_id, date, category, description, amount, balance) VALUES (?, ?, ?, ?, ?, ?);",
        (user_id, datetime.now(), category, description, amount, row[0]),
    )
    print(f"{datetime.now()} - Updating wallet for user {user_id}: {amount:+} $ ({category})")
    return True

def income_to_wallet(user_id, income, category, description):

    with _transaction() as con:
        _move_money(con, user_id, income, category, description)

def expense_from_wallet(user_id, expense, category, description):

    with _transaction() as con:
        _move_money(con, user_id, -expense, category, description, allow_overdraft=True)

def get_bank_transactions(user_id):

    with duckdb.connect(DATABASE_PATH) as con:
        return con.execute(
            "SELECT date, category, description, amount, balance FROM bank_transactions WHERE user_id = ? ORDER BY id DESC;",
            (user_id,),
        ).df()

def get_loans(user_id):
    """Prêts en cours (non remboursés)."""

    with duckdb.connect(DATABASE_PATH) as con:
        return con.execute(
            "SELECT id, start_date, amount, remaining, rate_percent, interest_paid FROM loans WHERE user_id = ? AND remaining > 0 ORDER BY id;",
            (user_id,),
        ).df()

def take_loan(user_id, amount):
    """Souscrit une offre de prêt : l'apport est débité du portefeuille et déduit du capital à rembourser.

    Renvoie None si le prêt est accordé, sinon la raison du refus ("rate" ou "down_payment").
    """

    rate = LOAN_OFFERS[amount]
    down_payment = get_down_payment(amount)
    with _transaction() as con:
        total_rate = con.execute(
            "SELECT COALESCE(SUM(rate_percent), 0) FROM loans WHERE user_id = ? AND remaining > 0;", (user_id,)
        ).fetchone()[0]
        if total_rate + rate > MAX_TOTAL_RATE:
            return "rate"
        wallet = con.execute("SELECT wallet FROM users WHERE id = ?;", (user_id,)).fetchone()[0]
        if down_payment > 0 and wallet < down_payment:
            return "down_payment"
        loan_id = con.execute(
            "INSERT INTO loans (user_id, start_date, amount, remaining, rate_percent, interest_paid) VALUES (?, ?, ?, ?, ?, 0) RETURNING id;",
            (user_id, datetime.now().date(), amount, amount - down_payment, rate),
        ).fetchone()[0]
        # L'apport est versé avant le prêt : il ne peut pas être payé avec l'argent emprunté
        if down_payment > 0:
            _move_money(con, user_id, -down_payment, "Loan down payment", f"Loan #{loan_id}")
        _move_money(con, user_id, amount, "Loan", f"Loan #{loan_id} ({rate} % per contract)")
    return None

def repay_loan(user_id, loan_id, amount):
    """Rembourse tout ou partie du capital d'un prêt.

    Renvoie le montant remboursé, ou None si le portefeuille est insuffisant.
    """

    with _transaction() as con:
        row = con.execute(
            "SELECT remaining FROM loans WHERE id = ? AND user_id = ?;", (int(loan_id), user_id)
        ).fetchone()
        amount = min(int(amount), row[0]) if row else 0
        if amount <= 0:
            return 0
        if not _move_money(con, user_id, -amount, "Loan repayment", f"Loan #{loan_id}"):
            return None
        con.execute("UPDATE loans SET remaining = remaining - ? WHERE id = ?;", (amount, int(loan_id)))
    return amount

def pay_contract_reward(user_id, reward, description):
    """Crédite la récompense d'un contrat puis prélève les intérêts des prêts. Renvoie (récompense, intérêts)."""

    reward = int(reward)
    total_interest = 0
    with _transaction() as con:
        _move_money(con, user_id, reward, "Contract", description)
        loans = con.execute(
            "SELECT id, rate_percent FROM loans WHERE user_id = ? AND remaining > 0 ORDER BY id;", (user_id,)
        ).fetchall()
        for loan_id, rate in loans:
            interest = get_interest(reward, rate)
            if interest <= 0:
                continue
            _move_money(con, user_id, -interest, "Loan interest", f"Loan #{loan_id} ({rate} % of {description})", allow_overdraft=True)
            con.execute("UPDATE loans SET interest_paid = interest_paid + ? WHERE id = ?;", (interest, loan_id))
            total_interest += interest
    return reward, total_interest

def update_user_location(user_id, new_location):

    # Connexion en mémoire
    con = duckdb.connect(DATABASE_PATH)

    query = "UPDATE users SET current_location = ? WHERE id = ?;"
    result = con.execute(query, (new_location, user_id)).df()
    print(f"{datetime.now()} - Location updated for user {user_id}: {new_location}")
    return result

def update_user_current_aircraft(user_id, new_aircraft):

    # Connexion en mémoire
    con = duckdb.connect(DATABASE_PATH)

    query = "UPDATE users SET current_aircraft = ? WHERE id = ?;"
    result = con.execute(query, (new_aircraft, user_id)).df()
    print(f"{datetime.now()} - Aircraft updated for user {user_id}: {new_aircraft}")
    return result

def get_users_aircrafts_name(user_id,aircraft_id):

    # Connexion en mémoire
    con = duckdb.connect(DATABASE_PATH)

    query = "SELECT aircraft_model FROM users_aircrafts WHERE user_id = ? AND id = ?;"
    result = con.execute(query, (user_id, aircraft_id)).df()
    return result

def get_user_current_aircraft(user_id):
    
    # Connexion en mémoire
    con = duckdb.connect(DATABASE_PATH)

    query = ("""
        SELECT
            users_aircrafts.aircraft_model,
            users_aircrafts.fuel_level,
            users_aircrafts.maintenance_level,
            users_aircrafts.purchase_date,
            users_aircrafts.purchase_price,
            users_aircrafts.manufacturer,
            users_aircrafts.category,
            users_aircrafts.engine_type,
            users_aircrafts.max_speed_kts,
            users_aircrafts.cruise_speed_kts,
            users_aircrafts.range_nm,
            users_aircrafts.avg_fuel_consumption_gal_h,
            users_aircrafts.service_ceiling_ft,
            users_aircrafts.max_payload_kg,
            users_aircrafts.max_passengers,
            users_aircrafts.id_aircraft,
            users_aircrafts.id
        FROM users_aircrafts
        INNER JOIN users ON users_aircrafts.id = users.current_aircraft
        WHERE users.id = ?;
    """)
    result = con.execute(query, (user_id,)).df()
    return result

def consume_fuel(user_id, distance_nm):
    """Retire de l'avion actif le carburant du trajet (réservoir vide au minimum) et renvoie les gallons consommés."""

    aircraft = get_user_current_aircraft(user_id).iloc[0]
    capacity = get_fuel_capacity(aircraft["id_aircraft"])
    if capacity == 0:
        return 0.0

    remaining = get_fuel_remaining(aircraft)
    consumed = min(get_fuel_consumption(distance_nm, aircraft), remaining)
    new_level = (remaining - consumed) / capacity * 100

    with duckdb.connect(DATABASE_PATH) as con:
        con.execute(
            "UPDATE users_aircrafts SET fuel_level = ? WHERE id = ? AND user_id = ?;",
            (new_level, int(aircraft["id"]), user_id),
        )
    print(f"{datetime.now()} - Fuel consumed by user {user_id}: {consumed:.1f} gal over {distance_nm} nm")
    return consumed

def apply_flight_wear(user_id, distance_nm):
    """Use l'avion actif selon la durée du trajet (0 % au minimum)."""

    aircraft = get_user_current_aircraft(user_id).iloc[0]
    new_level = max(get_maintenance_level(aircraft) - get_flight_wear(distance_nm, aircraft), 0)

    with duckdb.connect(DATABASE_PATH) as con:
        con.execute(
            "UPDATE users_aircrafts SET maintenance_level = ? WHERE id = ? AND user_id = ?;",
            (new_level, int(aircraft["id"]), user_id),
        )
    print(f"{datetime.now()} - Maintenance level for user {user_id}: {new_level:.1f} %")

def _pay_aircraft_service(user_id, aircraft, cost, column, new_level):
    """Débite le portefeuille et met à jour un niveau de l'avion. Renvoie False si le portefeuille est insuffisant.

    column est un nom de colonne interne (non fourni par l'utilisateur).
    """

    # Paiement et service dans la même transaction : jamais l'un sans l'autre
    category = "Fuel" if column == "fuel_level" else "Maintenance"
    with _transaction() as con:
        if not _move_money(con, user_id, -cost, category, aircraft["aircraft_model"]):
            return False
        con.execute(
            f"UPDATE users_aircrafts SET {column} = ? WHERE id = ? AND user_id = ?;",
            (new_level, int(aircraft["id"]), user_id),
        )
    return True

def maintain_aircraft(user_id, points):
    """Remonte le niveau de maintenance de l'avion actif et débite le portefeuille.

    Renvoie (points ajoutés, coût), ou None si le portefeuille est insuffisant.
    """

    aircraft = get_user_current_aircraft(user_id).iloc[0]
    level = get_maintenance_level(aircraft)
    added = min(float(points), 100 - level)
    if added <= 0:
        return 0.0, 0

    cost = get_maintenance_cost(added, aircraft)
    if not _pay_aircraft_service(user_id, aircraft, cost, "maintenance_level", min(level + added, 100)):
        return None
    print(f"{datetime.now()} - Maintenance for user {user_id}: {added:.1f} points, - {cost} $")
    return added, cost

def refuel_aircraft(user_id, gallons):
    """Ajoute du carburant à l'avion actif et débite le portefeuille.

    Renvoie (gallons ajoutés, coût), ou None si le portefeuille est insuffisant.
    """

    aircraft = get_user_current_aircraft(user_id).iloc[0]
    capacity = get_fuel_capacity(aircraft["id_aircraft"])
    remaining = get_fuel_remaining(aircraft)
    added = min(float(gallons), capacity - remaining)
    if added <= 0:
        return 0.0, 0

    cost = get_fuel_cost(added)
    new_level = min((remaining + added) / capacity * 100, 100)

    if not _pay_aircraft_service(user_id, aircraft, cost, "fuel_level", new_level):
        return None
    print(f"{datetime.now()} - Refuel for user {user_id}: {added:.1f} gal, - {cost} $")
    return added, cost

def get_users_aircrafts(user_id):

    # Connexion en mémoire
    con = duckdb.connect(DATABASE_PATH)

    query = "SELECT id, aircraft_model, hangar_location, fuel_level, maintenance_level, purchase_price, purchase_date FROM users_aircrafts WHERE user_id = ?;"
    result = con.execute(query, (user_id,)).df()
    return result

def add_user_aircraft(user_id: int, aircraft_location: str, aircraft_data: pd.Series):
    
    # Connexion en mémoire
    con = duckdb.connect(DATABASE_PATH)

    query = """
        INSERT INTO users_aircrafts (
            user_id,
            id_aircraft,
            aircraft_model,
            hangar_location,
            fuel_level,
            maintenance_level,
            purchase_date,
            manufacturer,
            category,
            engine_type,
            max_speed_kts,
            cruise_speed_kts,
            range_nm,
            avg_fuel_consumption_gal_h,
            service_ceiling_ft,
            max_payload_kg,
            max_passengers,
            purchase_price
        ) VALUES (?, ?, ?, ?, 100, 100, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        RETURNING id
    """
    params = (
        user_id,
        int(aircraft_data['id']),
        aircraft_data['name'],
        aircraft_location,
        datetime.now().date(),
        aircraft_data['manufacturer'],
        aircraft_data['category'],
        aircraft_data['engine_type'],
        aircraft_data['max_speed_kts'],
        aircraft_data['cruise_speed_kts'],
        aircraft_data['range_nm'],
        aircraft_data['avg_fuel_consumption_gal_h'],
        aircraft_data['service_ceiling_ft'],
        aircraft_data['max_payload_kg'],
        aircraft_data['max_passengers'],
        aircraft_data['price_usd'],
    )
    # DuckDB cannot bind numpy scalars -> convert to native Python types (missing catalog values -> NULL)
    params = tuple(p.item() if isinstance(p, np.generic) else p for p in params)
    params = tuple(None if pd.isna(p) else p for p in params)
    aircraft_id = con.execute(query, params).fetchone()[0]
    print(f"{datetime.now()} - Aircraft '{aircraft_data['name']}' added to user {user_id}'s collection at location {aircraft_location}")
    return aircraft_id

def check_airport_location(airport_oaci):
    # Chemin du fichier CSV depuis le dossier racine du projet
    project_root = Path(__file__).resolve().parent.parent
    csv_path_airports = project_root / "data" / "airports.csv"
    if not csv_path_airports.exists():
        raise FileNotFoundError(f"Fichier introuvable : {csv_path_airports}")

    # Connexion en mémoire
    con = duckdb.connect()

    # Requête pour vérifier l'existence de l'aéroport
    # Le chemin du CSV est un chemin interne (non fourni par l'utilisateur) ;
    # seul l'OACI saisi par l'utilisateur est paramétré.
    query = f"""
        SELECT COUNT(*)
        FROM read_csv_auto('{csv_path_airports.as_posix()}')
        WHERE ident = ?;
    """
    result = con.execute(query, (airport_oaci,)).df()

    if result.iloc[0, 0] > 0:
        print(f"{datetime.now()} - Airport '{airport_oaci}' found in database.")
        return True # Retourne True si l'aéroport existe, sinon False
    else:
        print(f"{datetime.now()} - Airport '{airport_oaci}' NOT found in database.")
        return False
    
def get_airport_location(airport_oaci):
    # Chemin du fichier CSV depuis le dossier racine du projet
    project_root = Path(__file__).resolve().parent.parent
    csv_path_airports = project_root / "data" / "airports.csv"
    if not csv_path_airports.exists():
        raise FileNotFoundError(f"Fichier introuvable : {csv_path_airports}")

    # Connexion en mémoire
    con = duckdb.connect()

    # Requête pour vérifier l'existence de l'aéroport
    query = f"""
        SELECT "latitude_deg","longitude_deg"
        FROM read_csv_auto('{csv_path_airports.as_posix()}')
        WHERE ident = ?;
    """
    result = con.execute(query, (airport_oaci,)).df()

    if result.empty:
        print(f"{datetime.now()} - Airport '{airport_oaci}' NOT found in database.")
        return []
    else:
        print(f"{datetime.now()} - Airport '{airport_oaci}' found in database.")
        return [result.loc[0,"latitude_deg"], result.loc[0,"longitude_deg"]]