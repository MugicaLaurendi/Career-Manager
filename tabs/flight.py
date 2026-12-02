import time

import folium
import streamlit as st
from streamlit_folium import st_folium

from scripts.config import CONFIG

from scripts.search_contract import search_airport, distance_gps
from scripts.fuel import get_fuel_capacity, get_fuel_consumption, get_fuel_remaining
from scripts.maintenance import get_maintenance_level
from scripts.loans import get_interest
from scripts.database_requests import (
    get_user_location,
    get_airport_location,
    update_user_location,
    get_contract_accepted,
    add_contract_historical,
    pay_contract_reward,
    get_loans,
    drop_contract_accepted,
    get_contract_historical,
    get_user_current_aircraft,
    consume_fuel,
    apply_flight_wear,
)


def distance_from_current_location(user_id, dest_lat, dest_lon):
    """Distance (nm) from the pilot's location, which may differ from the airport searched in Contracts."""

    origin = get_airport_location(get_user_location(user_id).loc[0, 'current_location'])
    return distance_gps(origin[0], origin[1], dest_lat, dest_lon)


def get_fuel_shortage(user_id, distance_nm):
    """Message explaining why the fuel doesn't cover the flight, None if it does."""

    aircraft = get_user_current_aircraft(user_id).iloc[0]
    capacity = get_fuel_capacity(aircraft['id_aircraft'])
    if capacity == 0:
        return None

    needed = get_fuel_consumption(distance_nm, aircraft)
    if needed > capacity:
        return (f"This flight is beyond your aircraft's range ({needed:,.1f} gal needed, {capacity:,.0f} gal tank). "
                "Make an intermediate stop with a free flight to refuel on the way.").replace(',', ' ')
    if needed > get_fuel_remaining(aircraft):
        return "Not enough fuel on board for this flight. You can refuel in the hangar."
    return None


def render_fuel_estimate(user_id, distance_nm):
    """Display the fuel estimate and return the shortage message, None if the fuel is sufficient."""

    aircraft = get_user_current_aircraft(user_id).iloc[0]
    if get_fuel_capacity(aircraft['id_aircraft']) == 0:
        return None

    needed = get_fuel_consumption(distance_nm, aircraft)
    remaining = get_fuel_remaining(aircraft)

    st.markdown(f"**Estimated fuel:** {needed:,.1f} gal ({remaining:,.1f} gal on board)".replace(',', ' '))
    shortage = get_fuel_shortage(user_id, distance_nm)
    if shortage:
        st.warning(shortage, icon="⛽")
    return shortage


def get_flight_blocker(user_id):
    """Message explaining why the current aircraft can't fly, None if it can."""

    aircraft = get_user_current_aircraft(user_id).iloc[0]
    # Below 0.05, the level is displayed as 0.0 %: it is treated as zero
    reasons = []
    if get_fuel_capacity(aircraft['id_aircraft']) > 0 and not aircraft['fuel_level'] >= 0.05:
        reasons.append("fuel level is at 0 %")
    if get_maintenance_level(aircraft) < 0.05:
        reasons.append("maintenance level is at 0 %")

    if not reasons:
        return None
    return f"Your aircraft can't fly: {' and '.join(reasons)}. Go to the hangar."


