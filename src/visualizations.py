"""
F1 Pulse — Visualization Module
Reusable chart functions with consistent F1 dark-theme styling.
Both matplotlib (static exports) and Plotly (dashboard) builders.
"""

import os
import matplotlib.pyplot as plt
import matplotlib as mpl
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.collections import LineCollection
from src.utils import compound_colors, lap_time_to_seconds, format_timedelta

# ============================================================================
# THEME CONFIGURATION
# ============================================================================

# F1 Dark Theme Colors
COLORS = {
    'background': '#1a1a2e',
    'surface': '#16213e',
    'card': '#0f3460',
    'text': '#e8e8e8',
    'text_secondary': '#a0a0a0',
    'accent': '#e10600',        # F1 Red
    'accent2': '#00d2be',       # Teal accent
    'grid': '#2a2a4a',
    'white': '#ffffff',
}

# Output directory
OUTPUT_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'output')
os.makedirs(OUTPUT_DIR, exist_ok=True)


def apply_f1_theme():
    """Apply the F1 dark theme to matplotlib globally."""
    plt.rcParams.update({
        'figure.facecolor': COLORS['background'],
        'axes.facecolor': COLORS['surface'],
        'axes.edgecolor': COLORS['grid'],
        'axes.labelcolor': COLORS['text'],
        'axes.titlesize': 14,
        'axes.titleweight': 'bold',
        'axes.grid': True,
        'axes.grid.axis': 'y',
        'grid.color': COLORS['grid'],
        'grid.alpha': 0.3,
        'text.color': COLORS['text'],
        'xtick.color': COLORS['text_secondary'],
        'ytick.color': COLORS['text_secondary'],
        'legend.facecolor': COLORS['surface'],
        'legend.edgecolor': COLORS['grid'],
        'legend.fontsize': 9,
        'figure.dpi': 150,
        'savefig.dpi': 200,
        'savefig.facecolor': COLORS['background'],
        'savefig.bbox': 'tight',
        'font.family': 'sans-serif',
        'font.size': 10,
    })


def save_chart(fig, filename: str):
    """Save a matplotlib figure to the output directory."""
    filepath = os.path.join(OUTPUT_DIR, filename)
    fig.savefig(filepath, dpi=200, bbox_inches='tight', facecolor=COLORS['background'])
    plt.close(fig)
    print(f"  📊 Saved: {filepath}")
    return filepath


# ============================================================================
# MATPLOTLIB CHART BUILDERS (Static Exports)
# ============================================================================

def plot_lap_time_evolution(session, drivers: list = None, top_n: int = 10,
                           title: str = None, filename: str = 'lap_evolution.png'):
    """
    Plot lap time evolution across a race for selected drivers.

    Lines are colored by tire compound.
    """
    apply_f1_theme()

    if drivers is None:
        # Pick top N finishers
        results = session.results.head(top_n)
        drivers = list(results['Abbreviation'])

    fig, ax = plt.subplots(figsize=(16, 8))
    tire_colors = compound_colors()

    for driver in drivers:
        laps = session.laps.pick_drivers(driver).copy()
        laps = laps.dropna(subset=['LapTime'])
        laps['LapTimeSeconds'] = laps['LapTime'].apply(lap_time_to_seconds)

        # Plot each stint segment with compound color
        compounds = laps['Compound'].unique()
        for compound in compounds:
            stint_laps = laps[laps['Compound'] == compound]
            color = tire_colors.get(compound, '#999999')
            ax.scatter(stint_laps['LapNumber'], stint_laps['LapTimeSeconds'],
                       s=12, color=color, alpha=0.6, zorder=3)

        # Connect with a thin line
        ax.plot(laps['LapNumber'], laps['LapTimeSeconds'],
                alpha=0.3, linewidth=0.8, color=COLORS['text_secondary'])

    # Add compound legend
    for compound, color in tire_colors.items():
        if compound in ['SOFT', 'MEDIUM', 'HARD']:
            ax.scatter([], [], color=color, label=compound.capitalize(), s=40)

    event_name = session.event['EventName']
    ax.set_title(title or f'{event_name} {session.event.year} — Lap Time Evolution',
                 fontsize=16, fontweight='bold', color=COLORS['white'])
    ax.set_xlabel('Lap Number')
    ax.set_ylabel('Lap Time (seconds)')
    ax.legend(loc='upper right')

    return save_chart(fig, filename)


