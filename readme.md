# ✈️ Career Manager

Career Manager is a (Streamlit) web application for managing a pilot's career. You choose a profile, accept contracts randomly generated around your location, fly them with your aircraft, collect the reward and invest in new aircraft.

Airport data comes from [OurAirports](https://ourairports.com/data/) and the game database is a local DuckDB file: no server or external account is needed.

The application is meant to be permissive. Eventually, it will track your actions in Microsoft Flight Simulator 2024, but it will not penalize any "abnormal" movement: you are free to use teleportation.

## Features

- **Profiles**: select, create (with an optional picture) and delete pilot profiles. There is no password.
- **Contracts**: search from an airport (ICAO code), with filters for contract type (`Cargo`, `Passenger`), destination airport category and distance range. Results are shown on a map and in a table, along with the details of the selected contract.
- **Navigation** (landing tab): follow the current contract on a map, complete it (reward credited, location updated) or abort it. *Fly to* lets you travel to any airport without a contract (e.g. an intermediate stop).
- **Logbook**: contract history with totals (flights, nm flown, flight hours, earnings).
- **Hangar**: current aircraft details, list of owned aircraft, switching of the current aircraft, and (paid) refueling and maintenance.
- **Fuel**: each flight consumes `distance / cruise speed × hourly consumption`. A contract is flown from the pilot's current location to its arrival airport and cannot be completed without enough fuel on board; if the trip needs more than a full tank, the pilot is asked to make an intermediate stop with *Fly to*. A *Fly to* with too little fuel only shows a warning, but at 0 % no *Fly to* can be made. The price per gallon is set in `scripts/fuel.py`.
- **Maintenance**: each flight hour wears the aircraft by 1 %. As with fuel, at 0 % the aircraft can no longer fly. Wear and prices are set in `scripts/maintenance.py`.
- **Shop**: aircraft catalog (thumbnails, specifications, prices). A purchase debits your wallet and places the aircraft in the hangar of an airport of your choice.
- **Bank**: loans and transaction history. Until a loan is repaid, its interest is taken as a percentage of the reward of each completed contract; the principal can be repaid freely, in one or more payments. A 25 % down payment is required and deducted from the principal to repay, except for the $10,000 loan. Offers are defined in `scripts/loans.py`.
- **Sidebar**: profile picture, wallet, current aircraft, current location and logout.

## Installation

On Windows 10 or 11 (64-bit), nothing needs to be installed beforehand: download the project (`git clone`, or **Code > Download ZIP** on GitHub), extract it, then double-click `start.bat`.

On first launch, `start.bat` downloads [uv](https://docs.astral.sh/uv/), Python 3.12 and the libraries listed in `requirements.lock` into the local `runtime/` folder (about 150 MB, Internet required). Nothing is installed elsewhere on the machine: deleting `runtime/` uninstalls everything. The following launches start directly. An Internet connection is still required for the map tiles.

Safeguards:

- the uv download is checked against its SHA-256 hash before being run, and every library against the hashes in `requirements.lock`;
- the installation happens in `runtime.tmp/` and only replaces `runtime/` once complete, so an interrupted installation is simply restarted on the next launch;
- when `requirements.lock`, the Python version or the uv version changes, `runtime/` is reinstalled automatically.

On another system, install Python 3.10 or later, then:

```bash
pip install -r requirements.txt
```

## Running

On Windows, `start.bat` installs `runtime/` if needed, then launches the application:

```batch
start.bat
```

Or directly, from the project root:

```bash
streamlit run app.py
```

Launching from the root lets Streamlit read `.streamlit/config.toml`.

## Libraries

`requirements.txt` lists the libraries the code uses. `requirements.lock` pins the exact version and hash of every library, including indirect ones: this is what `start.bat` installs. After changing `requirements.txt`, regenerate the lock from the project root (after a first launch of `start.bat`):

```powershell
$env:UV_NO_CONFIG = "1"
runtime\uv\uv.exe pip compile requirements.txt -o requirements.lock --generate-hashes --no-cache --python runtime\python\python.exe
```

Then commit both files: on their next launch, players get the new libraries automatically. Python and uv versions are set at the top of `start.bat` (`PYTHON_VERSION`, `UV_VERSION`, `UV_SHA256`).

## Project structure

```
Career-Manager/
├── app.py                      # Entry point: login, sidebar and tabs
├── start.bat                   # Windows launcher
├── config.yml                  # Main settings: game balance, defaults, map
├── requirements.txt            # Libraries used by the code
├── requirements.lock           # Exact versions and hashes installed by start.bat
├── runtime/                    # Created by start.bat (not committed): uv, Python, libraries
├── .streamlit/config.toml      # Interface theme
├── tabs/                       # One module per tab / screen
│   ├── login.py                #   profile selection and management
│   ├── sidebar.py              #   pilot information
│   ├── contracts.py            #   contract search and acceptance
│   ├── navigation.py           #   Navigation tab: current contract, fly to
│   ├── logbook.py              #   Logbook tab: contract history and totals
│   ├── hangar.py               #   current aircraft and aircraft list
│   ├── shop.py                 #   aircraft purchase
│   └── bank.py                 #   loans and transaction history
├── scripts/
│   ├── config.py               # Loads config.yml
│   ├── database_requests.py    # DuckDB queries (users, contracts, aircraft)
│   ├── search_contract.py      # Airport search and contract generation
│   ├── init_database.py        # Table creation
│   ├── fuel.py                 # Fuel calculations
│   ├── maintenance.py          # Wear and maintenance calculations
│   ├── loans.py                # Loan offers and interest calculation
│   ├── aircraft_image.py       # Aircraft images and thumbnails
│   └── profile_image.py        # Profile pictures
├── data/
│   ├── database.duckdb         # Game database
│   ├── airports.csv            # Airports (OurAirports)
│   ├── runways.csv             # Runways (OurAirports)
│   ├── aircraft.csv            # Shop aircraft catalog
│   ├── sources.md              # Data sources
│   └── images/                 # aircrafts/, profiles/, placeholders/
└── tests/test_db.py            # Manual database test script
```

## Database

Saves are stored in `%LOCALAPPDATA%\CareerManager` (can be changed with the `CAREER_MANAGER_HOME` variable): `database.duckdb` and `profiles/`. On first launch, an old `data/database.duckdb` database is copied there if it exists. The database contains six tables:

| Table | Purpose |
|---|---|
| `users` | Profiles: name, wallet, current aircraft, current location |
| `users_aircrafts` | Aircraft owned by each pilot (fuel, maintenance, hangar, specifications) |
| `contracts_accepted` | Current contract of each pilot |
| `contracts_historical` | Completed (`completed`) or aborted (`aborted`) contracts |
| `loans` | Loans: outstanding principal, rate, interest paid |
| `bank_transactions` | Wallet transactions (date, category, description, amount, balance) |

`scripts/init_database.py` creates these tables at launch. Each new profile starts at `LFCH` with $10,000 and a first aircraft (catalog id 20); these values are set in `config.yml`.

## Dependencies

- `streamlit`: interface
- `folium` and `streamlit-folium`: interactive maps
- `duckdb`: local database and CSV reading
- `pandas`: data manipulation
- `Pillow`: aircraft thumbnails and profile pictures

## Notes

- Contracts are randomly generated from `data/airports.csv`: distance, destination, reward, departure hour and weather vary with each search.
- Only one contract can be accepted at a time.
- Planned improvements are listed in [to_do.md](to_do.md).
