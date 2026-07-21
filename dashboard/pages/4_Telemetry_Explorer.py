import streamlit as st
import os
import sys
import pandas as pd
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))

from src.data_loader import load_session, get_all_drivers, get_team_color, get_driver_fastest_lap
from dashboard.components.filters import select_year_and_gp
from dashboard.components.charts import create_speed_trace_plotly, create_track_speed_plotly
from src.utils import format_timedelta, calculate_telemetry_statistics
from src.telemetry_report import generate_telemetry_report, render_report_html

theme_css_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'styles', 'theme.css')
if os.path.exists(theme_css_path):
    with open(theme_css_path) as f:
        st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)

st.title("Telemetry Explorer")

year, gp_name, round_number = select_year_and_gp(default_year=2024, default_gp="Bahrain")
session_type = st.sidebar.selectbox("Session Type", ["Q", "R", "FP1", "FP2", "FP3"], index=0)

with st.spinner(f"Loading {year} {gp_name} ({session_type}) telemetry..."):
    try:
        session = load_session(year, round_number, session_type)
        all_drivers = sorted(get_all_drivers(session))
    except Exception as e:
        st.error(f"Error loading telemetry: {e}")
        st.stop()

if not all_drivers:
    st.error("No drivers found in this session.")
    st.stop()

st.sidebar.markdown("## Drivers")
d1_index = all_drivers.index("VER") if "VER" in all_drivers else 0
driver1 = st.sidebar.selectbox("Primary Driver", all_drivers, index=d1_index)

d2_options = [d for d in all_drivers if d != driver1]
d2_index = d2_options.index("NOR") if "NOR" in d2_options else 0
driver2 = st.sidebar.selectbox("Comparison Driver", d2_options, index=d2_index)

generate_report = st.sidebar.checkbox("Generate Telemetry Report", value=True)

d1_laps = session.laps.pick_drivers(driver1)
d2_laps = session.laps.pick_drivers(driver2)

if d1_laps.empty or d2_laps.empty:
    st.warning("One or both drivers did not set any laps in this session.")
    st.stop()

d1_lap = d1_laps.pick_fastest()
d2_lap = d2_laps.pick_fastest()

if d1_lap is None or d2_lap is None:
    st.warning("No valid fastest lap found for comparison.")
    st.stop()

if pd.isna(d1_lap.get('LapTime')) or pd.isna(d2_lap.get('LapTime')):
    st.warning("No valid lap times for comparison.")
    st.stop()

st.markdown("**Comparison Lap Times:**")
st.markdown(f"- **{driver1}:** {format_timedelta(d1_lap['LapTime'])} (Stint {d1_lap.get('Stint', '?')}, {d1_lap.get('Compound', '?')})")
st.markdown(f"- **{driver2}:** {format_timedelta(d2_lap['LapTime'])} (Stint {d2_lap.get('Stint', '?')}, {d2_lap.get('Compound', '?')})")

with st.spinner("Extracting telemetry streams..."):
    try:
        d1_tel = d1_lap.get_telemetry().add_distance()
        d2_tel = d2_lap.get_telemetry().add_distance()
    except Exception as e:
        st.error(f"Failed to load telemetry: {e}")
        st.stop()

st.markdown("---")
st.markdown("### Telemetry Comparison Trace")

d1_color = get_team_color(session, driver1, '00d2be')
d2_color = get_team_color(session, driver2, 'e10600')

fig_trace = create_speed_trace_plotly(d1_tel, d2_tel, driver1, driver2, f"#{d1_color}", f"#{d2_color}")
st.plotly_chart(fig_trace, use_container_width=True)

st.markdown("---")
st.markdown("### Track Coordinates Speed Map")
map_col1, map_col2 = st.columns(2)

with map_col1:
    fig_map1 = create_track_speed_plotly(d1_tel, driver1)
    st.plotly_chart(fig_map1, use_container_width=True)

with map_col2:
    fig_map2 = create_track_speed_plotly(d2_tel, driver2)
    st.plotly_chart(fig_map2, use_container_width=True)

st.markdown("---")
col_s1, col_s2 = st.columns(2)

with col_s1:
    st.markdown("### Telemetry Statistics")
    stats1 = calculate_telemetry_statistics(d1_tel)
    if stats1:
        for key, val in stats1.items():
            if key != 'gear_usage':
                st.markdown(f"- **{key.replace('_', ' ').title()}:** {val}")
    if stats1.get('gear_usage'):
        st.markdown("**Gear Usage:**")
        gear_df = pd.DataFrame(list(stats1['gear_usage'].items()), columns=['Gear', 'Count'])
        st.dataframe(gear_df, hide_index=True, use_container_width=True)

with col_s2:
    st.markdown("### Comparison Statistics")
    stats2 = calculate_telemetry_statistics(d2_tel)
    if stats2:
        for key, val in stats2.items():
            if key != 'gear_usage':
                st.markdown(f"- **{key.replace('_', ' ').title()}:** {val}")

if generate_report:
    st.markdown("---")
    st.markdown("### Telemetry Report")
    with st.spinner("Generating comprehensive telemetry report..."):
        try:
            report = generate_telemetry_report(session, driver1, driver2)
            html_report = render_report_html(report)

            import uuid
            report_path = os.path.join(tempfile.gettempdir(), f"f1_telemetry_{uuid.uuid4().hex}.html")
            try:
                with open(report_path, 'w', encoding='utf-8') as f:
                    f.write(html_report)

                with open(report_path, 'r', encoding='utf-8') as f:
                    report_html_content = f.read()

                st.components.v1.html(report_html_content, height=800, scrolling=True)

                with open(report_path, 'rb') as f:
                    report_bytes = f.read()

                st.download_button(
                    label="Download Telemetry Report (HTML)",
                    data=report_bytes,
                    file_name=f"F1_Telemetry_{year}_{gp_name}_{driver1}_vs_{driver2}.html",
                    mime="text/html",
                )
            finally:
                if os.path.exists(report_path):
                    os.unlink(report_path)

        except Exception as e:
            st.warning(f"Could not generate telemetry report: {e}")
