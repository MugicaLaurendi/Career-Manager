# To-Do — Planned improvements

## 🔴 Bugs / risks to fix first

- [x] **Widespread SQL injection** — `scripts/database_requests.py` built almost every query with f-strings, interpolating user input directly. Fixed: all queries now use `?` parameters (DuckDB). Only the internal CSV file paths (not user-supplied) are still interpolated.
- [x] **Fragile database path** — `scripts/database_requests.py:8` now uses `Path(__file__).resolve().parent.parent / "data" / "database.duckdb"`, consistent with the rest of the code (`search_contract.py:90`).
- [x] **Duplicate function** — `get_contract_accepted` defined twice identically (`database_requests.py:56-65` and `67-76`), confusing dead code.
- [x] **Likely bugs in `shop.py`** — `tabs/shop.py:57` (`get_user_location(user_id)[0][0]`, inconsistent with the `.loc[...]` used elsewhere) and line 62 (positional indexing on a named column) may raise `KeyError`s.


## 🟡 Features / technical debt

- [ ] Folium map code duplicated between `contracts.py` and `flight.py` — move it to a shared helper.
- [x] Add user management and authentication
- [x] Add a navbar on the left
- [x] Add fuel management
- [x] In the hangar, add the ability to refuel
- [x] In the hangar, add the ability to perform maintenance
- [ ] Add a fuel consumption calculator. Input: distance in nm, output: quantity consumed in gal
- [ ] Add new contract types
- [x] In the bank, add the ability to take out a loan
- [x] In the bank, add the logs (gains and losses)
- [ ] Split the flight tab in two: free flight, contracts
- [ ] In the free flight tab and the contracts tab, add the flight logs connected to the MSFS2024 API