def plot_tire_degradation(deg_data: pd.DataFrame, driver: str,
                          title: str = None, filename: str = 'tire_degradation.png'):
    """
    Bar chart showing tire degradation rate per stint.
    """
    apply_f1_theme()
    tire_colors = compound_colors()

    fig, ax = plt.subplots(figsize=(10, 6))

    bars = ax.bar(
        range(len(deg_data)),
        deg_data['DegradationRate'],
        color=[tire_colors.get(c, '#999') for c in deg_data['Compound']],
        edgecolor=COLORS['grid'],
        linewidth=0.5,
    )

    # Add value labels
    for bar, rate in zip(bars, deg_data['DegradationRate']):
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.002,
                f'{rate:.3f}', ha='center', va='bottom',
                fontsize=9, color=COLORS['text'])

    ax.set_xticks(range(len(deg_data)))
    ax.set_xticklabels([f"Stint {row['Stint']}\n({row['Compound'][:3]})\nL{row['StartLap']}-{row['EndLap']}"
                        for _, row in deg_data.iterrows()], fontsize=8)
    ax.set_ylabel('Degradation Rate (sec/lap)')
    ax.set_title(title or f'{driver} — Tire Degradation per Stint',
                 fontsize=14, fontweight='bold', color=COLORS['white'])

    return save_chart(fig, filename)


def plot_compound_performance(session, top_n: int = 10,
                              title: str = None, filename: str = 'compound_violin.png'):
    """
    Violin/box plot comparing lap time distributions across tire compounds.
    """
    apply_f1_theme()
    tire_colors = compound_colors()

    results = session.results.head(top_n)
    drivers = list(results['Abbreviation'])

    all_laps = session.laps.pick_drivers(drivers).copy()
    all_laps = all_laps.dropna(subset=['LapTime', 'Compound'])
    all_laps['LapTimeSeconds'] = all_laps['LapTime'].apply(lap_time_to_seconds)

    # Remove outliers
    median = all_laps['LapTimeSeconds'].median()
    all_laps = all_laps[all_laps['LapTimeSeconds'] < median * 1.05]

    fig, ax = plt.subplots(figsize=(12, 7))

    compounds_present = [c for c in ['SOFT', 'MEDIUM', 'HARD'] if c in all_laps['Compound'].values]
    palette = {c: tire_colors[c] for c in compounds_present}

    sns.violinplot(data=all_laps, x='Compound', y='LapTimeSeconds',
                   order=compounds_present, hue='Compound', palette=palette,
                   inner='box', linewidth=0.8, ax=ax, legend=False)

    ax.set_title(title or f"Compound Performance — {session.event['EventName']} {session.event.year}",
                 fontsize=14, fontweight='bold', color=COLORS['white'])
    ax.set_xlabel('Tire Compound')
    ax.set_ylabel('Lap Time (seconds)')

    return save_chart(fig, filename)


