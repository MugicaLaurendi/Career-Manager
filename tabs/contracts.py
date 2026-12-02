import re
from datetime import datetime

import folium
import streamlit as st
from scripts.notify import notify, TOAST_DURATION
from streamlit_folium import st_folium

from scripts.config import CONFIG

from scripts.search_contract import search_contract, search_airport, CONTRACT_TYPES_TUPLE, DESTINATION_CATEGORIES
from scripts.database_requests import get_user_location, get_contract_accepted, drop_contract_accepted, add_contract_accepted


def render(user_id):
    col_sidebar, col_content = st.columns([1, 3])

    # --- SIDE MENU (SIDEBAR) ---
    with col_sidebar:

        airport_origin = st.text_input("Departure airport (ICAO)", get_user_location(user_id).loc[0, 'current_location'])

        col1, col2 = st.columns([3, 1])

        with col1:
            if st.button("Search airport", width="stretch"):
                try:
                    airport_origin_info = search_airport(airport_origin)
                    st.session_state.airport_origin_info = airport_origin_info
                except Exception as e:
                    st.error(f"Error: {str(e)}")

        with col2:
            
            st.link_button("ⓘ MAP", "https://ourairports.com/big-map.html",width="stretch", type="secondary")
        

        contract_type_selected = st.multiselect(
            "Contract category:",
            CONTRACT_TYPES_TUPLE,
            default=CONTRACT_TYPES_TUPLE
        )

        destination_category_selected = st.multiselect(
            "Destination category:",
            DESTINATION_CATEGORIES,
            default=DESTINATION_CATEGORIES
        )

        dist_min = st.number_input("Min distance", value=CONFIG["contracts"]["default_distance_min_nm"], step=100)
        dist_max = st.number_input("Max distance", value=CONFIG["contracts"]["default_distance_max_nm"], step=100)

        if st.button("Search contracts", type="primary", width="stretch"):
            try:
                # Search for contracts
                print(f"{datetime.now()} - Search contracts for airport {airport_origin} with a distance between {dist_min} and {dist_max}")
                df_contracts = search_contract(airport_origin, contract_type_selected, destination_category_selected, dist_min, dist_max)

                st.session_state.df_contracts = df_contracts
                st.session_state.selected_contract = None
                st.toast(f"{len(df_contracts)} contract(s) found", icon="✅", duration=TOAST_DURATION)
            except Exception as e:
                st.error(f"Error: {str(e)}")

    # --- MAIN CONTENT ---
    with col_content:

        df_contracts = st.session_state.df_contracts

        # --- FOLIUM MAP ---

        # Create the map with the airports
        if st.session_state.airport_origin_info:
            # Use the coordinates of the first airport as the center
            center_lat = st.session_state.airport_origin_info[0][1]
            center_lon = st.session_state.airport_origin_info[0][2]
        else:
            # Default coordinates
            center_lat, center_lon = CONFIG["map"]["default_center"]

        # Create the map
        map_style = CONFIG["map"]["tiles"]
        m = folium.Map(location=[center_lat, center_lon], zoom_start=CONFIG["map"]["zoom"], tiles=map_style)

        # Add the origin airport marker (in a different color)
        folium.Marker(
            location=[center_lat, center_lon],
            popup=f"ICAO: {airport_origin}, Lat: {center_lat}, Lon: {center_lon}",
            icon=folium.Icon(color="green", icon="plane")
        ).add_to(m)

        if df_contracts is not None and not df_contracts.empty:

            for index, contract in df_contracts.iterrows():

                # Add a marker for each contract
                if contract['contract_category'] == "Cargo":
                    icon_color = "blue"
                    icon_logo = "book"
                elif contract['contract_category'] == "Passenger":
                    icon_color = "pink"
                    icon_logo = "user"
                elif contract['contract_category'] == "Tourism":
                    icon_color = "orange"
                    icon_logo = "camera"
                else:
                    icon_color = "gray"
                    icon_logo = "question"

                folium.Marker(
                    location=[contract['latitude'], contract['longitude']],
                    tooltip=f"ICAO: {contract['arrival_airport']}</br> Contract ID: {index}</br> Distance: {contract['distance_nm']} nm</br> Reward: ${contract['reward']}",
                    icon=folium.Icon(color=icon_color, icon=icon_logo)
                ).add_to(m)

                # Add the line connecting the two points
                folium.PolyLine(
                    locations=[(center_lat, center_lon), (contract['latitude'], contract['longitude'])],
                    color="black",
                    weight=2,
                    opacity=0.5,
                    dash_array="10, 10"
                ).add_to(m)

        # Display the map
        map_data = st_folium(
            m, width="100%", height=400, use_container_width=False, key="map_available_contracts",
            returned_objects=["last_object_clicked_tooltip"],
        )

        # --- SELECTION STATE (shared between map and table) ---
        st.session_state.setdefault("selected_contract", None)
        st.session_state.setdefault("last_map_click", None)
        st.session_state.setdefault("contracts_table_version", 0)

        # A new click on a contract marker selects the matching contract
        clicked_tooltip = (map_data or {}).get("last_object_clicked_tooltip")
        if clicked_tooltip and clicked_tooltip != st.session_state.last_map_click:
            st.session_state.last_map_click = clicked_tooltip
            match = re.search(r"Contract ID:\s*(\d+)", clicked_tooltip)
            if match:
                contract_id = match.group(1)
                labels = [str(label) for label in df_contracts.index]
                if contract_id in labels:
                    st.session_state.selected_contract = labels.index(contract_id)
                    # Recreate the table widget so its own selection doesn't override the map one
                    st.session_state.contracts_table_version += 1

        col1, col2 = st.columns([2, 1])

        # ----- CONTRACTS TABLE -----

        with col1:

            selected_pos = st.session_state.selected_contract
            if selected_pos is not None and selected_pos >= len(df_contracts):
                selected_pos = st.session_state.selected_contract = None

            df_display = df_contracts[["contract_category", "departure_airport", "arrival_airport", "distance_nm", "reward"]]

            def highlight_selected(row):
                is_selected = selected_pos is not None and df_display.index.get_loc(row.name) == selected_pos
                return ["background-color: rgba(30, 136, 229, 0.25)" if is_selected else "" for _ in row]

            contract_selection = st.dataframe(
                df_display.style.apply(highlight_selected, axis=1),
                hide_index=False,
                height=(len(df_display) + 1) * 35 + 3,  # show every row, no inner scroll
                on_select="rerun",
                selection_mode="single-row",
                column_config={"reward": st.column_config.NumberColumn("Reward", format="$ %,d")},
                key=f"contracts_table_{st.session_state.contracts_table_version}",
            )

            # A selection made in the table takes over
            if contract_selection.selection.rows:
                if contract_selection.selection.rows[0] != st.session_state.selected_contract:
                    st.session_state.selected_contract = contract_selection.selection.rows[0]
                    st.rerun()  # refresh the highlight

        # ----- SELECTED CONTRACT DETAILS -----
        with col2:
            with st.container(border=True):
                # Check whether a contract is selected (from the table or the map)
                if st.session_state.selected_contract is not None:
                    selected_index = st.session_state.selected_contract

                    # Extract the matching row
                    selected_row = df_contracts.iloc[selected_index]

                    # Display the details elsewhere on the page
                    st.subheader("Contract details")

                    with st.container(border=True, width="content", gap="xxlarge"):

                        st.markdown(f"**{selected_row['departure_airport']}** ➜  **{selected_row['arrival_airport']}**")

                    col_1, col_2 = st.columns(2)

                    with col_1:
                        st.markdown(f"**Category:** {selected_row['contract_category']}")
                        st.markdown(f"**Distance:** {selected_row['distance_nm']} nm")
                        st.markdown(f"**Country:** {selected_row['country_code']}")
                        st.markdown(f"**City:** {selected_row['city_name']}")

                    with col_2:
                        st.markdown(f"**Cargo:** {selected_row['cargo']}")
                        st.markdown(f"**Departure hour:** {selected_row['departure_hour']}")
                        st.markdown(f"**Departure weather:** {selected_row['departure_weather']}")
                        st.markdown(f"**Reward:** $ {selected_row['reward']:,}".replace(',', ' '))

                    st.markdown(f"**Information:**")
                    st.markdown(f"{selected_row['informations']}")

                    @st.dialog("Are you sure you want to accept this contract?", width="medium")
                    def confirm_accept():
                        st.write(f"You are about to accept the contract to {selected_row['arrival_airport']} with a reward of $ {selected_row['reward']:,}".replace(',', ' '))
                        col_1, col_2 = st.columns(2)
                        with col_1:
                            if st.button("Confirm", type="primary", width="stretch"):
                                if get_contract_accepted(user_id).empty == False:
                                    st.warning("You already have an accepted contract. Please complete or abort it before accepting a new one.", icon="⚠️", width="stretch")
                                else:
                                    drop_contract_accepted(user_id)
                                    add_contract_accepted(selected_row, user_id)
                                    notify("Contract accepted", icon="✅")
                                    st.rerun()
                        with col_2:
                            if st.button("Decline", type="secondary", width="stretch"):
                                st.rerun()

                    if st.button("Accept contract", type="primary", width="stretch"):
                        confirm_accept()

                else:
                    st.write("ⓘ  Select a contract in the table or on the map.")

    return airport_origin, center_lat, center_lon
