"""
F1 Pulse — Dashboard Component — Sidebar Cascading Filters
Simplifies filter logic across pages and provides consistent sidebar selectors.
"""

import streamlit as st
from src.data_loader import get_event_schedule


def select_year_and_gp(default_year: int = 2024, default_gp: str = "Bahrain", results_only: bool = False):
    """
    Renders sidebar year and GP cascade selectors.
    Returns: (year, gp_name, round_number)
    """
    st.sidebar.markdown("## 🔍 Select Session")
    
    # Year selector (2019-2024)
    years = list(range(2024, 2018, -1))
    year = st.sidebar.selectbox("Season", years, index=years.index(default_year))

    # Fetch event schedule for the chosen year
    try:
        schedule = get_event_schedule(year)
        gp_options = schedule[['RoundNumber', 'EventName']].drop_duplicates().sort_values('RoundNumber')
        gp_names = list(gp_options['EventName'])
        
        # Select GP
        default_idx = 0
        if default_gp in gp_names:
            default_idx = gp_names.index(default_gp)
            
        gp_name = st.sidebar.selectbox("Grand Prix", gp_names, index=default_idx)
        round_number = int(gp_options[gp_options['EventName'] == gp_name].iloc[0]['RoundNumber'])
    except Exception as e:
        st.sidebar.error(f"Failed to load schedule: {e}")
        gp_name = default_gp
        round_number = 1

    return year, gp_name, round_number


def select_driver_pair(all_drivers: list, default_d1: str = "VER", default_d2: str = "NOR"):
    """
    Renders sidebar driver comparison selectors.
    Returns: (driver1, driver2)
    """
    st.sidebar.markdown("## ⚔️ Driver Selection")
    
    # Ensure defaults exist in driver list
    d1_index = 0
    d2_index = min(1, len(all_drivers) - 1)
    
    if default_d1 in all_drivers:
        d1_index = all_drivers.index(default_d1)
    if default_d2 in all_drivers:
        d2_index = all_drivers.index(default_d2)

    driver1 = st.sidebar.selectbox("Driver 1", all_drivers, index=d1_index)
    
    # Filter out driver1 from driver2 list
    driver2_options = [d for d in all_drivers if d != driver1]
    
    d2_index_filtered = 0
    if default_d2 in driver2_options:
        d2_index_filtered = driver2_options.index(default_d2)
        
    driver2 = st.sidebar.selectbox("Driver 2", driver2_options, index=d2_index_filtered)

    return driver1, driver2
