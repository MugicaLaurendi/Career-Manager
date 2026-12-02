import streamlit as st
from datetime import datetime

from scripts.database_requests import get_user_intels, get_users_aircrafts_name, get_contract_accepted, get_user_current_aircraft
from scripts.fuel import get_fuel_capacity, get_fuel_remaining
from scripts.maintenance import get_maintenance_level
from scripts.profile_image import get_profile_image_path, change_profile_picture


# The camera button is stretched over the profile picture: invisible until hovered, clickable everywhere.
PROFILE_PICTURE_CSS = """
<style>
.st-key-profile_picture { position: relative; }
.st-key-change_picture { position: absolute; inset: 0; z-index: 1; width: 100% !important; height: 100%; }
.st-key-change_picture div { width: 100% !important; height: 100%; }
.st-key-change_picture button {
    width: 100%; height: 100%;
    border: none; border-radius: 0.5rem;
    background: rgba(0, 0, 0, 0.45); color: white;
    opacity: 0; transition: opacity 0.2s;
}
.st-key-change_picture button:hover,
.st-key-change_picture button:focus-visible { opacity: 1; background: rgba(0, 0, 0, 0.45); color: white; }
.st-key-change_picture button span[data-testid="stIconMaterial"] { font-size: 2.5rem; }
</style>
"""


def render(user_id):

    user_intels = get_user_intels(user_id)

    st.html(PROFILE_PICTURE_CSS)

    with st.container(border=True):

        with st.container(key="profile_picture"):
            st.image(get_profile_image_path(user_id))
            if st.button("", icon=":material/photo_camera:", help="Change picture", key="change_picture"):
                change_profile_picture(user_id)

        if not user_intels.empty:
            st.subheader(f"{user_intels['username'].iloc[0]}")
            st.markdown(f"**Current location:** {user_intels['current_location'].iloc[0]}")
            st.markdown(f"**Wallet:** $ {user_intels['wallet'].iloc[0]:,}".replace(',', ' '))
        else:
            st.subheader("**Username:** -")
            st.markdown("**Wallet:** $ 0")
            st.markdown("**Current aircraft:** -")
            st.markdown("**Current location:** -")

        contract = get_contract_accepted(user_id)
        if contract is not None and not contract.empty:
            st.markdown(f"**Contract:** {contract.loc[0, 'departure_airport']} ➜ {contract.loc[0, 'arrival_airport']}")
        else:
            st.markdown("**Contract:** none in progress")

    render_status(user_id, user_intels)

    if st.button("Logout", width="stretch"):
        st.session_state.clear()
        print(f"{datetime.now()} User {user_intels['username'].iloc[0]} logged out.")
        st.rerun()


def render_status(user_id,user_intels=None):
    """Contract in progress and current aircraft gauges, visible from every tab."""

    with st.container(border=True):

        current_aircraft_id = int(user_intels.loc[0, 'current_aircraft'])
        st.markdown(f"**Current aircraft:** {get_users_aircrafts_name(user_id, current_aircraft_id).loc[0,'aircraft_model']}")

        aircraft = get_user_current_aircraft(user_id)
        if aircraft.empty:
            return
        aircraft = aircraft.iloc[0]

        fuel_capacity = get_fuel_capacity(aircraft['id_aircraft'])
        if fuel_capacity > 0:
            fuel_remaining = get_fuel_remaining(aircraft)
            ratio = min(max(fuel_remaining / fuel_capacity, 0.0), 1.0)
            st.progress(ratio, text=f"Fuel: {ratio * 100:.0f} % ({fuel_remaining:,.0f} gal)".replace(',', ' '))

        maintenance = get_maintenance_level(aircraft)
        st.progress(maintenance / 100, text=f"Maintenance: {maintenance:.0f} %")
