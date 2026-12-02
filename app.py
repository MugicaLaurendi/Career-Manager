import streamlit as st
import pandas as pd
from datetime import datetime

from scripts.config import CONFIG
from scripts.init_database import SCHEMA, init_database
from scripts.search_contract import search_airport
from scripts.database_requests import get_user_location
from scripts.notify import show_notifications

from tabs import sidebar, contracts, navigation, hangar, shop, bank, logbook, login

# Page configuration: use the full width
st.set_page_config(layout="wide", page_title=CONFIG["app"]["page_title"], page_icon=CONFIG["app"]["page_icon"], initial_sidebar_state="expanded")

# CSS
st.markdown("""
    <style>
        .block-container {
            padding-top: 2rem;
        }
    </style>
""", unsafe_allow_html=True)

# Saves: created on first launch, and whenever the schema changes
@st.cache_resource(show_spinner=False)
def prepare_database(schema):
    init_database()

prepare_database(SCHEMA)

# Authentication (profile selection, no password)

if "user_id" not in st.session_state:

    col1, col2, col3 = st.columns(3)

    with col2:
        st.header("Career Manager ")
        login.render()
        st.stop()

user_id = st.session_state.user_id

# Initialize variables

if "airport_origin_info" not in st.session_state:
    st.session_state.airport_origin_info = search_airport(get_user_location(user_id).loc[0, 'current_location'])
if "df_contracts" not in st.session_state:
    st.session_state.df_contracts = pd.DataFrame({"contract_category": [],
        "departure_airport": [],
        "arrival_airport": [],
        "arrival_airport_category": [],
        "distance_nm": [],
        "cargo": [],
        "informations": [],
        "latitude": [],
        "longitude": [],
        "altitude_ft": [],
        "country_code": [],
        "city_name": [],
        "departure_hour": [],
        "departure_weather": [],
        "reward": []})
if "dest_ff_lat" not in st.session_state:
    st.session_state.dest_ff_lat = 0
if "dest_ff_lon" not in st.session_state:
    st.session_state.dest_ff_lon = 0

# Toasts queued before the last st.rerun()
show_notifications()

# Page title
st.header("✈️  Career Manager ")

with st.sidebar:
    sidebar.render(user_id)

navigation_tab, contracts_tab, hangar_tab, shop_tab, bank_tab, logbook_tab = st.tabs(["🧭  Navigation", "📫  Contracts", "🔧  Hangar", "🛒  Shop", "🏦  Bank", "📖  Logbook"])

with navigation_tab:
    navigation.render(user_id)

with contracts_tab:
    contracts.render(user_id)

with hangar_tab:
    hangar.render(user_id)

with shop_tab:
    shop.render(user_id)

with bank_tab:
    bank.render(user_id)

with logbook_tab:
    logbook.render(user_id)
