import folium
import pandas as pd
import streamlit as st
from scripts.notify import notify
from streamlit_folium import st_folium

from scripts.config import CONFIG

from scripts.search_contract import search_airport, distance_gps
from scripts.fuel import get_fuel_capacity, get_fuel_consumption, get_fuel_remaining
from scripts.maintenance import get_maintenance_level
from scripts.database_requests import (
    get_user_location,
    get_airport_location,
    update_user_location,
    get_contract_accepted,
    add_contract_historical,
    add_fly_to_historical,
    pay_contract_reward,
    drop_contract_accepted,
    get_user_current_aircraft,
    get_users_aircrafts,
    consume_fuel,
    apply_flight_wear,
)


def distance_from_current_location(user_id, dest_lat, dest_lon):
    """Distance (nm) from the pilot's location, which may differ from the airport searched in Contracts."""

    origin = get_airport_location(get_user_location(user_id).loc[0, 'current_location'])
    return distance_gps(origin[0], origin[1], dest_lat, dest_lon)


def estimate_flight_time(user_id, distance_nm):
    """Flight time (h) at the current aircraft's cruise speed, None if the speed is unknown."""

    speed = get_user_current_aircraft(user_id).iloc[0]['cruise_speed_kts']
    if pd.isna(speed) or speed <= 0:
        return None
    return float(distance_nm) / float(speed)


def get_fuel_shortage(user_id, distance_nm):
    """Message explaining why the fuel doesn't cover the flight, None if it does."""

    aircraft = get_user_current_aircraft(user_id).iloc[0]
    capacity = get_fuel_capacity(aircraft['id_aircraft'])
    if capacity == 0:
        return None

    needed = get_fuel_consumption(distance_nm, aircraft)
    if needed > capacity:
        return (f"This flight is beyond your aircraft's range ({needed:,.1f} gal needed, {capacity:,.0f} gal tank). "
                "Make an intermediate stop with \"Fly to\" to refuel on the way.").replace(',', ' ')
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


