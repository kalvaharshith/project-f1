import streamlit as st
import os
import sys
import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))

from src.data_loader import load_session, get_total_race_laps
from dashboard.components.charts import create_strategy_timeline_plotly
from dashboard.components.filters import select_year_and_gp
from dashboard.components.metrics import metric_card
from src.utils import format_timedelta

theme_css_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'styles', 'theme.css')
if os.path.exists(theme_css_path):
    with open(theme_css_path) as f:
        st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)

st.title("Race Analysis")

year, gp_name, round_number = select_year_and_gp(default_year=2024, default_gp="Bahrain")

with st.spinner(f"Loading {year} {gp_name} Race data..."):
    try:
        session = load_session(year, round_number, 'R')
    except Exception as e:
        st.error(f"Error loading race session: {e}")
        st.stop()

results = session.results
if results.empty:
    st.warning("No results available for this session.")
    st.stop()

winner = results.iloc[0]
winner_name = winner['FullName']
winner_team = winner['TeamName']

fastest_lap_row = session.laps.pick_quicklaps().pick_fastest()
if fastest_lap_row is not None and pd.notna(fastest_lap_row.get('LapTime')):
    fl_driver = fastest_lap_row['Driver']
    fl_time = format_timedelta(fastest_lap_row['LapTime'])
else:
    fl_driver = "N/A"
    fl_time = "N/A"

total_laps = get_total_race_laps(session)

col1, col2, col3 = st.columns(3)
with col1:
    st.markdown(metric_card("Race Winner", f"{winner_name}", f"{winner_team}"), unsafe_allow_html=True)
with col2:
    st.markdown(metric_card("Fastest Lap", f"{fl_time}", f"by {fl_driver}"), unsafe_allow_html=True)
with col3:
    st.markdown(metric_card("Total Laps", f"{total_laps}"), unsafe_allow_html=True)

st.markdown("---")

st.markdown("### Tyre Strategy Timeline")
fig_strategy = create_strategy_timeline_plotly(session)
if fig_strategy:
    st.plotly_chart(fig_strategy, use_container_width=True)
else:
    st.info("Strategy timeline not available for this session.")

st.markdown("---")

col_left, col_right = st.columns([1, 1])

with col_left:
    st.markdown("### Final Race Classification")
    classification = results[['Position', 'Abbreviation', 'TeamName', 'GridPosition', 'Points', 'Status']].copy()
    classification['GridPosition'] = classification['GridPosition'].fillna(0).astype(int)
    classification['Points'] = classification['Points'].fillna(0).astype(int)
    st.dataframe(classification, use_container_width=True, hide_index=True)

with col_right:
    st.markdown("### Race Highlights & Insights")
    positions_gained = []
    for _, row in results.iterrows():
        grid = row['GridPosition']
        fin = row['Position']
        if pd.notna(grid) and pd.notna(fin):
            diff = int(grid - fin)
            positions_gained.append((row['Abbreviation'], diff))
    positions_gained.sort(key=lambda x: x[1], reverse=True)

    st.markdown("**Most Positions Gained:**")
    if positions_gained:
        top_gainer = positions_gained[0]
        top_row = results[results['Abbreviation'] == top_gainer[0]].iloc[0]
        st.markdown(f"- **{top_gainer[0]}** gained **{top_gainer[1]}** positions (P{int(top_row['GridPosition'])} to P{int(top_row['Position'])})")

    st.markdown("**DNFs / Retired:**")
    dnfs = results[~results['Status'].isin(['Finished', '+1 Lap', '+2 Laps', '+3 Laps'])]
    if not dnfs.empty:
        for _, row in dnfs.iterrows():
            st.markdown(f"- **{row['Abbreviation']}** ({row['Status']})")
    else:
        st.markdown("- None — clean race with all cars classified.")
