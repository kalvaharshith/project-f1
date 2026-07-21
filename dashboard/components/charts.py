"""
F1 Pulse — Dashboard Component — Interactive Plotly Charts
Provides robust chart wrappers for Streamlit with high visual quality.
"""

import plotly.graph_objects as go
import plotly.express as px
import pandas as pd
import numpy as np
from src.utils import compound_colors, lap_time_to_seconds

# Dashboard theme settings
PLOTLY_THEME_LAYOUT = {
    'paper_bgcolor': 'rgba(13, 17, 23, 0)',  # transparent, inherits card bg
    'plot_bgcolor': 'rgba(0, 0, 0, 0.1)',
    'font': {'color': '#e8e8e8', 'family': 'Inter, sans-serif'},
    'margin': {'t': 40, 'b': 40, 'l': 50, 'r': 30},
    'xaxis': {
        'gridcolor': '#2a2a4a',
        'linecolor': '#2a2a4a',
        'zeroline': False,
        'tickfont': {'color': '#a0a0a0'},
        'title': {'font': {'color': '#e8e8e8'}}
    },
    'yaxis': {
        'gridcolor': '#2a2a4a',
        'linecolor': '#2a2a4a',
        'zeroline': False,
        'tickfont': {'color': '#a0a0a0'},
        'title': {'font': {'color': '#e8e8e8'}}
    },
    'legend': {
        'bgcolor': 'rgba(22, 27, 34, 0.8)',
        'bordercolor': '#2a2a4a',
        'borderwidth': 1
    }
}


def create_points_progression_chart(results_df: pd.DataFrame, top_drivers: list, race_names: dict) -> go.Figure:
    """Cumulative points line chart with interactive hover tooltips."""
    fig = go.Figure()

    # Get all rounds
    all_rounds = sorted(results_df['Round'].unique())
    
    for driver in top_drivers:
        driver_data = results_df[results_df['Abbreviation'] == driver].sort_values('Round')
        cumulative_points = driver_data.groupby('Round')['Points'].sum().cumsum()
        cumulative_points = cumulative_points.reindex(all_rounds, method='ffill').fillna(0)

        # Team color lookup
        try:
            team_color_hex = '#' + str(driver_data.iloc[0].get('TeamColor', 'FFFFFF'))
            if len(team_color_hex) < 4:
                team_color_hex = '#FFFFFF'
        except Exception:
            team_color_hex = '#FFFFFF'

        # Hover text containing GP name and points
        hover_text = [
            f"<b>{driver}</b><br>Round {r}: {race_names.get(r, 'Unknown GP')}<br>Points: {int(val)}"
            for r, val in zip(cumulative_points.index, cumulative_points.values)
        ]

        fig.add_trace(go.Scatter(
            x=list(cumulative_points.index),
            y=list(cumulative_points.values),
            mode='lines+markers',
            name=driver,
            line=dict(color=team_color_hex, width=2.5),
            marker=dict(size=5),
            text=hover_text,
            hoverinfo='text'
        ))

    # Update layout
    layout = PLOTLY_THEME_LAYOUT.copy()
    layout.update({
        'title': 'Championship Points Progression',
        'xaxis': {
            **layout['xaxis'],
            'title': 'Round',
            'tickmode': 'array',
            'tickvals': all_rounds,
            'ticktext': [race_names.get(r, str(r))[:3].upper() for r in all_rounds]
        },
        'yaxis': {**layout['yaxis'], 'title': 'Cumulative Points'},
        'hovermode': 'closest'
    })
    fig.update_layout(layout)
    return fig


def create_constructors_standings_chart(results_df: pd.DataFrame) -> go.Figure:
    """Bar chart for constructor points standings."""
    constructor_pts = results_df.groupby('TeamName')['Points'].sum().sort_values(ascending=True).reset_index()

    colors = []
    for _, row in constructor_pts.iterrows():
        try:
            team_row = results_df[results_df['TeamName'] == row['TeamName']].iloc[0]
            colors.append('#' + str(team_row.get('TeamColor', 'FFFFFF')))
        except Exception:
            colors.append('#e10600')

    fig = go.Figure(go.Bar(
        x=constructor_pts['Points'],
        y=constructor_pts['TeamName'],
        orientation='h',
        marker=dict(color=colors, line=dict(color='rgba(0,0,0,0)', width=1)),
        hoverinfo='x+y'
    ))

    layout = PLOTLY_THEME_LAYOUT.copy()
    layout.update({
        'title': 'Constructor Standings',
        'xaxis': {**layout['xaxis'], 'title': 'Total Points'},
        'yaxis': {**layout['yaxis'], 'title': ''}
    })
    fig.update_layout(layout)
    return fig


