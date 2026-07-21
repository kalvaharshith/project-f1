import streamlit as st
import os
import sys
import pandas as pd
import numpy as np
from scipy import stats

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))

from src.data_loader import get_head_to_head_data, get_all_drivers, load_session_light
from src.feature_engineering import driver_rating_components
from src.utils import format_gap
from dashboard.components.filters import select_driver_pair
from dashboard.components.metrics import render_h2h_scoreboard
from dashboard.components.charts import create_quali_gaps_chart, create_driver_radar_chart

theme_css_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'styles', 'theme.css')
if os.path.exists(theme_css_path):
    with open(theme_css_path) as f:
        st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)

st.title("Driver vs Driver Face-Off")

st.sidebar.markdown("## Options")
year = st.sidebar.selectbox("Season", [2024, 2023, 2022, 2025], index=0)

with st.spinner("Fetching driver roster..."):
    try:
        temp_session = None
        for r in range(1, 25):
            try:
                temp_session = load_session_light(year, r, 'R')
                break
            except Exception:
                continue
        if temp_session is not None:
            all_drivers = sorted(get_all_drivers(temp_session))
        else:
            all_drivers = ['VER', 'NOR', 'LEC', 'SAI', 'HAM', 'RUS', 'PIA', 'ALB', 'GAS', 'TSU', 'PER', 'BEA', 'OCO', 'STR', 'ZHO', 'BOT', 'MAG', 'HUL', 'LAW', 'COL']
    except Exception:
        all_drivers = ['VER', 'NOR', 'LEC', 'SAI', 'HAM', 'RUS', 'PIA', 'ALB', 'GAS', 'TSU', 'PER', 'BEA', 'OCO', 'STR', 'ZHO', 'BOT', 'MAG', 'HUL', 'LAW', 'COL']

driver1, driver2 = select_driver_pair(all_drivers, default_d1="VER", default_d2="NOR")

with st.spinner(f"Aggregating head-to-head stats for {driver1} vs {driver2}..."):
    h2h_df = get_head_to_head_data(year, driver1, driver2)

if h2h_df.empty:
    st.warning("No comparison data available for the selected pair.")
    st.stop()

quali_data = h2h_df.dropna(subset=['QualiGap'])
d1_quali_wins = len(quali_data[quali_data['QualiGap'] < 0])
d2_quali_wins = len(quali_data[quali_data['QualiGap'] > 0])
avg_quali_gap = quali_data['QualiGap'].mean() if not quali_data.empty else 0

race_data = h2h_df.dropna(subset=[f'{driver1}_RacePos', f'{driver2}_RacePos'])
d1_race_wins = len(race_data[race_data[f'{driver1}_RacePos'] < race_data[f'{driver2}_RacePos']])
d2_race_wins = len(race_data[race_data[f'{driver1}_RacePos'] > race_data[f'{driver2}_RacePos']])

d1_pts = h2h_df[f'{driver1}_Points'].sum() if f'{driver1}_Points' in h2h_df.columns else 0
d2_pts = h2h_df[f'{driver2}_Points'].sum() if f'{driver2}_Points' in h2h_df.columns else 0

d1_avg_gap_str = format_gap(avg_quali_gap) if avg_quali_gap < 0 else ""
d2_avg_gap_str = format_gap(-avg_quali_gap) if avg_quali_gap > 0 else ""
if avg_quali_gap == 0:
    d1_avg_gap_str = d2_avg_gap_str = "0.000s"

stats_dict = {
    'd1_points': int(d1_pts),
    'd2_points': int(d2_pts),
    'd1_quali_wins': d1_quali_wins,
    'd2_quali_wins': d2_quali_wins,
    'd1_race_wins': d1_race_wins,
    'd2_race_wins': d2_race_wins,
    'd1_avg_gap_str': d1_avg_gap_str,
    'd2_avg_gap_str': d2_avg_gap_str
}

render_h2h_scoreboard(driver1, driver2, stats_dict)

tab1, tab2, tab3 = st.tabs(["Qualifying Battle", "Race Finish & Points", "Driver DNA Rating"])

with tab1:
    st.markdown("### Qualifying Gap Trend")
    if not quali_data.empty:
        fig_gaps = create_quali_gaps_chart(h2h_df, driver1, driver2)
        st.plotly_chart(fig_gaps, use_container_width=True)
        quali_gaps = quali_data['QualiGap'].values
        t_stat, p_val = stats.ttest_1samp(quali_gaps, 0)
        st.markdown("#### Statistical Significance Analysis")
        st.markdown(f"- **Mean Qualifying Gap:** {avg_quali_gap:+.4f}s")
        st.markdown(f"- **T-statistic:** {t_stat:.4f} | **P-value:** {p_val:.4f}")
        if p_val < 0.05:
            st.markdown(f"**Verdict:** The pace difference is **statistically significant** (p < 0.05).")
        else:
            st.markdown(f"**Verdict:** The pace difference is **not statistically significant** (p >= 0.05).")
    else:
        st.info("Qualifying gaps not available.")

with tab2:
    st.markdown("### Race Finishing Positions")
    if not race_data.empty:
        comparison_table = race_data[['EventName', f'{driver1}_RacePos', f'{driver2}_RacePos', f'{driver1}_Points', f'{driver2}_Points']].copy()
        comparison_table.columns = ['Grand Prix', f'{driver1} Place', f'{driver2} Place', f'{driver1} Points', f'{driver2} Points']
        st.dataframe(comparison_table, use_container_width=True, hide_index=True)
    else:
        st.info("Race results data not available.")

with tab3:
    st.markdown("### Multi-Dimensional DNA Comparison")
    with st.spinner("Computing Driver DNA ratings..."):
        try:
            valid_rounds = h2h_df['Round'].dropna().unique()
            if len(valid_rounds) > 0:
                mid_round = int(valid_rounds[len(valid_rounds) // 2])
                race_session = load_session_light(year, mid_round, 'R')
                quali_session = load_session_light(year, mid_round, 'Q')
                r1 = driver_rating_components(race_session, quali_session, driver1)
                r2 = driver_rating_components(race_session, quali_session, driver2)
                fig_radar = create_driver_radar_chart(r1, r2, driver1, driver2)
                st.plotly_chart(fig_radar, use_container_width=True)
            else:
                st.info("No valid race rounds for DNA comparison.")
        except Exception as e:
            st.warning(f"DNA ratings not available: {e}")
