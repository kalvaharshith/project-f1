import streamlit as st
import os
import sys
import pandas as pd
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))

from src.data_loader import load_session, get_all_drivers, get_total_race_laps
from src.feature_engineering import calculate_tire_degradation
from dashboard.components.filters import select_year_and_gp
from src.utils import format_timedelta
import plotly.graph_objects as go

theme_css_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'styles', 'theme.css')
if os.path.exists(theme_css_path):
    with open(theme_css_path) as f:
        st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)

st.title("Strategy Lab")

year, gp_name, round_number = select_year_and_gp(default_year=2024, default_gp="Bahrain")

with st.spinner(f"Loading {year} {gp_name} Race session..."):
    try:
        session = load_session(year, round_number, 'R')
        all_drivers = sorted(get_all_drivers(session))
    except Exception as e:
        st.error(f"Error loading strategy session: {e}")
        st.stop()

st.markdown("### Tire Degradation Analytics")
driver = st.selectbox("Select Driver to Analyze", all_drivers,
                      index=all_drivers.index("VER") if "VER" in all_drivers else 0)

driver_laps = session.laps.pick_drivers(driver)
with st.spinner("Running linear regression on stint lap times..."):
    deg_df = calculate_tire_degradation(driver_laps)

if not deg_df.empty:
    st.markdown("#### Calculated Tire Degradation Rates")

    display_df = deg_df.copy()
    display_df['DegradationRate'] = display_df['DegradationRate'].apply(lambda x: f"+{x:.3f} s/lap")
    display_df['AvgLapTime'] = display_df['AvgLapTime'].apply(lambda x: f"{x:.3f}s")
    st.dataframe(
        display_df[['Stint', 'Compound', 'StartLap', 'EndLap', 'StintLength', 'DegradationRate', 'AvgLapTime', 'R2']],
        use_container_width=True, hide_index=True
    )

    deg_rates = {}
    for compound in ['SOFT', 'MEDIUM', 'HARD']:
        comp_df = deg_df[deg_df['Compound'] == compound]
        if not comp_df.empty:
            deg_rates[compound] = float(comp_df['DegradationRate'].mean())
        else:
            fallback = {'SOFT': 0.08, 'MEDIUM': 0.05, 'HARD': 0.03}
            deg_rates[compound] = fallback[compound]
else:
    st.warning("Tire degradation rates could not be calculated (requires stints > 3 laps). Using defaults.")
    deg_rates = {'SOFT': 0.08, 'MEDIUM': 0.05, 'HARD': 0.03}

st.markdown("---")

st.markdown("### Race Strategy Optimizer")
st.markdown("""
Construct a hypothetical strategy and simulate projected lap times.
The simulator assumes a base lap time and adds cumulative compound degradation for each lap, plus a 23-second pit stop loss.
""")

if not deg_df.empty:
    base_lap = float(deg_df['AvgLapTime'].min())
else:
    base_lap = 95.0

col1, col2, col3 = st.columns(3)

with col1:
    st.markdown("**Stint 1**")
    s1_comp = st.selectbox("Compound 1", ["SOFT", "MEDIUM", "HARD"], index=1)
    s1_laps = st.slider("Stint 1 Length (Laps)", 5, 40, 15)

with col2:
    st.markdown("**Stint 2**")
    s2_comp = st.selectbox("Compound 2", ["SOFT", "MEDIUM", "HARD"], index=2)
    s2_laps = st.slider("Stint 2 Length (Laps)", 5, 40, 20)

with col3:
    st.markdown("**Stint 3**")
    s3_comp = st.selectbox("Compound 3", ["SOFT", "MEDIUM", "HARD"], index=2)
    s3_laps = st.slider("Stint 3 Length (Laps)", 5, 40, 22)

if st.button("Run Strategy Simulation", type="primary"):
    total_laps_sim = s1_laps + s2_laps + s3_laps
    race_distance = get_total_race_laps(session)
    st.markdown(f"- Race distance is **{race_distance} laps**.")
    st.markdown(f"- Simulating strategy for **{total_laps_sim} laps**.")

    simulated_times = []

    d1 = deg_rates.get(s1_comp, 0.05)
    for lap in range(s1_laps):
        time = base_lap + (lap * d1)
        simulated_times.append(time)
    simulated_times[-1] += 23.0

    d2 = deg_rates.get(s2_comp, 0.05)
    for lap in range(s2_laps):
        time = base_lap + (lap * d2)
        simulated_times.append(time)
    simulated_times[-1] += 23.0

    d3 = deg_rates.get(s3_comp, 0.05)
    for lap in range(s3_laps):
        time = base_lap + (lap * d3)
        simulated_times.append(time)

    total_race_time_sec = sum(simulated_times)
    minutes = int(total_race_time_sec // 60)
    seconds = total_race_time_sec % 60

    st.markdown("#### Simulation Results")
    st.info(f"**Projected Race Time:** {minutes}m {seconds:.2f}s")

    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=list(range(1, len(simulated_times) + 1)),
        y=simulated_times,
        mode='lines+markers',
        name='Simulated Lap Time',
        line=dict(color='#e10600', width=2)
    ))
    fig.update_layout(
        title='Simulated Lap Time Progression',
        xaxis_title='Lap Number',
        yaxis_title='Lap Time (seconds)',
        paper_bgcolor='rgba(13, 17, 23, 0)',
        plot_bgcolor='rgba(0,0,0,0.1)',
        font=dict(color='#e8e8e8')
    )
    st.plotly_chart(fig, use_container_width=True)
