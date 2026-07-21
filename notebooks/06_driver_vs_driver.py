"""
F1 Pulse — Notebook 06: Driver vs Driver — Head-to-Head Comparison
===================================================================
Story: "Who is the better driver — VER or NOR? A data-driven
        head-to-head breakdown across the 2024 season."

This is the SIGNATURE analysis — a comprehensive statistical comparison.

Charts Generated:
  1. 06_h2h_scoreboard.png      — H2H record summary infographic
  2. 06_quali_gaps.png          — Qualifying gap per race
  3. 06_performance_radar.png   — 6-axis radar chart comparison
  4. 06_lap_distribution.png    — Overlapping KDE plots
  5. 06_season_momentum.png     — Points + form rating per race
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches

from src.data_loader import (
    load_session, load_session_light, load_session_results_only,
    get_head_to_head_data, get_event_schedule, enable_cache
)
from src.feature_engineering import (
    driver_rating_components, driver_consistency_score,
    calculate_race_pace_comparison
)
from src.visualizations import (
    apply_f1_theme, save_chart, COLORS,
    plot_driver_comparison_radar, plot_qualifying_gaps, plot_lap_distribution_kde
)
from src.utils import lap_time_to_seconds, format_gap

# ============================================================================
# CONFIGURATION
# ============================================================================
YEAR = 2024
DRIVER1 = 'VER'
DRIVER2 = 'NOR'

print("=" * 70)
print("🏎️  F1 PULSE — Driver vs Driver: Head-to-Head Comparison")
print(f"    {DRIVER1} vs {DRIVER2} | {YEAR} Season")
print("=" * 70)

# ============================================================================
# LOAD DATA
# ============================================================================
print("\n🔄 Loading head-to-head data across the season...")
enable_cache()
h2h_data = get_head_to_head_data(YEAR, DRIVER1, DRIVER2)
print(f"   ✅ Loaded comparison data for {len(h2h_data)} races")

# ============================================================================
# ANALYSIS: Head-to-Head Statistics
# ============================================================================
print("\n" + "─" * 50)
print(f"  ⚔️  {DRIVER1} vs {DRIVER2} — Season Statistics")
print("─" * 50)

# Qualifying H2H
quali_data = h2h_data.dropna(subset=['QualiGap'])
d1_quali_wins = len(quali_data[quali_data['QualiGap'] < 0])
d2_quali_wins = len(quali_data[quali_data['QualiGap'] > 0])
avg_quali_gap = quali_data['QualiGap'].mean() if not quali_data.empty else 0

print(f"\n  📊 QUALIFYING H2H: {DRIVER1} {d1_quali_wins} — {d2_quali_wins} {DRIVER2}")
print(f"     Average Gap: {format_gap(avg_quali_gap)}")

# Race H2H
race_data = h2h_data.dropna(subset=[f'{DRIVER1}_RacePos', f'{DRIVER2}_RacePos'])
d1_race_wins = len(race_data[race_data[f'{DRIVER1}_RacePos'] < race_data[f'{DRIVER2}_RacePos']])
d2_race_wins = len(race_data[race_data[f'{DRIVER1}_RacePos'] > race_data[f'{DRIVER2}_RacePos']])

print(f"\n  🏁 RACE H2H: {DRIVER1} {d1_race_wins} — {d2_race_wins} {DRIVER2}")

# Points comparison
d1_total_pts = h2h_data[f'{DRIVER1}_Points'].sum() if f'{DRIVER1}_Points' in h2h_data.columns else 0
d2_total_pts = h2h_data[f'{DRIVER2}_Points'].sum() if f'{DRIVER2}_Points' in h2h_data.columns else 0
print(f"\n  💰 TOTAL POINTS: {DRIVER1} {int(d1_total_pts)} — {int(d2_total_pts)} {DRIVER2}")

# Positions gained
if f'{DRIVER1}_GridPos' in h2h_data.columns and f'{DRIVER1}_RacePos' in h2h_data.columns:
    d1_gains = (h2h_data[f'{DRIVER1}_GridPos'] - h2h_data[f'{DRIVER1}_RacePos']).dropna()
    d2_gains = (h2h_data[f'{DRIVER2}_GridPos'] - h2h_data[f'{DRIVER2}_RacePos']).dropna()
    print(f"\n  🚀 AVG POSITIONS GAINED:")
    print(f"     {DRIVER1}: {d1_gains.mean():+.1f} positions/race")
    print(f"     {DRIVER2}: {d2_gains.mean():+.1f} positions/race")

# ============================================================================
# CHART 1: H2H Scoreboard Infographic
# ============================================================================
print("\n📊 Chart 1: Head-to-Head Scoreboard")
apply_f1_theme()

fig, ax = plt.subplots(figsize=(14, 7))
ax.set_xlim(0, 10)
ax.set_ylim(0, 10)
ax.axis('off')

# Background
fig.patch.set_facecolor(COLORS['background'])
ax.set_facecolor(COLORS['background'])

# Title
ax.text(5, 9.3, f"{DRIVER1} vs {DRIVER2}", fontsize=28, fontweight='bold',
        ha='center', color=COLORS['white'])
ax.text(5, 8.7, f"{YEAR} Season Head-to-Head", fontsize=14,
        ha='center', color=COLORS['text_secondary'])

# Dividing line
ax.axvline(x=5, ymin=0.1, ymax=0.8, color=COLORS['grid'], linewidth=2)

# Driver names
ax.text(2.5, 7.5, DRIVER1, fontsize=24, fontweight='bold',
        ha='center', color=COLORS['accent'])
ax.text(7.5, 7.5, DRIVER2, fontsize=24, fontweight='bold',
        ha='center', color=COLORS['accent2'])

# Stats rows
stats = [
    ('Qualifying', f'{d1_quali_wins}', f'{d2_quali_wins}', 6.5),
    ('Race Finish', f'{d1_race_wins}', f'{d2_race_wins}', 5.5),
    ('Total Points', f'{int(d1_total_pts)}', f'{int(d2_total_pts)}', 4.5),
    ('Avg Quali Gap', '', f'{format_gap(avg_quali_gap)}' if avg_quali_gap != 0 else 'N/A', 3.5),
]

for label, d1_val, d2_val, y_pos in stats:
    # Label
    ax.text(5, y_pos, label, fontsize=12, ha='center',
            color=COLORS['text_secondary'], style='italic')
    # Values
    ax.text(2.5, y_pos - 0.4, d1_val, fontsize=20, fontweight='bold',
            ha='center', color=COLORS['accent'])
    ax.text(7.5, y_pos - 0.4, d2_val, fontsize=20, fontweight='bold',
            ha='center', color=COLORS['accent2'])

# Verdict
leader = DRIVER1 if d1_total_pts > d2_total_pts else DRIVER2
ax.text(5, 1.2, f"Championship Edge: {leader}",
        fontsize=16, fontweight='bold', ha='center', color=COLORS['white'],
        bbox=dict(boxstyle='round,pad=0.5', facecolor=COLORS['card'], alpha=0.8))

save_chart(fig, '06_h2h_scoreboard.png')

# ============================================================================
# CHART 2: Qualifying Gaps
# ============================================================================
print("\n📊 Chart 2: Qualifying Gap per Race")
plot_qualifying_gaps(h2h_data, DRIVER1, DRIVER2,
                      filename='06_quali_gaps.png')

# ============================================================================
# CHART 3: Performance Radar
# ============================================================================
print("\n📊 Chart 3: Performance Radar Chart")

# Aggregate ratings across multiple races
print("   Computing multi-race aggregated driver ratings...")

all_ratings_d1 = []
all_ratings_d2 = []

# Sample 3 races for rating (first, middle, last of season)
schedule = get_event_schedule(YEAR)
race_rounds = sorted(schedule['RoundNumber'].values)
sample_rounds = [race_rounds[0], race_rounds[len(race_rounds) // 2], race_rounds[-1]]

for round_num in sample_rounds:
    try:
        race_session = load_session_light(YEAR, round_num, 'R')
        quali_session = load_session_light(YEAR, round_num, 'Q')

        r1 = driver_rating_components(race_session, quali_session, DRIVER1)
        r2 = driver_rating_components(race_session, quali_session, DRIVER2)

        all_ratings_d1.append(r1)
        all_ratings_d2.append(r2)
        print(f"   ✅ Computed ratings for Round {round_num}")
    except Exception as e:
        print(f"   ⚠️  Skipped Round {round_num}: {e}")

# Average across races
if all_ratings_d1 and all_ratings_d2:
    avg_d1 = {}
    avg_d2 = {}
    for key in all_ratings_d1[0].keys():
        avg_d1[key] = np.mean([r[key] for r in all_ratings_d1])
        avg_d2[key] = np.mean([r[key] for r in all_ratings_d2])

    plot_driver_comparison_radar(avg_d1, avg_d2, DRIVER1, DRIVER2,
                                  title=f"{DRIVER1} vs {DRIVER2} — {YEAR} Season Rating",
                                  filename='06_performance_radar.png')
else:
    print("   ⚠️  Could not compute ratings — skipping radar chart")

# ============================================================================
# CHART 4: Lap Time Distribution (KDE)
# ============================================================================
print("\n📊 Chart 4: Lap Time Distribution")
try:
    race_session = load_session(YEAR, 'Bahrain', 'R')
    plot_lap_distribution_kde(race_session, DRIVER1, DRIVER2,
                               title=f"Lap Time Distribution — {DRIVER1} vs {DRIVER2} | Bahrain GP",
                               filename='06_lap_distribution.png')
except Exception as e:
    print(f"   ⚠️  Skipped KDE plot: {e}")

# ============================================================================
# CHART 5: Season Momentum
# ============================================================================
print("\n📊 Chart 5: Season Momentum — Points & Form")
apply_f1_theme()

fig, ax1 = plt.subplots(figsize=(16, 7))

# Cumulative points
if f'{DRIVER1}_Points' in h2h_data.columns:
    d1_cum_points = h2h_data[f'{DRIVER1}_Points'].fillna(0).cumsum()
    d2_cum_points = h2h_data[f'{DRIVER2}_Points'].fillna(0).cumsum()

    ax1.plot(range(len(h2h_data)), d1_cum_points, color=COLORS['accent'],
             linewidth=2.5, label=f'{DRIVER1} Points', marker='o', markersize=4)
    ax1.plot(range(len(h2h_data)), d2_cum_points, color=COLORS['accent2'],
             linewidth=2.5, label=f'{DRIVER2} Points', marker='o', markersize=4)
    ax1.fill_between(range(len(h2h_data)), d1_cum_points, d2_cum_points,
                     alpha=0.1, color=COLORS['text_secondary'])

    ax1.set_xlabel('Race')
    ax1.set_ylabel('Cumulative Points', fontsize=11)
    ax1.set_xticks(range(len(h2h_data)))
    ax1.set_xticklabels(
        [name[:3].upper() for name in h2h_data['EventName']],
        fontsize=7, rotation=45, ha='right'
    )

    # Rolling form (3-race average points)
    ax2 = ax1.twinx()
    window = 3
    d1_rolling = h2h_data[f'{DRIVER1}_Points'].fillna(0).rolling(window, min_periods=1).mean()
    d2_rolling = h2h_data[f'{DRIVER2}_Points'].fillna(0).rolling(window, min_periods=1).mean()

    ax2.plot(range(len(h2h_data)), d1_rolling, color=COLORS['accent'],
             linewidth=1.5, linestyle='--', alpha=0.5, label=f'{DRIVER1} Form')
    ax2.plot(range(len(h2h_data)), d2_rolling, color=COLORS['accent2'],
             linewidth=1.5, linestyle='--', alpha=0.5, label=f'{DRIVER2} Form')
    ax2.set_ylabel('Rolling Avg Points (3-race)', fontsize=11, color=COLORS['text_secondary'])

    # Combined legend
    lines1, labels1 = ax1.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax1.legend(lines1 + lines2, labels1 + labels2, loc='upper left', fontsize=9)

    ax1.set_title(
        f"Season Momentum — {DRIVER1} vs {DRIVER2} | {YEAR}",
        fontsize=16, fontweight='bold', color=COLORS['white']
    )

save_chart(fig, '06_season_momentum.png')

# ============================================================================
# NARRATIVE SUMMARY
# ============================================================================
print("\n" + "=" * 70)
print("📋 HEAD-TO-HEAD VERDICT")
print("=" * 70)

print(f"""
  ⚔️  {DRIVER1} vs {DRIVER2} — {YEAR} Season Verdict:
  
  QUALIFYING:    {DRIVER1} {d1_quali_wins}–{d2_quali_wins} {DRIVER2}
  RACE FINISH:   {DRIVER1} {d1_race_wins}–{d2_race_wins} {DRIVER2}
  TOTAL POINTS:  {DRIVER1} {int(d1_total_pts)} — {int(d2_total_pts)} {DRIVER2}
  
  Overall Edge:  {leader}
""")

print(f"✅ All driver comparison charts saved to: output/")
print("=" * 70)