def create_quali_gaps_chart(h2h_df: pd.DataFrame, driver1: str, driver2: str) -> go.Figure:
    """Qualifying gap bar chart (interactive Plotly version)."""
    clean_df = h2h_df.dropna(subset=['QualiGap']).copy()

    # Define bar colors: green for d1 faster, red for d2
    colors = ['#00d2be' if gap < 0 else '#e10600' for gap in clean_df['QualiGap']]

    hover_text = [
        f"<b>{row['EventName']}</b><br>Gap: {row['QualiGap']:.3f}s<br>"
        f"{driver1}: {row[f'{driver1}_QualiTime']:.3f}s<br>"
        f"{driver2}: {row[f'{driver2}_QualiTime']:.3f}s"
        for _, row in clean_df.iterrows()
    ]

    fig = go.Figure(go.Bar(
        x=list(range(len(clean_df))),
        y=clean_df['QualiGap'],
        marker_color=colors,
        text=hover_text,
        hoverinfo='text'
    ))

    layout = PLOTLY_THEME_LAYOUT.copy()
    layout.update({
        'title': f"Qualifying Gap: {driver1} vs {driver2} (Negative = {driver1} Faster)",
        'xaxis': {
            **layout['xaxis'],
            'title': 'Race',
            'tickmode': 'array',
            'tickvals': list(range(len(clean_df))),
            'ticktext': [row['EventName'][:3].upper() for _, row in clean_df.iterrows()]
        },
        'yaxis': {**layout['yaxis'], 'title': 'Delta (seconds)'}
    })
    fig.update_layout(layout)
    return fig


def create_driver_radar_chart(ratings1: dict, ratings2: dict, d1: str, d2: str) -> go.Figure:
    """Radar chart comparing two drivers on 6 attributes."""
    categories = list(ratings1.keys())

    fig = go.Figure()

    fig.add_trace(go.Scatterpolar(
        r=[ratings1[c] for c in categories] + [ratings1[categories[0]]],
        theta=categories + [categories[0]],
        fill='toself',
        name=d1,
        line=dict(color='#00d2be', width=2),
        fillcolor='rgba(0, 210, 190, 0.15)'
    ))

    fig.add_trace(go.Scatterpolar(
        r=[ratings2[c] for c in categories] + [ratings2[categories[0]]],
        theta=categories + [categories[0]],
        fill='toself',
        name=d2,
        line=dict(color='#e10600', width=2),
        fillcolor='rgba(225, 6, 0, 0.15)'
    ))

    layout = PLOTLY_THEME_LAYOUT.copy()
    layout.update({
        'title': f"Driver DNA Face-Off: {d1} vs {d2}",
        'polar': {
            'radialaxis': {
                'visible': True,
                'range': [0, 100],
                'gridcolor': '#2a2a4a',
                'linecolor': '#2a2a4a'
            },
            'angularaxis': {
                'gridcolor': '#2a2a4a',
                'linecolor': '#2a2a4a'
            },
            'bgcolor': 'rgba(13, 17, 23, 0)'
        }
    })
    fig.update_layout(layout)
    return fig


def create_speed_trace_plotly(d1_tel: pd.DataFrame, d2_tel: pd.DataFrame,
                             d1: str, d2: str, d1_color: str, d2_color: str) -> go.Figure:
    """Plotly speed trace overlay with linked telemetry variables."""
    from plotly.subplots import make_subplots
    fig = make_subplots(rows=3, cols=1, shared_xaxes=True, 
                        vertical_spacing=0.05,
                        row_heights=[0.5, 0.25, 0.25])

    # Speed
    fig.add_trace(
        go.Scatter(x=d1_tel['Distance'], y=d1_tel['Speed'], name=f"{d1} Speed", line=dict(color=d1_color, width=1.5)),
        row=1, col=1
    )
    fig.add_trace(
        go.Scatter(x=d2_tel['Distance'], y=d2_tel['Speed'], name=f"{d2} Speed", line=dict(color=d2_color, width=1.5)),
        row=1, col=1
    )

    # Throttle
    fig.add_trace(
        go.Scatter(x=d1_tel['Distance'], y=d1_tel['Throttle'], name=f"{d1} Throttle", line=dict(color=d1_color, width=1), showlegend=False),
        row=2, col=1
    )
    fig.add_trace(
        go.Scatter(x=d2_tel['Distance'], y=d2_tel['Throttle'], name=f"{d2} Throttle", line=dict(color=d2_color, width=1), showlegend=False),
        row=2, col=1
    )

    # Brake
    fig.add_trace(
        go.Scatter(x=d1_tel['Distance'], y=d1_tel['Brake'].astype(int)*100, name=f"{d1} Brake", line=dict(color=d1_color, width=1), showlegend=False),
        row=3, col=1
    )
    fig.add_trace(
        go.Scatter(x=d2_tel['Distance'], y=d2_tel['Brake'].astype(int)*100, name=f"{d2} Brake", line=dict(color=d2_color, width=1), showlegend=False),
        row=3, col=1
    )

    # Layout modifications
    layout = PLOTLY_THEME_LAYOUT.copy()
    layout.update({
        'title': f"Lap Telemetry Overlay: {d1} vs {d2}",
        'height': 600,
        'hovermode': 'x unified'
    })
    fig.update_layout(layout)
    fig.update_yaxes(title_text="Speed (km/h)", row=1, col=1)
    fig.update_yaxes(title_text="Throttle %", row=2, col=1)
    fig.update_yaxes(title_text="Brake (0/100)", row=3, col=1)
    fig.update_xaxes(title_text="Lap Distance (m)", row=3, col=1)
    return fig


