"""
F1 Pulse — Notebook 04: Tire Strategy Optimizer ("Race Strategist")
===================================================================
Story: "What was the optimal tire strategy for the 2024 Bahrain GP,
        and did any team get it wrong?"

Charts Generated:
  1. 04_strategy_timeline.png  — All drivers' stint strategies
  2. 04_pit_window.png         — Pit stop lap vs. position change
  3. 04_position_changes.png   — Position changes through the race
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

from src.data_loader import load_session, get_total_race_laps
from src.visualizations import (
    apply_f1_theme, save_chart, COLORS,
    plot_strategy_timeline, plot_position_changes
)
from src.utils import (
    lap_time_to_seconds, compound_colors, get_stint_info, format_timedelta
)

# ============================================================================
# CONFIGURATION
# ============================================================================
YEAR = 2024
GP = 'Bahrain'

print("=" * 70)
print("🏎️  F1 PULSE — Tire Strategy Optimizer")
print(f"    {YEAR} {GP} Grand Prix")
print("=" * 70)

# ============================================================================
# LOAD DATA
# ============================================================================
print("\n🔄 Loading race data...")
session = load_session(YEAR, GP, 'R')
print(f"   ✅ Loaded: {session.event['EventName']} — Race")
print(f"   Total laps: {get_total_race_laps(session)}")

# ============================================================================
# CHART 1: Strategy Timeline
# ============================================================================
print("\n📊 Chart 1: Tire Strategy Timeline")
plot_strategy_timeline(session, top_n=15, filename='04_strategy_timeline.png')

# ============================================================================
# ANALYSIS: Strategy Breakdown
# ============================================================================
print("\n📊 Strategy Breakdown by Driver:")

results = session.results.head(15)
drivers = list(results['Abbreviation'])

strategy_summary = []

for driver in drivers:
    laps = session.laps.pick_drivers(driver)
    if laps.empty:
        continue

    stints = get_stint_info(laps)
    strategy = ' → '.join([f"{row['Compound'][:3]}({row['StintLength']}L)"
                           for _, row in stints.iterrows()])

    result_row = results[results['Abbreviation'] == driver].iloc[0]
    grid_pos = int(result_row['GridPosition']) if pd.notna(result_row['GridPosition']) else 'N/A'
    finish_pos = int(result_row['Position']) if pd.notna(result_row['Position']) else 'DNF'

    pos_change = 'N/A'
    if isinstance(grid_pos, int) and isinstance(finish_pos, int):
        change = grid_pos - finish_pos
        pos_change = f"+{change}" if change > 0 else str(change)

    strategy_summary.append({
        'Driver': driver,
        'Grid': grid_pos,
        'Finish': finish_pos,
        'Change': pos_change,
        'Stops': len(stints) - 1,
        'Strategy': strategy,
    })

    print(f"   P{finish_pos:>2} {driver} (Grid P{grid_pos}, {pos_change:>3}): "
          f"{len(stints) - 1} stop — {strategy}")

# ============================================================================
# CHART 2: Pit Window Analysis
# ============================================================================
print("\n📊 Chart 2: Pit Window Analysis")
apply_f1_theme()

fig, ax = plt.subplots(figsize=(14, 8))
tire_colors = compound_colors()

for driver in drivers:
    laps = session.laps.pick_drivers(driver)
    if laps.empty:
        continue

    result_row = results[results['Abbreviation'] == driver].iloc[0]
    finish_pos = result_row['Position']

    # Find pit stop laps
    pit_laps = laps[laps['PitInTime'].notna()]

    for _, pit_lap in pit_laps.iterrows():
        pit_lap_num = pit_lap['LapNumber']
        compound_before = pit_lap['Compound']

        # Position before and after pit
        pre_pit = laps[laps['LapNumber'] == pit_lap_num - 1]
        post_pit = laps[laps['LapNumber'] == pit_lap_num + 2]  # +2 to avoid outlap

        if not pre_pit.empty and not post_pit.empty:
            pos_before = pre_pit.iloc[0]['Position']
            pos_after = post_pit.iloc[0]['Position']

            if pd.notna(pos_before) and pd.notna(pos_after):
                pos_change = pos_before - pos_after  # Positive = gained positions

                color = tire_colors.get(compound_before, '#999999')
                ax.scatter(pit_lap_num, pos_change, color=color,
                           s=80, alpha=0.7, edgecolors=COLORS['white'],
                           linewidths=0.5, zorder=3)

                ax.annotate(driver, (pit_lap_num, pos_change),
                            textcoords="offset points", xytext=(5, 5),
                            fontsize=7, color=COLORS['text_secondary'])

ax.axhline(y=0, color=COLORS['text_secondary'], linewidth=0.8, linestyle='--')
ax.set_xlabel('Pit Stop Lap')
ax.set_ylabel('Positions Gained/Lost')
ax.set_title(
    f"Pit Window Impact — {session.event['EventName']} {YEAR}",
    fontsize=14, fontweight='bold', color=COLORS['white']
)

# Legend for compounds
for compound in ['SOFT', 'MEDIUM', 'HARD']:
    ax.scatter([], [], color=tire_colors[compound], label=compound.capitalize(), s=60)
ax.legend(loc='upper right')

# Annotations
ax.text(0.02, 0.95, '↑ Gained positions after pit', transform=ax.transAxes,
        fontsize=9, color=COLORS['accent2'], verticalalignment='top')
ax.text(0.02, 0.90, '↓ Lost positions after pit', transform=ax.transAxes,
        fontsize=9, color=COLORS['accent'], verticalalignment='top')

save_chart(fig, '04_pit_window.png')

# ============================================================================
# CHART 3: Position Changes
# ============================================================================
print("\n📊 Chart 3: Position Changes Through Race")
plot_position_changes(session, top_n=15, filename='04_position_changes.png')

# ============================================================================
# NARRATIVE SUMMARY
# ============================================================================
print("\n" + "=" * 70)
print("📋 STRATEGY INSIGHTS")
print("=" * 70)

# Most common strategy
strat_df = pd.DataFrame(strategy_summary)
stop_counts = strat_df['Stops'].value_counts()
print(f"\n  📊 Pit Stop Distribution:")
for stops, count in stop_counts.items():
    print(f"     {stops}-stop: {count} drivers")

# Biggest position gainers
strat_df['ChangeNum'] = pd.to_numeric(strat_df['Change'], errors='coerce')
gainers = strat_df.dropna(subset=['ChangeNum']).nlargest(3, 'ChangeNum')
print(f"\n  🚀 Biggest Position Gainers:")
for _, row in gainers.iterrows():
    print(f"     {row['Driver']}: P{row['Grid']} → P{row['Finish']} ({row['Change']})")

print(f"\n✅ All strategy charts saved to: output/")
print("=" * 70)
