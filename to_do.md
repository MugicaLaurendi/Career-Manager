# To-Do — Planned improvements

## 🔴 Bugs / risks to fix first

- [x] **Widespread SQL injection** — `scripts/database_requests.py` built almost every query with f-strings, interpolating user input directly. Fixed: all queries now use `?` parameters (DuckDB). Only the internal CSV file paths (not user-supplied) are still interpolated.
- [x] **Fragile database path** — `scripts/database_requests.py:8` now uses `Path(__file__).resolve().parent.parent / "data" / "database.duckdb"`, consistent with the rest of the code (`search_contract.py:90`).
- [x] **Duplicate function** — `get_contract_accepted` defined twice identically (`database_requests.py:56-65` and `67-76`), confusing dead code.
- [x] **Likely bugs in `shop.py`** — `tabs/shop.py:57` (`get_user_location(user_id)[0][0]`, inconsistent with the `.loc[...]` used elsewhere) and line 62 (positional indexing on a named column) may raise `KeyError`s.
- [x] **Flight maps centered on the wrong airport** — the Flight tab maps were centered on the airport searched in Contracts instead of the pilot's current location, while distances were computed from the current location. Fixed: `tabs/flight.py` now centers its maps on the pilot's current location.
- [x] **Free flight can fly to a different airport than the one searched** — after "Search destination", editing the text field and clicking "Fly to destination" uses the edited text, not the searched airport (`tabs/flight.py`).

## 🟡 Main features
- [ ] Add new contract types
- [ ] Adapt cargo quantity / passanger number to aircraft in contracts
- [ ] Add company with home base
    - [ ] fuel and maintenance are cheapper in Home base
    - [ ] Limite aircraft number to number of hangar slots AND add hangar to buy with size for hangar   
- [ ] In the free flight tab and the contracts tab, add the flight logs connected to the MSFS2024 API


## 🔵 User experience

The game loop is: find a contract → accept it → fly it in MSFS → come back to complete it → invest. The player is always in one of two states (no contract / contract in progress), and the app should always show that state and lead to the next action.

### Navigation and architecture

- [x] Make the Flight tab the landing page (first tab).
- [x] Rename "Flight" to **"Navigation"**: the pilot's current state (contract in progress or free flight).
- [x] Move the contract history to a **"Logbook"** (its own tab or the pilot profile), with totals: flights, nm flown, flight hours, earnings.
- [x] Rename "Free flight" to **"fly to"**, which matches its role (intermediate stop).
- [x] Suggested tab order: Navigation · Contracts · Hangar · Shop · Bank (· Logbook).


### Navigation

- [x] to complete a contract, the current location must be the destination of the contract. No fuel must be removed from the tank. The movement of the plane is made by the "fly to"
- [ ] No contract: call to action "Find a contract" (instead of "No accepted contract yet.")
- [ ] Replace the list of `st.markdown` lines with a row of `st.metric`: remaining distance, **reward**, fuel needed / on board. City, country, weather and cargo as secondary information.
- [ ] Turn the error messages into a **pre-flight checklist** (✅ Fuel, ✅ Maintenance, ✅ Range).
- [ ] Rename "Completed" to **"Complete contract"** (or "Arrived – complete").
- [ ] In the confirmation dialogs, rename "Decline" to **"Cancel"** ("Decline" on an abort confirmation is ambiguous).
- [ ] Show the airport name, not only the ICAO code.

### Contracts

- [ ] When a contract is already in progress, show a banner from the start ("You already have a contract in progress → Navigation") instead of a warning after clicking "Accept".
- [ ] Clarify that the departure airport can differ from the current location ("Search around…").

### Sidebar

- [x] Add the contract in progress (e.g. "LFCH ➜ LFPG") and fuel / maintenance gauges, so the status is visible from every tab.
- [x] Move "Logout" to the bottom of the sidebar.

### Feedback

- [ ] Replace `time.sleep(2)` + `st.success` with `st.toast` so the player is not blocked for 2 seconds.