def plot_speed_trace_comparison(session, driver1: str, driver2: str,
                                 title: str = None, filename: str = 'speed_trace.png'):
    """
    Overlay speed traces for the fastest laps of two drivers.
    """
    apply_f1_theme()

    d1_lap = session.laps.pick_drivers(driver1).pick_fastest()
    d2_lap = session.laps.pick_drivers(driver2).pick_fastest()

    d1_tel = d1_lap.get_telemetry().add_distance()
    d2_tel = d2_lap.get_telemetry().add_distance()

    fig, axes = plt.subplots(3, 1, figsize=(16, 12), height_ratios=[3, 1, 1])
    fig.subplots_adjust(hspace=0.15)

    # Get team colors
    try:
        import fastf1.plotting
        d1_color = '#' + session.get_driver(driver1)['TeamColor']
        d2_color = '#' + session.get_driver(driver2)['TeamColor']
    except Exception:
        d1_color = COLORS['accent']
        d2_color = COLORS['accent2']

    # Speed trace
    axes[0].plot(d1_tel['Distance'], d1_tel['Speed'], color=d1_color,
                 label=driver1, linewidth=1.5, alpha=0.9)
    axes[0].plot(d2_tel['Distance'], d2_tel['Speed'], color=d2_color,
                 label=driver2, linewidth=1.5, alpha=0.9)
    axes[0].set_ylabel('Speed (km/h)')
    axes[0].legend(loc='lower right', fontsize=11)
    axes[0].set_title(
        title or f"Speed Comparison — {driver1} vs {driver2} | {session.event['EventName']} {session.event.year}",
        fontsize=14, fontweight='bold', color=COLORS['white']
    )

    # Throttle
    axes[1].plot(d1_tel['Distance'], d1_tel['Throttle'], color=d1_color, linewidth=1, alpha=0.8)
    axes[1].plot(d2_tel['Distance'], d2_tel['Throttle'], color=d2_color, linewidth=1, alpha=0.8)
    axes[1].set_ylabel('Throttle %')
    axes[1].set_ylim(-5, 105)

    # Brake
    axes[2].plot(d1_tel['Distance'], d1_tel['Brake'].astype(int) * 100,
                 color=d1_color, linewidth=1, alpha=0.8)
    axes[2].plot(d2_tel['Distance'], d2_tel['Brake'].astype(int) * 100,
                 color=d2_color, linewidth=1, alpha=0.8)
    axes[2].set_ylabel('Brake')
    axes[2].set_xlabel('Distance (m)')
    axes[2].set_ylim(-5, 105)

    return save_chart(fig, filename)


def plot_track_speed_map(session, driver: str,
                         title: str = None, filename: str = 'track_speed.png'):
    """
    Draw the track outline colored by speed from telemetry.
    """
    apply_f1_theme()

    lap = session.laps.pick_drivers(driver).pick_fastest()
    tel = lap.get_telemetry()

    x = tel['X'].values
    y = tel['Y'].values
    speed = tel['Speed'].values

    # Create line segments
    points = np.array([x, y]).T.reshape(-1, 1, 2)
    segments = np.concatenate([points[:-1], points[1:]], axis=1)

    fig, ax = plt.subplots(figsize=(12, 10))
    fig.patch.set_facecolor(COLORS['background'])
    ax.set_facecolor(COLORS['background'])

    # Color by speed
    norm = plt.Normalize(speed.min(), speed.max())
    cmap = mpl.colormaps['RdYlGn']
    lc = LineCollection(segments, cmap=cmap, norm=norm, linewidth=4)
    lc.set_array(speed[:-1])
    ax.add_collection(lc)

    cbar = plt.colorbar(lc, ax=ax, shrink=0.8, pad=0.02)
    cbar.set_label('Speed (km/h)', color=COLORS['text'])
    cbar.ax.yaxis.set_tick_params(color=COLORS['text_secondary'])
    plt.setp(plt.getp(cbar.ax.axes, 'yticklabels'), color=COLORS['text_secondary'])

    ax.set_xlim(x.min() - 500, x.max() + 500)
    ax.set_ylim(y.min() - 500, y.max() + 500)
    ax.set_aspect('equal')
    ax.axis('off')

    ax.set_title(
        title or f"Track Speed Map — {driver} | {session.event['EventName']} {session.event.year}",
        fontsize=14, fontweight='bold', color=COLORS['white'], pad=20
    )

    return save_chart(fig, filename)


