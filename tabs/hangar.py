from pathlib import Path

import pandas as pd
import streamlit as st
from scripts.notify import notify

from scripts.aircraft_image import get_aircraft_image_path
from scripts.database_requests import (
    get_user_intels,
    get_users_aircrafts_name,
    get_user_current_aircraft,
    get_users_aircrafts,
    update_user_current_aircraft,
    refuel_aircraft,
    maintain_aircraft,
)
from scripts.fuel import FUEL_PRICE_PER_GAL, get_fuel_capacity, get_fuel_cost, get_fuel_remaining
from scripts.maintenance import get_maintenance_cost, get_maintenance_level, get_maintenance_price

IMAGES_DIR = Path(__file__).resolve().parent.parent / "data" / "images"

def render_refuel(user_id, aircraft, fuel_capacity, fuel_remaining):

    st.subheader("Refuel current aircraft")

    if fuel_capacity == 0:
        st.write("ⓘ  This aircraft does not use fuel.")
        return

    ratio = min(max(fuel_remaining / fuel_capacity, 0.0), 1.0)
    st.progress(ratio, text=f"Fuel level: {ratio * 100:.1f} % ({fuel_remaining:,.1f} / {fuel_capacity:,.0f} gal)".replace(',', ' '))

    missing = fuel_capacity - fuel_remaining
    if missing < 0.05:
        st.write("ⓘ  The tank is full.")
        return

    # Keys change with the level: after refueling, the suggested amount goes back to a full tank
    key = f"{aircraft['id']}_{missing}"
    col_1, col_2 = st.columns([1, 2], vertical_alignment="bottom")

    with col_1:
        gallons = st.number_input(f"Fuel to add (gal), $ {FUEL_PRICE_PER_GAL} / gal", min_value=0.0, max_value=missing,
                                  value=missing, step=1.0, format="%.1f", key=f"refuel_gallons_{key}")

    cost = get_fuel_cost(gallons)

    with col_2:
        clicked = st.button(f"Refuel for $ {cost:,}".replace(',', ' '), type="primary", disabled=gallons <= 0, key=f"refuel_button_{key}")

    if clicked:
        result = refuel_aircraft(user_id, gallons)
        if result is None:
            st.warning("You don't have enough money to buy this fuel.")
        else:
            notify(f"{result[0]:.1f} gal added for $ {result[1]:,}".replace(',', ' '), icon="⛽")
            st.rerun()


def render_maintenance(user_id, aircraft):

    st.subheader("Maintain current aircraft")

    level = get_maintenance_level(aircraft)
    st.progress(level / 100, text=f"Maintenance level: {level:.1f} %")

    missing = 100 - level
    if missing < 0.05:
        st.write("ⓘ  The aircraft is fully maintained.")
        return

    # Same principle as for fuel: keys change with the level
    key = f"{aircraft['id']}_{missing}"
    price = f"{get_maintenance_price(aircraft):,.0f}".replace(',', ' ')
    col_1, col_2 = st.columns([1, 2], vertical_alignment="bottom")

    with col_1:
        points = st.number_input(f"Maintenance (%), $ {price} / %", min_value=0.0, max_value=missing,
                                 value=missing, step=1.0, format="%.1f", key=f"maintenance_points_{key}")

    cost = get_maintenance_cost(points, aircraft)

    with col_2:
        clicked = st.button(f"Maintain for $ {cost:,}".replace(',', ' '), type="primary", disabled=points <= 0, key=f"maintenance_button_{key}")

    if clicked:
        result = maintain_aircraft(user_id, points)
        if result is None:
            st.warning("You don't have enough money to pay for this maintenance.")
        else:
            notify(f"Maintenance: + {result[0]:.1f} % for $ {result[1]:,}".replace(',', ' '), icon="🔧")
            st.rerun()


