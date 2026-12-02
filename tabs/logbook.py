import streamlit as st

from scripts.database_requests import get_contract_historical


def render(user_id):

    history = get_contract_historical(user_id)
    # An aborted contract was never flown. Contracts are now flown with "Fly to", so a completed
    # contract logs 0 nm (the flight is the "fly to"); older completed contracts were flights themselves
    flown = history[(history['status'] == "fly to")
                    | ((history['status'] == "completed") & (history['flown_nm'].isna() | (history['flown_nm'] > 0)))]
    completed = history[history['status'] == "completed"]

    st.subheader("Totals")

    flights = len(flown)
    # Distance actually flown, or the contract distance for flights logged before it was recorded
    distance_nm = int(flown['flown_nm'].fillna(flown['distance_nm']).fillna(0).sum())
    flight_hours = flown['flight_time_h'].fillna(0).sum()
    earnings = int(completed['reward'].fillna(0).sum())

    col_flights, col_distance, col_hours, col_earnings = st.columns(4)
    col_flights.metric("Flights", flights, border=True)
    col_distance.metric("Distance flown", f"{distance_nm:,} nm".replace(',', ' '), border=True)
    col_hours.metric("Flight hours", f"{flight_hours:,.1f} h".replace(',', ' '), border=True)
    col_earnings.metric("Earnings", f"$ {earnings:,}".replace(',', ' '), border=True)

    st.caption("Flights are the \"Fly to\" (contracts completed before they were flown with \"Fly to\" also count). Flight hours are estimated from the cruise speed of the aircraft used; flights logged before this was recorded count as 0 h.")

    st.subheader("Flight history")

    if history.empty:
        st.write("ⓘ  No flight yet.")
        return

    st.dataframe(
        history.sort_values('date', ascending=False),
        hide_index=True,
        column_order=["date", "status", "contract_category", "departure_airport", "arrival_airport",
                      "flown_nm", "flight_time_h", "cargo", "reward"],
        column_config={
            "date": st.column_config.DateColumn("Date"),
            "status": st.column_config.TextColumn("Status"),
            "contract_category": st.column_config.TextColumn("Category"),
            "departure_airport": st.column_config.TextColumn("From"),
            "arrival_airport": st.column_config.TextColumn("To"),
            "flown_nm": st.column_config.NumberColumn("Distance flown", format="%d nm"),
            "flight_time_h": st.column_config.NumberColumn("Flight time", format="%.1f h"),
            "cargo": st.column_config.TextColumn("Cargo"),
            "reward": st.column_config.NumberColumn("Reward", format="$ %,d"),
        },
    )
