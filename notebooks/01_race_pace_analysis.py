"""
F1 Pulse — Notebook 01: Race Pace & Tire Degradation Analysis
=============================================================
Story: "Which driver truly had the best race pace at the 2024 Bahrain GP,
        and how did tire degradation impact their strategy?"

Charts Generated:
  1. lap_evolution.png      — Lap time evolution (all drivers, colored by compound)
  2. tire_degradation.png   — Degradation rate per stint (top 3 drivers)
  3. compound_violin.png    — Lap time distribution by compound
  4. sector_heatmap.png     — Sector times heatmap (top 5 drivers)
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns

from src.data_loader import load_session
from src.feature_engineering import calculate_tire_degradation, driver_consistency_score
from src.visualizations import (
    apply_f1_theme, save_chart, COLORS,
    plot_lap_time_evolution, plot_tire_degradation, plot_compound_performance
)
from src.utils import lap_time_to_seconds, clean_laps, format_timedelta

# ============================================================================
# CONFIGURATION
# ============================================================================
YEAR = 2024
GP = 'Bahrain'
SESSION_TYPE = 'R'

print("=" * 70)
print("🏎️  F1 PULSE — Race Pace & Tire Degradation Analysis")
print(f"    {YEAR} {GP} Grand Prix — Race")
print("=" * 70)

# ============================================================================
# LOAD DATA
# ============================================================================
print("\n🔄 Loading session data...")
session = load_session(YEAR, GP, SESSION_TYPE)
print(f"   ✅ Loaded: {session.event['EventName']} {session.event.year}")
print(f"   Total laps in data: {len(session.laps)}")
print(f"   Drivers: {len(session.laps['Driver'].unique())}")

# ============================================================================
# ANALYSIS 1: Lap Time Evolution
# ============================================================================
print("\n📊 Chart 1: Lap Time Evolution")
plot_lap_time_evolution(session, top_n=10,
                        filename='01_lap_evolution.png')

# ============================================================================
# ANALYSIS 2: Tire Degradation
# ============================================================================
print("\n📊 Chart 2: Tire Degradation Analysis")

# Analyze top 3 finishers
top_drivers = list(session.results.head(3)['Abbreviation'])
print(f"   Analyzing top 3: {', '.join(top_drivers)}")

for driver in top_drivers:
    driver_laps = session.laps.pick_drivers(driver)
    deg = calculate_tire_degradation(driver_laps)

    if not deg.empty:
        print(f"\n   {driver} — Tire Degradation:")
        for _, row in deg.iterrows():
            print(f"     Stint {row['Stint']} ({row['Compound']}, "
                  f"L{row['StartLap']}-{row['EndLap']}): "
                  f"{row['DegradationRate']:.4f} sec/lap (R²={row['R2']:.3f})")

        plot_tire_degradation(deg, driver,
                              filename=f'01_tire_deg_{driver.lower()}.png')

# ============================================================================
# ANALYSIS 3: Compound Performance
# ============================================================================
print("\n📊 Chart 3: Compound Performance (Violin Plot)")
plot_compound_performance(session, top_n=10,
                          filename='01_compound_violin.png')

# ============================================================================
# ANALYSIS 4: Sector Heatmap
# ============================================================================
print("\n📊 Chart 4: Sector Times Heatmap (Top 5 Drivers)")
apply_f1_theme()

top5 = list(session.results.head(5)['Abbreviation'])

# Build sector time matrix
sector_data = []
for driver in top5:
    driver_laps = clean_laps(session.laps.pick_drivers(driver))
    if driver_laps.empty:
        continue

    for _, lap in driver_laps.iterrows():
        row = {'Driver': driver, 'Lap': int(lap['LapNumber'])}
        for i, sector in enumerate(['Sector1Time', 'Sector2Time', 'Sector3Time'], 1):
            if pd.notna(lap[sector]):
                row[f'S{i}'] = lap[sector].total_seconds()
        sector_data.append(row)

sector_df = pd.DataFrame(sector_data)

if not sector_df.empty:
    fig, axes = plt.subplots(1, 3, figsize=(20, 6))

    for idx, sector in enumerate(['S1', 'S2', 'S3']):
        pivot = sector_df.pivot_table(values=sector, index='Driver', columns='Lap', aggfunc='mean')
        pivot = pivot.reindex(top5)

        if not pivot.empty:
            sns.heatmap(pivot, ax=axes[idx], cmap='RdYlGn_r',
                        linewidths=0.1, linecolor=COLORS['background'],
                        cbar_kws={'shrink': 0.6, 'label': 'Time (s)'},
                        xticklabels=5)
            axes[idx].set_title(f'Sector {idx + 1}', fontsize=12,
                                fontweight='bold', color=COLORS['white'])
            axes[idx].set_xlabel('Lap')
            axes[idx].set_ylabel('Driver' if idx == 0 else '')

    fig.suptitle(f"Sector Times Heatmap — {session.event['EventName']} {session.event.year}",
                 fontsize=16, fontweight='bold', color=COLORS['white'], y=1.02)
    save_chart(fig, '01_sector_heatmap.png')

# ============================================================================
# NARRATIVE SUMMARY
# ============================================================================
print("\n" + "=" * 70)
print("📋 NARRATIVE SUMMARY")
print("=" * 70)

# Find fastest race lap
fastest = session.laps.pick_quicklaps().pick_fastest()
print(f"\n  🏆 Fastest Race Lap: {fastest['Driver']} — {format_timedelta(fastest['LapTime'])}")
print(f"     on Lap {int(fastest['LapNumber'])} ({fastest['Compound']})")

# Consistency rankings
print("\n  📊 Driver Consistency Rankings (lower = more consistent):")
consistency_data = []
for driver in list(session.results.head(10)['Abbreviation']):
    driver_laps = clean_laps(session.laps.pick_drivers(driver))
    if not driver_laps.empty:
        score = driver_consistency_score(driver_laps)
        consistency_data.append((driver, score['consistency_score'], score['num_laps']))

consistency_data.sort(key=lambda x: x[1])
for rank, (driver, score, n_laps) in enumerate(consistency_data, 1):
    print(f"     {rank}. {driver}: {score:.3f}% CV ({n_laps} clean laps)")

print(f"\n✅ All charts saved to: output/")
print("=" * 70)