def render(user_id, airport_origin, center_lat, center_lon):

    flight_blocker = get_flight_blocker(user_id)

    col_free_flight, col_contracts = st.columns([1, 3])

    with col_free_flight:

        with st.container(border=True):

            st.subheader("Free flight")

            # Create the map
            map_style = CONFIG["map"]["tiles"]
            m_free_flight = folium.Map(location=[center_lat, center_lon], zoom_start=CONFIG["map"]["zoom"], tiles=map_style)

            # Add the origin airport marker (in a different color)
            folium.Marker(
                location=[center_lat, center_lon],
                popup=f"ICAO: {airport_origin}, Lat: {center_lat}, Lon: {center_lon}",
                icon=folium.Icon(color="green", icon="plane")
            ).add_to(m_free_flight)

            if st.session_state.dest_ff_lat != 0 and st.session_state.dest_ff_lat != 0:

                folium.Marker(
                    location=[st.session_state.dest_ff_lat, st.session_state.dest_ff_lon],
                    icon=folium.Icon(color="green", icon="arrow-down")
                ).add_to(m_free_flight)

                # Add the line connecting the two points
                folium.PolyLine(
                    locations=[(center_lat, center_lon), (st.session_state.dest_ff_lat, st.session_state.dest_ff_lon)],
                    color="black",
                    weight=2,
                    opacity=0.5,
                    dash_array="10, 10"
                ).add_to(m_free_flight)

            # Display the map
            st_folium(m_free_flight, width="100%", height=400, use_container_width=False, key="map_free_flight")

            st.write(f"Current location: **{get_user_location(user_id).loc[0, 'current_location']}**")
            dest_ff_coo = []
            airport_destination_ff = st.text_input("Select a destination (ICAO):", key='free_flight_input')
            if st.button("Search destination"):
                dest_ff_coo = get_airport_location(airport_destination_ff)
                if dest_ff_coo == []:
                    st.warning("No destination selected")
                else:
                    st.session_state.dest_ff_lat = dest_ff_coo[0]
                    st.session_state.dest_ff_lon = dest_ff_coo[1]
                    st.rerun()

            if st.session_state.dest_ff_lat != 0 or st.session_state.dest_ff_lon != 0:
                distance_ff = distance_from_current_location(user_id, st.session_state.dest_ff_lat, st.session_state.dest_ff_lon)
                st.markdown(f"**Distance:** {distance_ff} nm")
                render_fuel_estimate(user_id, distance_ff)

            if flight_blocker:
                st.error(flight_blocker, icon="⛔")

            if st.button(f"Fly to destination", type="primary", width="stretch", disabled=flight_blocker is not None) and not flight_blocker:
                if st.session_state.dest_ff_lat == 0 and st.session_state.dest_ff_lon == 0:
                    st.warning("No destination selected")
                elif (dest_coo := get_airport_location(airport_destination_ff)) != []:
                    # Computed before moving the pilot, using the airport actually entered
                    distance_flown = distance_from_current_location(user_id, dest_coo[0], dest_coo[1])
                    consumed = consume_fuel(user_id, distance_flown)
                    apply_flight_wear(user_id, distance_flown)
                    update_user_location(user_id, airport_destination_ff)
                    st.session_state.airport_origin_info = search_airport(airport_destination_ff)
                    st.session_state.dest_ff_lat = 0
                    st.session_state.dest_ff_lon = 0
                    st.success(f"You have moved to {airport_destination_ff} ({consumed:.1f} gal consumed)")
                    time.sleep(2)
                    st.rerun()
                else:
                    st.warning("No destination selected")

    with col_contracts:

        with st.container(border=True):

            st.session_state.contract = get_contract_accepted(user_id)
            contract = st.session_state.contract

            if contract is not None and not contract.empty:

                col_contract_intels, col_contract_map = st.columns([1, 2])

                with col_contract_intels:

                    st.subheader("Current contract")

                    with st.container(border=True, width="content"):
                        st.markdown(f"**{contract.loc[0,'departure_airport']}**  ➜  **{contract.loc[0,'arrival_airport']}**")

                    st.markdown(f"**Category:** {contract.loc[0,'contract_category']}")
                    st.markdown(f"**Distance:** {contract.loc[0,'distance_nm']} nm")
                    # Flown from the pilot's location, so an intermediate stop shortens the remaining leg
                    remaining_distance = distance_from_current_location(user_id, contract.loc[0, 'latitude'], contract.loc[0, 'longitude'])
                    if remaining_distance != contract.loc[0, 'distance_nm']:
                        st.markdown(f"**Remaining distance:** {remaining_distance} nm")
                    fuel_shortage = render_fuel_estimate(user_id, remaining_distance)
                    contract_blocker = flight_blocker or fuel_shortage
                    st.markdown(f"**Country:** {contract.loc[0,'country_code']}")
                    st.markdown(f"**City:** {contract.loc[0,'city_name']}")
                    st.markdown(f"**Cargo:** {contract.loc[0,'cargo']}")
                    st.markdown(f"**Departure hour:** {contract.loc[0,'departure_hour']}")
                    st.markdown(f"**Departure weather:** {contract.loc[0,'departure_weather']}")
                    st.markdown(f"**Reward:** $ {contract.loc[0,'reward']}")
                    interest_due = sum(get_interest(contract.loc[0, 'reward'], rate) for rate in get_loans(user_id)['rate_percent'])
                    if interest_due:
                        st.markdown(f"**Loan interest:** - $ {interest_due:,}".replace(',', ' '))

                    if flight_blocker:
                        st.error(flight_blocker, icon="⛔")

                    left, right = st.columns(2)

                    @st.dialog("Confirm that the contract is completed", width="medium")
                    def confirm_complete():
                        st.info(f"You are about to complete the contract", icon="ℹ️")
                        col_1, col_2 = st.columns(2)
                        with col_1:
                            if st.button("Confirm", type="primary", width="stretch"):
                                # Checked again here: the level may have changed since the dialog was opened
                                leg_distance = distance_from_current_location(user_id, st.session_state.contract.loc[0, 'latitude'], st.session_state.contract.loc[0, 'longitude'])
                                if blocker := get_flight_blocker(user_id) or get_fuel_shortage(user_id, leg_distance):
                                    st.error(blocker, icon="⛔")
                                elif get_contract_accepted(user_id).empty == False:
                                    add_contract_historical(st.session_state.contract, user_id, "completed")
                                    contract_label = f"{st.session_state.contract.loc[0, 'departure_airport']} → {st.session_state.contract.loc[0, 'arrival_airport']}"
                                    reward, interest = pay_contract_reward(user_id, st.session_state.contract.loc[0, 'reward'], contract_label)
                                    consumed = consume_fuel(user_id, leg_distance)
                                    apply_flight_wear(user_id, leg_distance)
                                    new_location = st.session_state.contract.loc[0, 'arrival_airport']
                                    update_user_location(user_id, new_location)
                                    st.session_state.airport_origin_info = search_airport(new_location)
                                    st.success(f"Contract completed: \\$ {reward - interest:,} received after \\$ {interest:,} of loan interest ({consumed:.1f} gal consumed)".replace(',', ' ') if interest else f"Contract completed ({consumed:.1f} gal consumed)", width="stretch")
                                    time.sleep(2)
                                    st.session_state.contract = 0
                                    drop_contract_accepted(user_id)
                                    st.rerun()
                        with col_2:
                            if st.button("Decline", type="secondary", width="stretch"):
                                st.rerun()

                    @st.dialog("Confirm the abort of the contract", width="medium")
                    def confirm_abort():
                        st.warning(f"You are about to abort the contract", icon="⚠️")
                        col_1, col_2 = st.columns(2)
                        with col_1:
                            if st.button("Confirm", type="primary", width="stretch"):
                                add_contract_historical(st.session_state.contract, user_id, "aborted")
                                st.warning("Contract aborted")
                                time.sleep(2)
                                st.session_state.contract = 0
                                drop_contract_accepted(user_id)
                                st.rerun()
                        with col_2:
                            if st.button("Decline", type="secondary", width="stretch"):
                                st.rerun()

                    # Button to complete the contract
                    if left.button("Completed", type="primary", width="stretch", disabled=contract_blocker is not None) and not contract_blocker:
                        confirm_complete()

                    # Button to abort the contract
                    if right.button("Abort", type="secondary", width="stretch"):
                        confirm_abort()

                with col_contract_map:

                    if contract is not None and not contract.empty:
                        # Create the map centered on the departure airport
                        map_style = CONFIG["map"]["tiles"]
                        m = folium.Map(location=[center_lat, center_lon], zoom_start=CONFIG["map"]["zoom"], tiles=map_style)

                        # Add the origin airport marker (in a different color)
                        folium.Marker(
                            location=[center_lat, center_lon],
                            popup=f"ICAO: {airport_origin}, Lat: {center_lat}, Lon: {center_lon}",
                            icon=folium.Icon(color="green", icon="plane")
                        ).add_to(m)

                        # Add a marker for the destination
                        folium.Marker(
                            location=[contract.loc[0, 'latitude'], contract.loc[0, 'longitude']],
                            tooltip=f"ICAO: {contract['arrival_airport'].iloc[0]}</br> Contract ID: {contract.iloc[0, 0]}</br> Distance: {contract['distance_nm'].iloc[0]} nm</br> Reward: ${contract['reward'].iloc[0]}",
                            icon=folium.Icon(color="blue", icon="book")
                        ).add_to(m)

                        # Add the line connecting the two points
                        folium.PolyLine(
                            locations=[(center_lat, center_lon), (contract.loc[0, 'latitude'], contract.loc[0, 'longitude'])],
                            color="black",
                            weight=2,
                            opacity=0.5,
                            dash_array="10, 10"
                        ).add_to(m)

                        # Display the map
                        st_folium(m, width="100%", height=500, use_container_width=False, key="map_current_contract")
                    else:
                        st.subheader("Destination map")
                        st.write("ⓘ  No destination to display yet.")

            else:
                st.subheader("Current contract")
                st.write("ⓘ  No accepted contract yet.")

        st.subheader("History")

        historic_contracts = st.dataframe(get_contract_historical(user_id), hide_index=True, column_config={"reward": st.column_config.NumberColumn("Reward", format="$ %,d")})