def render(user_id):

    # Maps are centered on the pilot's location, not on the airport searched in Contracts
    airport_origin = get_user_location(user_id).loc[0, 'current_location']
    center_lat, center_lon = get_airport_location(airport_origin) or CONFIG["map"]["default_center"]

    flight_blocker = get_flight_blocker(user_id)

    st.session_state.contract = get_contract_accepted(user_id)
    contract = st.session_state.contract
    has_contract = contract is not None and not contract.empty

    col_left, col_map = st.columns([1, 2])

    with col_left:

        with st.container(border=True):

            st.subheader("Fly to")

            airport_destination_ff = st.text_input("Select a destination (ICAO):", key='free_flight_input')

            col1, col2 = st.columns([3, 1])

            with col1:
                if st.button("Search destination", width="stretch"):
                    dest_ff_coo = get_airport_location(airport_destination_ff)
                    if dest_ff_coo == []:
                        st.warning("No destination selected")
                    else:
                        st.session_state.dest_ff_lat = dest_ff_coo[0]
                        st.session_state.dest_ff_lon = dest_ff_coo[1]
                        st.rerun()

            with col2:
                st.link_button("ⓘ MAP", "https://ourairports.com/big-map.html", width="stretch", type="secondary")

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
                    add_fly_to_historical(user_id, airport_origin, airport_destination_ff.upper(), dest_coo,
                                          distance_flown, estimate_flight_time(user_id, distance_flown))
                    consumed = consume_fuel(user_id, distance_flown)
                    apply_flight_wear(user_id, distance_flown)
                    update_user_location(user_id, airport_destination_ff)
                    st.session_state.airport_origin_info = search_airport(airport_destination_ff)
                    st.session_state.dest_ff_lat = 0
                    st.session_state.dest_ff_lon = 0
                    notify(f"You have moved to {airport_destination_ff} ({consumed:.1f} gal consumed)", icon="✅")
                    st.rerun()
                else:
                    st.warning("No destination selected")

        with st.container(border=True):

            st.subheader("Current contract")

            if has_contract:

                st.markdown(f"**{contract.loc[0,'departure_airport']}**  ➜  **{contract.loc[0,'arrival_airport']}**"
                            f" · {contract.loc[0,'city_name']} ({contract.loc[0,'country_code']})")

                # Flown from the pilot's location, so an intermediate stop shortens the remaining leg
                remaining_distance = distance_from_current_location(user_id, contract.loc[0, 'latitude'], contract.loc[0, 'longitude'])
                at_destination = airport_origin.upper() == str(contract.loc[0, 'arrival_airport']).upper()
                # The plane is only moved by "Fly to": completing a contract neither flies nor burns fuel
                contract_blocker = None if at_destination else (
                    f"Fly to {contract.loc[0, 'arrival_airport']} with \"Fly to\" to complete the contract.")
                fuel_shortage = None if at_destination else get_fuel_shortage(user_id, remaining_distance)

                distance_text = f"{contract.loc[0,'distance_nm']} nm"
                if remaining_distance != contract.loc[0, 'distance_nm']:
                    distance_text += f" ({remaining_distance} left)"
                reward_text = f"$ {contract.loc[0,'reward']}"

                left_lines = [
                    f"**Category:** {contract.loc[0,'contract_category']}",
                    f"**Distance:** {distance_text}",
                    f"**Cargo:** {contract.loc[0,'cargo']}",
                ]
                right_lines = [
                    f"**Departure:** {contract.loc[0,'departure_hour']}",
                    f"**Weather:** {contract.loc[0,'departure_weather']}",
                    f"**Reward:** {reward_text}",
                ]
                aircraft = get_user_current_aircraft(user_id).iloc[0]
                if get_fuel_capacity(aircraft['id_aircraft']) > 0:
                    left_lines.append(f"**Fuel:** {get_fuel_consumption(remaining_distance, aircraft):,.1f} / "
                                      f"{get_fuel_remaining(aircraft):,.1f} gal".replace(',', ' '))

                col_info_left, col_info_right = st.columns(2, gap="small")
                col_info_left.markdown("  \n".join(left_lines))
                col_info_right.markdown("  \n".join(right_lines))

                if at_destination:
                    st.success("You are at the contract destination: you can complete it.", icon="✅")
                else:
                    st.info(contract_blocker, icon="🛫")
                    if fuel_shortage:
                        st.warning(fuel_shortage, icon="⛽")

                left, right = st.columns(2)

                @st.dialog("Confirm that the contract is completed", width="medium")
                def confirm_complete():
                    st.info(f"You are about to complete the contract", icon="ℹ️")
                    col_1, col_2 = st.columns(2)
                    with col_1:
                        if st.button("Confirm", type="primary", width="stretch"):
                            # Checked again here: the pilot may have moved since the dialog was opened
                            current_location = get_user_location(user_id).loc[0, 'current_location']
                            if str(current_location).upper() != str(st.session_state.contract.loc[0, 'arrival_airport']).upper():
                                st.error("You are not at the contract destination.", icon="⛔")
                            elif get_contract_accepted(user_id).empty == False:
                                # Nothing flown here: every leg, the last one included, is logged by its own "Fly to"
                                add_contract_historical(st.session_state.contract, user_id, "completed", 0, 0)
                                contract_label = f"{st.session_state.contract.loc[0, 'departure_airport']} → {st.session_state.contract.loc[0, 'arrival_airport']}"
                                reward, interest = pay_contract_reward(user_id, st.session_state.contract.loc[0, 'reward'], contract_label)
                                notify(f"Contract completed: \\$ {reward - interest:,} received after \\$ {interest:,} of loan interest".replace(',', ' ') if interest else "Contract completed", icon="✅")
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
                            notify("Contract aborted", icon="⚠️")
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

            else:
                st.write("ⓘ  No accepted contract yet.")

    with col_map:

        with st.container(border=True):

            # Single map: pilot's location, "Fly to" destination and contract destination
            m = folium.Map(location=[center_lat, center_lon], zoom_start=CONFIG["map"]["zoom"], tiles=CONFIG["map"]["tiles"])

            folium.Marker(
                location=[center_lat, center_lon],
                popup=f"ICAO: {airport_origin}, Lat: {center_lat}, Lon: {center_lon}",
                icon=folium.Icon(color="green", icon="plane")
            ).add_to(m)

            # Aircraft parked in the hangar, grouped by airport. The current aircraft is left out:
            # it travels with the pilot and its hangar_location is only updated when it is left behind
            current_aircraft_id = get_user_current_aircraft(user_id).iloc[0]['id']
            parked = get_users_aircrafts(user_id)
            parked = parked[parked['id'] != current_aircraft_id]
            for location, aircrafts in parked.groupby('hangar_location'):
                coords = get_airport_location(location)
                if not coords:
                    continue
                models = "</br>".join(f"• {model}" for model in aircrafts['aircraft_model'])
                folium.Marker(
                    location=coords,
                    tooltip=f"Hangar {location}</br>{models}",
                    icon=folium.Icon(color="orange", icon="home")
                ).add_to(m)

            if st.session_state.dest_ff_lat != 0 or st.session_state.dest_ff_lon != 0:
                folium.Marker(
                    location=[st.session_state.dest_ff_lat, st.session_state.dest_ff_lon],
                    tooltip="Fly to destination",
                    icon=folium.Icon(color="green", icon="arrow-down")
                ).add_to(m)
                folium.PolyLine(
                    locations=[(center_lat, center_lon), (st.session_state.dest_ff_lat, st.session_state.dest_ff_lon)],
                    color="green",
                    weight=2,
                    opacity=0.6,
                    dash_array="10, 10"
                ).add_to(m)

            if has_contract:
                folium.Marker(
                    location=[contract.loc[0, 'latitude'], contract.loc[0, 'longitude']],
                    tooltip=f"ICAO: {contract['arrival_airport'].iloc[0]}</br> Contract ID: {contract.iloc[0, 0]}</br> Distance: {contract['distance_nm'].iloc[0]} nm</br> Reward: ${contract['reward'].iloc[0]}",
                    icon=folium.Icon(color="blue", icon="book")
                ).add_to(m)
                folium.PolyLine(
                    locations=[(center_lat, center_lon), (contract.loc[0, 'latitude'], contract.loc[0, 'longitude'])],
                    color="black",
                    weight=2,
                    opacity=0.5,
                    dash_array="10, 10"
                ).add_to(m)

            st_folium(m, width="100%", height=700, use_container_width=False, key="map_flight")
