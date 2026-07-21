"""
F1 Pulse — Dashboard Component — KPI Cards and Scoreboards
Provides styled HTML components using our custom F1 theme.
"""

import streamlit as st


def metric_card(title: str, value: str, delta: str = None, delta_positive: bool = True) -> str:
    """
    Renders a premium custom styled metric card.
    Must be rendered in st.markdown(..., unsafe_allow_html=True).
    """
    delta_html = ""
    if delta:
        color = "#00d2be" if delta_positive else "#e10600"
        arrow = "↑" if delta_positive else "↓"
        delta_html = f'<div style="color: {color}; font-size: 13px; font-weight: 600; margin-top: 5px;">{arrow} {delta}</div>'

    html = f"""
    <div class="f1-card">
        <div style="color: #a0a0a0; font-size: 13px; font-weight: 500; text-transform: uppercase; letter-spacing: 0.5px;">{title}</div>
        <div style="color: #ffffff; font-size: 26px; font-weight: 700; margin-top: 8px; line-height: 1.1;">{value}</div>
        {delta_html}
    </div>
    """
    return html


def render_h2h_scoreboard(d1: str, d2: str, stats: dict):
    """
    Renders an infographic scoreboard matching our design plans.
    """
    st.markdown(f"""
    <div class="scoreboard-card" style="margin-bottom: 25px;">
        <div style="display: flex; justify-content: space-between; align-items: center;">
            <div style="text-align: left; width: 35%;">
                <span class="f1-badge" style="background-color: #00d2be;">{d1}</span>
                <div style="font-size: 28px; font-weight: 800; color: #00d2be; margin-top: 5px;">{stats.get('d1_points', 0)} <span style="font-size: 14px; font-weight: 500; color: #a0a0a0;">PTS</span></div>
            </div>
            <div style="text-align: center; width: 30%;">
                <div style="font-size: 14px; font-weight: 700; color: #ffffff; letter-spacing: 1px;">HEAD TO HEAD</div>
                <div style="font-size: 12px; font-weight: 500; color: #a0a0a0; margin-top: 2px;">2024 SEASON</div>
            </div>
            <div style="text-align: right; width: 35%;">
                <span class="f1-badge" style="background-color: #e10600;">{d2}</span>
                <div style="font-size: 28px; font-weight: 800; color: #e10600; margin-top: 5px;">{stats.get('d2_points', 0)} <span style="font-size: 14px; font-weight: 500; color: #a0a0a0;">PTS</span></div>
            </div>
        </div>
        <hr style="border-top: 1px solid rgba(255,255,255,0.08); margin: 15px 0;">
        <div style="display: flex; flex-direction: column; gap: 10px;">
            <!-- Quali Battle Row -->
            <div style="display: flex; justify-content: space-between; align-items: center; font-size: 14px;">
                <div style="width: 20%; text-align: left; font-weight: 700; color: #00d2be;">{stats.get('d1_quali_wins', 0)}</div>
                <div style="width: 60%; text-align: center; color: #a0a0a0;">Qualifying Head-to-Head</div>
                <div style="width: 20%; text-align: right; font-weight: 700; color: #e10600;">{stats.get('d2_quali_wins', 0)}</div>
            </div>
            <!-- Race Battle Row -->
            <div style="display: flex; justify-content: space-between; align-items: center; font-size: 14px;">
                <div style="width: 20%; text-align: left; font-weight: 700; color: #00d2be;">{stats.get('d1_race_wins', 0)}</div>
                <div style="width: 60%; text-align: center; color: #a0a0a0;">Race Head-to-Head</div>
                <div style="width: 20%; text-align: right; font-weight: 700; color: #e10600;">{stats.get('d2_race_wins', 0)}</div>
            </div>
            <!-- Quali Gap Row -->
            <div style="display: flex; justify-content: space-between; align-items: center; font-size: 14px;">
                <div style="width: 25%; text-align: left; font-weight: 700; color: #00d2be;">
                    {stats.get('d1_avg_gap_str', '')}
                </div>
                <div style="width: 50%; text-align: center; color: #a0a0a0;">Average Qualifying Gap</div>
                <div style="width: 25%; text-align: right; font-weight: 700; color: #e10600;">
                    {stats.get('d2_avg_gap_str', '')}
                </div>
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)
