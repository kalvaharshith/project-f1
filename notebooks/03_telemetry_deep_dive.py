"""
F1 Pulse — Notebook 03: Telemetry Deep Dive
============================================
Story: "At a telemetry level, what separates VER from NOR at the
        2024 Bahrain GP? Where does each driver gain their time?"

Charts Generated:
  1. 03_speed_trace.png       — Dual-driver speed vs distance overlay
  2. 03_throttle_brake.png    — Throttle/Brake/Gear comparison subplots
  3. 03_track_speed_ver.png   — Track map colored by speed (VER)
  4. 03_gear_distribution.png — Gear usage distribution per driver
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib as mpl

from src.data_loader import load_session
from src.visualizations import (
    apply_f1_theme, save_chart, COLORS,
    plot_speed_trace_comparison, plot_track_speed_map
)
from src.utils import lap_time_to_seconds, format_timedelta

# ============================================================================
# CONFIGURATION
# ============================================================================
YEAR = 2024
GP = 'Bahrain'
DRIVER1 = 'VER'
DRIVER2 = 'NOR'

print("=" * 70)
print("🏎️  F1 PULSE — Telemetry Deep Dive")
print(f"    {YEAR} {GP} Grand Prix — {DRIVER1} vs {DRIVER2}")
print("=" * 70)

# ============================================================================
# LOAD DATA
# ============================================================================
print("\n🔄 Loading session data with telemetry...")
session = load_session(YEAR, GP, 'Q')  # Qualifying for clean fastest laps
print(f"   ✅ Loaded: {session.event['EventName']} — Qualifying")

# Get fastest laps
d1_lap = session.laps.pick_drivers(DRIVER1).pick_fastest()
d2_lap = session.laps.pick_drivers(DRIVER2).pick_fastest()

print(f"\n   {DRIVER1} Fastest: {format_timedelta(d1_lap['LapTime'])}")
print(f"   {DRIVER2} Fastest: {format_timedelta(d2_lap['LapTime'])}")

gap = lap_time_to_seconds(d1_lap['LapTime']) - lap_time_to_seconds(d2_lap['LapTime'])
faster = DRIVER1 if gap < 0 else DRIVER2
print(f"   Gap: {abs(gap):.3f}s ({faster} faster)")

# Get telemetry
d1_tel = d1_lap.get_telemetry().add_distance()
d2_tel = d2_lap.get_telemetry().add_distance()

# ============================================================================
# CHART 1: Speed Trace Overlay
# ============================================================================
print("\n📊 Chart 1: Speed Trace Comparison")
plot_speed_trace_comparison(session, DRIVER1, DRIVER2,
                             filename='03_speed_trace.png')

# ============================================================================
# CHART 2: Throttle/Brake/Gear Comparison (Enhanced)
# ============================================================================
print("\n📊 Chart 2: Throttle, Brake & Gear Traces")
apply_f1_theme()

try:
    d1_color = '#' + session.get_driver(DRIVER1)['TeamColor']
    d2_color = '#' + session.get_driver(DRIVER2)['TeamColor']
except Exception:
    d1_color = COLORS['accent']
    d2_color = COLORS['accent2']

fig, axes = plt.subplots(4, 1, figsize=(18, 14), height_ratios=[3, 1.5, 1, 1.5])
fig.subplots_adjust(hspace=0.12)

# Speed
axes[0].plot(d1_tel['Distance'], d1_tel['Speed'], color=d1_color,
             linewidth=1.5, alpha=0.9, label=DRIVER1)
axes[0].plot(d2_tel['Distance'], d2_tel['Speed'], color=d2_color,
             linewidth=1.5, alpha=0.9, label=DRIVER2)
axes[0].set_ylabel('Speed (km/h)', fontsize=10)
axes[0].legend(loc='lower right', fontsize=11)
axes[0].set_title(
    f"Telemetry Comparison — {DRIVER1} vs {DRIVER2} | {session.event['EventName']} Qualifying",
    fontsize=16, fontweight='bold', color=COLORS['white']
)

# Throttle
axes[1].plot(d1_tel['Distance'], d1_tel['Throttle'], color=d1_color, linewidth=1, alpha=0.8)
axes[1].plot(d2_tel['Distance'], d2_tel['Throttle'], color=d2_color, linewidth=1, alpha=0.8)
axes[1].set_ylabel('Throttle %', fontsize=10)
axes[1].set_ylim(-5, 105)

# Brake
axes[2].plot(d1_tel['Distance'], d1_tel['Brake'].astype(int) * 100,
             color=d1_color, linewidth=1, alpha=0.8)
axes[2].plot(d2_tel['Distance'], d2_tel['Brake'].astype(int) * 100,
             color=d2_color, linewidth=1, alpha=0.8)
axes[2].set_ylabel('Brake', fontsize=10)
axes[2].set_ylim(-5, 105)

# Gear
axes[3].plot(d1_tel['Distance'], d1_tel['nGear'], color=d1_color,
             linewidth=1, alpha=0.8, label=DRIVER1)
axes[3].plot(d2_tel['Distance'], d2_tel['nGear'], color=d2_color,
             linewidth=1, alpha=0.8, label=DRIVER2)
axes[3].set_ylabel('Gear', fontsize=10)
axes[3].set_xlabel('Distance (m)', fontsize=10)
axes[3].set_yticks(range(1, 9))

save_chart(fig, '03_throttle_brake_gear.png')

# ============================================================================
# CHART 3: Track Speed Map
# ============================================================================
print("\n📊 Chart 3: Track Speed Map")
plot_track_speed_map(session, DRIVER1, filename='03_track_speed_ver.png')
plot_track_speed_map(session, DRIVER2, filename='03_track_speed_nor.png')

# ============================================================================
# CHART 4: Gear Usage Distribution
# ============================================================================
print("\n📊 Chart 4: Gear Usage Distribution")
apply_f1_theme()

fig, axes = plt.subplots(1, 2, figsize=(14, 6))

for idx, (driver, tel, color) in enumerate([(DRIVER1, d1_tel, d1_color),
                                             (DRIVER2, d2_tel, d2_color)]):
    gear_counts = tel['nGear'].value_counts().sort_index()
    gear_pct = (gear_counts / len(tel)) * 100

    bars = axes[idx].bar(gear_pct.index, gear_pct.values, color=color,
                         edgecolor=COLORS['background'], linewidth=0.5, alpha=0.85)

    # Value labels
    for bar, pct in zip(bars, gear_pct.values):
        axes[idx].text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.5,
                       f'{pct:.1f}%', ha='center', va='bottom',
                       fontsize=8, color=COLORS['text'])

    axes[idx].set_xlabel('Gear')
    axes[idx].set_ylabel('% of Lap' if idx == 0 else '')
    axes[idx].set_title(driver, fontsize=14, fontweight='bold', color=COLORS['white'])
    axes[idx].set_xticks(range(1, 9))

fig.suptitle(f"Gear Usage — {DRIVER1} vs {DRIVER2} | {session.event['EventName']} Qualifying",
             fontsize=16, fontweight='bold', color=COLORS['white'], y=1.02)

save_chart(fig, '03_gear_distribution.png')

# ============================================================================
# NARRATIVE SUMMARY
# ============================================================================
print("\n" + "=" * 70)
print("📋 TELEMETRY INSIGHTS")
print("=" * 70)

# Top speed comparison
d1_top_speed = d1_tel['Speed'].max()
d2_top_speed = d2_tel['Speed'].max()
print(f"\n  🏎️  Top Speed:")
print(f"     {DRIVER1}: {d1_top_speed:.0f} km/h")
print(f"     {DRIVER2}: {d2_top_speed:.0f} km/h")

# Average speed
d1_avg_speed = d1_tel['Speed'].mean()
d2_avg_speed = d2_tel['Speed'].mean()
print(f"\n  📊 Average Speed:")
print(f"     {DRIVER1}: {d1_avg_speed:.1f} km/h")
print(f"     {DRIVER2}: {d2_avg_speed:.1f} km/h")

# Full throttle percentage
d1_full_throttle = (d1_tel['Throttle'] >= 95).mean() * 100
d2_full_throttle = (d2_tel['Throttle'] >= 95).mean() * 100
print(f"\n  🟢 Full Throttle %:")
print(f"     {DRIVER1}: {d1_full_throttle:.1f}%")
print(f"     {DRIVER2}: {d2_full_throttle:.1f}%")

# Braking zones
d1_braking = (d1_tel['Brake'] > 0).mean() * 100
d2_braking = (d2_tel['Brake'] > 0).mean() * 100
print(f"\n  🔴 Time on Brakes:")
print(f"     {DRIVER1}: {d1_braking:.1f}%")
print(f"     {DRIVER2}: {d2_braking:.1f}%")

print(f"\n✅ All telemetry charts saved to: output/")
print("=" * 70)
