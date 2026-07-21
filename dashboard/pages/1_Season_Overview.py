import streamlit as st
import os
import sys
import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))

from src.data_loader import load_season_results, get_event_schedule
from dashboard.components.charts import create_points_progression_chart, create_constructors_standings_chart
from dashboard.components.metrics import metric_card

theme_css_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'styles', 'theme.css')
if os.path.exists(theme_css_path):
    with open(theme_css_path) as f:
        st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)

st.title("Season Overview")

st.sidebar.markdown("## Options")
year = st.sidebar.selectbox("Season", [2024, 2023, 2022, 2025], index=0)

with st.spinner(f"Loading {year} season data..."):
    try:
        results_df = load_season_results(year)
        schedule = get_event_schedule(year)
    except Exception as e:
        st.error(f"Error loading season data: {e}")
        st.stop()

if results_df.empty:
    st.warning(f"No results found for season {year}.")
    st.stop()

driver_points = results_df.groupby('Abbreviation')['Points'].sum().sort_values(ascending=False)
top_drivers = list(driver_points.head(10).index)

races = results_df[['Round', 'EventName']].drop_duplicates().sort_values('Round')
race_names = dict(zip(races['Round'], races['EventName']))

leader = driver_points.index[0] if len(driver_points) > 0 else "N/A"
leader_points = int(driver_points.iloc[0]) if len(driver_points) > 0 else 0

constructor_points = results_df.groupby('TeamName')['Points'].sum().sort_values(ascending=False)
leading_team = constructor_points.index[0] if len(constructor_points) > 0 else "N/A"
leading_team_points = int(constructor_points.iloc[0]) if len(constructor_points) > 0 else 0

total_rounds = len(results_df['Round'].unique())

col1, col2, col3 = st.columns(3)
with col1:
    st.markdown(metric_card("Drivers Leader", f"{leader} ({leader_points} pts)"), unsafe_allow_html=True)
with col2:
    st.markdown(metric_card("Constructors Leader", f"{leading_team} ({leading_team_points} pts)"), unsafe_allow_html=True)
with col3:
    st.markdown(metric_card("Total Rounds Played", f"{total_rounds}"), unsafe_allow_html=True)

st.markdown("---")

chart_col1, chart_col2 = st.columns([2, 1])

with chart_col1:
    fig_points = create_points_progression_chart(results_df, top_drivers, race_names)
    st.plotly_chart(fig_points, use_container_width=True)

with chart_col2:
    fig_constructors = create_constructors_standings_chart(results_df)
    st.plotly_chart(fig_constructors, use_container_width=True)

st.markdown("### Standings Table")
standings_table = pd.DataFrame({
    'Driver': driver_points.index,
    'Points': driver_points.values.astype(int)
})
st.dataframe(standings_table, use_container_width=True, hide_index=True)
