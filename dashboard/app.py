import streamlit as st
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

st.set_page_config(
    page_title="F1 Pulse — Formula 1 Analytics",
    page_icon="\U0001f3ce\ufe0f",
    layout="wide",
    initial_sidebar_state="expanded"
)

theme_css_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'styles', 'theme.css')
if os.path.exists(theme_css_path):
    with open(theme_css_path) as f:
        st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)
else:
    st.warning("Custom CSS theme styling not found.")

st.markdown("""
<div style="text-align: center; margin-bottom: 40px; padding: 25px 0;">
    <h1 style="font-size: 45px; border: none !important; margin-bottom: 5px !important;">F1 PULSE</h1>
    <div style="font-size: 18px; color: #a0a0a0; font-weight: 500; letter-spacing: 2px;">FORMULA 1 DATA ANALYTICS SYSTEM</div>
</div>
""", unsafe_allow_html=True)

col1, col2 = st.columns([1, 1])

with col1:
    st.markdown("### Welcome to F1 Pulse!")
    st.markdown("""
    This interactive portfolio dashboard utilizes **FastF1** telemetry and session data to answer strategic, statistical, and telemetry-level questions about Formula 1 racing.

    Whether you are analyzing a teammate qualifying battle, exploring tire strategy, or overlaying speed and brake traces to see where lap time is found — F1 Pulse packages these raw data points into actionable insights.

    **Use the Sidebar to navigate through the pages:**
    1. **Season Overview**: Championship standings, points trajectories, and constructors performance.
    2. **Race Analysis**: Complete stint strategy maps, lap time distributions, and position changes.
    3. **Driver vs Driver**: Infographic head-to-head records, DNA radar charts, and comparative qualifying gaps.
    4. **Telemetry Explorer**: Interactive speed trace overlay, throttle/brake telemetry, track coordinates mapping, and **downloadable HTML telemetry reports**.
    5. **Strategy Lab**: Pit window simulations and tire strategy optimization.
    """)

with col2:
    st.markdown("### Showcase Highlights")
    st.markdown("""
    <div class="f1-card">
        <span class="f1-badge">Telemetry Face-Off</span>
        <div style="font-weight: 700; margin-top: 8px; font-size: 16px;">Real-time Speed Trace Comparison</div>
        <div style="font-size: 13px; color: #a0a0a0; margin-top: 5px;">
            Overlay telemetry to identify precise corner entry speeds and early throttle application deltas between two drivers.
        </div>
    </div>
    <div class="f1-card">
        <span class="f1-badge" style="background-color: #00d2be;">Telemetry Report</span>
        <div style="font-weight: 700; margin-top: 8px; font-size: 16px;">Comprehensive F1-Style Reports</div>
        <div style="font-size: 13px; color: #a0a0a0; margin-top: 5px;">
            Generate downloadable HTML telemetry reports with speed analysis, sector breakdowns, DRS analysis, gear usage, and driving style comparison.
        </div>
    </div>
    <div class="f1-card">
        <span class="f1-badge" style="background-color: #3671C6;">Strategy Lab</span>
        <div style="font-weight: 700; margin-top: 8px; font-size: 16px;">Race Stint Matrix</div>
        <div style="font-size: 13px; color: #a0a0a0; margin-top: 5px;">
            Plotting stint lengths and compound degradation rates to find the theoretical optimal strategy.
        </div>
    </div>
    """, unsafe_allow_html=True)

st.markdown("---")
st.markdown("""
<div style="text-align: center; color: #a0a0a0; font-size: 12px; margin-top: 20px;">
    F1 Pulse Analytics System | Powered by Python, FastF1, and Streamlit
</div>
""", unsafe_allow_html=True)