def plot_strategy_timeline(session, top_n: int = 15,
                            title: str = None, filename: str = 'strategy.png'):
    """
    Horizontal bar chart showing tire strategy per driver.
    """
    apply_f1_theme()
    tire_colors = compound_colors()

    results = session.results.head(top_n)
    drivers = list(results['Abbreviation'])

    fig, ax = plt.subplots(figsize=(16, 8))

    for i, driver in enumerate(reversed(drivers)):
        laps = session.laps.pick_drivers(driver)
        if laps.empty:
            continue

        stints = []
        current_compound = None
        stint_start = None

        for _, lap in laps.iterrows():
            compound = lap.get('Compound', 'UNKNOWN')
            lap_num = lap['LapNumber']

            if compound != current_compound:
                if current_compound is not None:
                    stints.append((stint_start, prev_lap - stint_start + 1, current_compound))
                current_compound = compound
                stint_start = lap_num
            prev_lap = lap_num

        if current_compound is not None:
            stints.append((stint_start, prev_lap - stint_start + 1, current_compound))

        for start, length, compound in stints:
            color = tire_colors.get(compound, '#999999')
            ax.barh(i, length, left=start, height=0.6,
                    color=color, edgecolor=COLORS['background'], linewidth=0.5)

    ax.set_yticks(range(len(drivers)))
    ax.set_yticklabels(list(reversed(drivers)), fontsize=9)
    ax.set_xlabel('Lap Number')
    ax.set_title(
        title or f"Tire Strategy — {session.event['EventName']} {session.event.year}",
        fontsize=14, fontweight='bold', color=COLORS['white']
    )

    # Compound legend
    for compound in ['SOFT', 'MEDIUM', 'HARD', 'INTERMEDIATE', 'WET']:
        if compound in tire_colors:
            ax.barh(0, 0, color=tire_colors[compound], label=compound.capitalize())
    ax.legend(loc='lower right', fontsize=9)

    return save_chart(fig, filename)


def plot_position_changes(session, top_n: int = 15,
                           title: str = None, filename: str = 'position_changes.png'):
    """
    Line chart showing position changes throughout the race.
    """
    apply_f1_theme()

    results = session.results.head(top_n)
    drivers = list(results['Abbreviation'])

    fig, ax = plt.subplots(figsize=(16, 8))

    for driver in drivers:
        laps = session.laps.pick_drivers(driver)
        if laps.empty:
            continue

        try:
            color = '#' + session.get_driver(driver)['TeamColor']
        except Exception:
            color = COLORS['text_secondary']

        ax.plot(laps['LapNumber'], laps['Position'],
                color=color, linewidth=1.8, alpha=0.85, label=driver)

    ax.set_ylim(top_n + 0.5, 0.5)
    ax.set_xlabel('Lap Number')
    ax.set_ylabel('Position')
    ax.set_title(
        title or f"Position Changes — {session.event['EventName']} {session.event.year}",
        fontsize=14, fontweight='bold', color=COLORS['white']
    )
    ax.legend(loc='center left', bbox_to_anchor=(1, 0.5), fontsize=8, ncol=1)

    return save_chart(fig, filename)


def plot_driver_comparison_radar(ratings1: dict, ratings2: dict,
                                  driver1: str, driver2: str,
                                  title: str = None, filename: str = 'radar.png'):
    """
    Radar chart comparing two drivers across multiple dimensions.
    """
    apply_f1_theme()

    categories = list(ratings1.keys())
    N = len(categories)

    # Create angles for radar
    angles = [n / float(N) * 2 * np.pi for n in range(N)]
    angles += angles[:1]

    values1 = [ratings1[c] for c in categories] + [ratings1[categories[0]]]
    values2 = [ratings2[c] for c in categories] + [ratings2[categories[0]]]

    fig, ax = plt.subplots(figsize=(8, 8), subplot_kw=dict(polar=True))
    fig.patch.set_facecolor(COLORS['background'])
    ax.set_facecolor(COLORS['background'])

    # Draw the radar
    ax.plot(angles, values1, 'o-', linewidth=2, color=COLORS['accent'], label=driver1, markersize=6)
    ax.fill(angles, values1, alpha=0.15, color=COLORS['accent'])
    ax.plot(angles, values2, 'o-', linewidth=2, color=COLORS['accent2'], label=driver2, markersize=6)
    ax.fill(angles, values2, alpha=0.15, color=COLORS['accent2'])

    # Set category labels
    ax.set_xticks(angles[:-1])
    ax.set_xticklabels(categories, fontsize=10, color=COLORS['text'])

    # Style
    ax.set_ylim(0, 100)
    ax.set_yticks([20, 40, 60, 80, 100])
    ax.set_yticklabels(['20', '40', '60', '80', '100'], fontsize=7, color=COLORS['text_secondary'])
    ax.spines['polar'].set_color(COLORS['grid'])
    ax.grid(color=COLORS['grid'], alpha=0.3)

    ax.set_title(title or f'{driver1} vs {driver2}',
                 fontsize=16, fontweight='bold', color=COLORS['white'], pad=30)
    ax.legend(loc='lower right', bbox_to_anchor=(1.15, -0.05), fontsize=11)

    return save_chart(fig, filename)