def render(user_id):


    with st.container(border=True):

            col_1, col_2 = st.columns([2, 1])

            with col_1:

                st.subheader("Current aircraft details")

                current_aircraft_details = pd.DataFrame(get_user_current_aircraft(user_id), columns=["aircraft_model", "fuel_level", "maintenance_level", "purchase_price", "purchase_date", "manufacturer", "category", "engine_type", "max_speed_kts", "cruise_speed_kts", "range_nm", "avg_fuel_consumption_gal_h", "service_ceiling_ft", "max_payload_kg", "max_passengers", "id_aircraft", "id"])

                aircraft = current_aircraft_details.iloc[0]
                fuel_capacity = get_fuel_capacity(aircraft["id_aircraft"])
                fuel_remaining = get_fuel_remaining(aircraft)
                if fuel_capacity > 0:
                    fuel_text = f"{aircraft['fuel_level']:.1f} % ({fuel_remaining:,.1f} / {fuel_capacity:,.0f} gal)".replace(',', ' ')
                else:
                    fuel_text = "no fuel needed"

                col_11, col_12, col_13 = st.columns(3)

                with col_11:
                    st.markdown(f"**Model:** {current_aircraft_details['aircraft_model'].iloc[0]}")
                    st.markdown(f"**Fuel level:** {fuel_text}")
                    st.markdown(f"**Maintenance level:** {get_maintenance_level(aircraft):.1f} %")
                    st.markdown(f"**Range:** {current_aircraft_details['range_nm'].iloc[0]} nm")
                    st.markdown(f"**Cruise speed:** {current_aircraft_details['cruise_speed_kts'].iloc[0]} kts")

                with col_12:

                    st.markdown(f"**Manufacturer:** {current_aircraft_details['manufacturer'].iloc[0]}")
                    st.markdown(f"**Category:** {current_aircraft_details['category'].iloc[0]}")
                    st.markdown(f"**Max payload:** {current_aircraft_details['max_payload_kg'].iloc[0]} kg")
                    st.markdown(f"**Max passengers:** {current_aircraft_details['max_passengers'].iloc[0]}")
                    st.markdown(f"**Avg fuel consumption:** {current_aircraft_details['avg_fuel_consumption_gal_h'].iloc[0]} gal/h")

                with col_13:
                    st.markdown(f"**Engine type:** {current_aircraft_details['engine_type'].iloc[0]}")
                    st.markdown(f"**Max speed:** {current_aircraft_details['max_speed_kts'].iloc[0]} kts")
                    st.markdown(f"**Service ceiling:** {current_aircraft_details['service_ceiling_ft'].iloc[0]} ft")
                    st.markdown(f"**Purchase date:** {current_aircraft_details['purchase_date'].iloc[0]}")
                    st.markdown(f"**Purchase price:** $ {current_aircraft_details['purchase_price'].iloc[0]:,}".replace(',', ' '))

            with col_2:

                st.image(f"{IMAGES_DIR}/aircrafts/{current_aircraft_details['id_aircraft'].iloc[0]}.jpg")


    col_refuel, col_maintenance = st.columns(2)

    with col_refuel:
        with st.container(border=True, height="stretch"):
            render_refuel(user_id, aircraft, fuel_capacity, fuel_remaining)

    with col_maintenance:
        with st.container(border=True, height="stretch"):
            render_maintenance(user_id, aircraft)

    with st.container(border=True):

        st.subheader("Hangar")

        st.write("List of the aircraft in your hangar. Select one to make it your current aircraft.")

        df_user_aircrafts = pd.DataFrame(get_users_aircrafts(user_id), columns=["id", "aircraft_model", "hangar_location", "fuel_level", "maintenance_level", "purchase_price", "purchase_date"])
        user_aircraft_selection = st.dataframe(df_user_aircrafts[["aircraft_model", "hangar_location", "fuel_level", "maintenance_level", "purchase_price", "purchase_date", "id"]],
                                                hide_index=True, on_select="rerun", selection_mode="single-row", column_config={"fuel_level": st.column_config.NumberColumn("Fuel level", format="%.1f %%"), "maintenance_level": st.column_config.NumberColumn("Maintenance level", format="%.1f %%"), "purchase_price": st.column_config.NumberColumn("Purchase price", format="$ %,d")})

        if user_aircraft_selection.selection.rows:
            selected_aircraft = df_user_aircrafts.iloc[user_aircraft_selection.selection.rows[0]]
            user_location = get_user_intels(user_id)["current_location"].iloc[0]
            # The aircraft can only be taken if it is parked at the user's current airport
            if selected_aircraft["hangar_location"] != user_location:
                st.warning(f"This aircraft is parked at {selected_aircraft['hangar_location']}. You must be at this airport to select it (you are at {user_location}).")
            elif st.button("Select this aircraft", type="primary"):
                if update_user_current_aircraft(user_id, int(selected_aircraft["id"])):
                    st.success("Current aircraft updated")
                    st.rerun()
                else:
                    st.error("This aircraft is not at your current airport.")