def create_track_speed_plotly(tel_df: pd.DataFrame, driver: str) -> go.Figure:
    """Plotly ScatterGL plot mapping track coordinates colored by speed."""
    fig = go.Figure(data=go.Scattergl(
        x=tel_df['X'],
        y=tel_df['Y'],
        mode='markers',
        marker=dict(
            size=4,
            color=tel_df['Speed'],
            colorscale='RdYlGn',
            colorbar=dict(title='Speed (km/h)', color='#e8e8e8'),
            showscale=True
        ),
        text=tel_df['Speed'].apply(lambda s: f"{int(s)} km/h"),
        hoverinfo='text+x+y'
    ))

    layout = PLOTLY_THEME_LAYOUT.copy()
    layout.update({
        'title': f"Speed Map: {driver}",
        'xaxis': {**layout['xaxis'], 'visible': False},
        'yaxis': {**layout['yaxis'], 'visible': False, 'scaleanchor': 'x', 'scaleratio': 1},
        'height': 600
    })
    fig.update_layout(layout)
    return fig


def create_strategy_timeline_plotly(session) -> go.Figure:
    """Plotly horizontal strategy timeline bar chart."""
    results = session.results.head(10)
    drivers = list(results['Abbreviation'])

    data = []
    tire_colors = compound_colors()

    for driver in drivers:
        laps = session.laps.pick_drivers(driver)
        if laps.empty:
            continue

        # Segment into stints
        current_compound = None
        stint_start = 1
        stint_num = 1

        for _, lap in laps.iterrows():
            compound = lap.get('Compound', 'UNKNOWN')
            lap_num = lap['LapNumber']

            if compound != current_compound:
                if current_compound is not None:
                    data.append({
                        'Driver': driver,
                        'Stint': stint_num,
                        'Compound': current_compound,
                        'Start': stint_start,
                        'Duration': lap_num - stint_start,
                        'Color': tire_colors.get(current_compound, '#999999')
                    })
                    stint_num += 1
                current_compound = compound
                stint_start = lap_num
            prev_lap = lap_num

        # Add last stint
        if current_compound is not None:
            data.append({
                'Driver': driver,
                'Stint': stint_num,
                'Compound': current_compound,
                'Start': stint_start,
                'Duration': prev_lap - stint_start + 1,
                'Color': tire_colors.get(current_compound, '#999999')
            })

    df = pd.DataFrame(data)
    if df.empty:
        return go.Figure()

    fig = go.Figure()
    
    # Render horizontal bars for each driver
    for compound in df['Compound'].unique():
        compound_df = df[df['Compound'] == compound]
        color = tire_colors.get(compound, '#999999')
        
        fig.add_trace(go.Bar(
            y=compound_df['Driver'],
            x=compound_df['Duration'],
            base=compound_df['Start'],
            orientation='h',
            name=compound.capitalize(),
            marker_color=color,
            hoverinfo='text',
            text=[f"{row['Driver']}<br>Stint {row['Stint']}: {row['Compound']}<br>Laps: {row['Start']}-{row['Start']+row['Duration']-1}"
                  for _, row in compound_df.iterrows()]
        ))

    layout = PLOTLY_THEME_LAYOUT.copy()
    layout.update({
        'title': 'Race Stint & Tire Strategies',
        'barmode': 'stack',
        'xaxis': {**layout['xaxis'], 'title': 'Lap Number'},
        'yaxis': {**layout['yaxis'], 'title': '', 'categoryorder': 'array', 'categoryarray': list(reversed(drivers))},
        'height': 450
    })
    fig.update_layout(layout)
    return fig