def plot_qualifying_gaps(h2h_data: pd.DataFrame, driver1: str, driver2: str,
                          title: str = None, filename: str = 'quali_gaps.png'):
    """
    Bar chart showing qualifying gap per race (green = driver1 faster, red = driver2).
    """
    apply_f1_theme()

    data = h2h_data.dropna(subset=['QualiGap']).copy()

    fig, ax = plt.subplots(figsize=(16, 6))

    colors = [COLORS['accent2'] if g < 0 else COLORS['accent'] for g in data['QualiGap']]
    bars = ax.bar(range(len(data)), data['QualiGap'], color=colors, edgecolor=COLORS['background'], linewidth=0.3)

    ax.set_xticks(range(len(data)))
    ax.set_xticklabels(data['EventName'].apply(lambda x: x[:3].upper()), fontsize=8, rotation=45)
    ax.axhline(y=0, color=COLORS['text_secondary'], linewidth=0.5)
    ax.set_ylabel('Gap (seconds)')
    ax.set_title(
        title or f"Qualifying Gap — {driver1} vs {driver2} (↓ = {driver1} faster)",
        fontsize=14, fontweight='bold', color=COLORS['white']
    )

    # Add legend
    ax.bar(0, 0, color=COLORS['accent2'], label=f'{driver1} faster')
    ax.bar(0, 0, color=COLORS['accent'], label=f'{driver2} faster')
    ax.legend(fontsize=9)

    return save_chart(fig, filename)


def plot_lap_distribution_kde(session, driver1: str, driver2: str,
                               title: str = None, filename: str = 'lap_kde.png'):
    """
    Overlapping KDE plots comparing lap time distributions of two drivers.
    """
    apply_f1_theme()

    from src.utils import clean_laps

    d1_laps = clean_laps(session.laps.pick_drivers(driver1))
    d2_laps = clean_laps(session.laps.pick_drivers(driver2))

    d1_times = d1_laps['LapTime'].apply(lap_time_to_seconds).dropna()
    d2_times = d2_laps['LapTime'].apply(lap_time_to_seconds).dropna()

    fig, ax = plt.subplots(figsize=(12, 6))

    try:
        d1_color = '#' + session.get_driver(driver1)['TeamColor']
        d2_color = '#' + session.get_driver(driver2)['TeamColor']
    except Exception:
        d1_color = COLORS['accent']
        d2_color = COLORS['accent2']

    sns.kdeplot(d1_times, ax=ax, color=d1_color, fill=True, alpha=0.3,
                linewidth=2, label=driver1)
    sns.kdeplot(d2_times, ax=ax, color=d2_color, fill=True, alpha=0.3,
                linewidth=2, label=driver2)

    ax.set_xlabel('Lap Time (seconds)')
    ax.set_ylabel('Density')
    ax.set_title(
        title or f"Lap Time Distribution — {driver1} vs {driver2}",
        fontsize=14, fontweight='bold', color=COLORS['white']
    )
    ax.legend(fontsize=11)

    return save_chart(fig, filename)
