"""
F1 Pulse — Notebook 02: Qualifying Head-to-Head Battle
=======================================================
Story: "How do teammates compare in qualifying across the 2024 season?
        Who consistently extracts more from the car?"

Charts Generated:
  1. 02_quali_gaps_*.png        — Teammate qualifying gap per race
  2. 02_sector_advantage_*.png  — Sector-by-sector breakdown
  3. 02_consistency_radar.png   — Multi-team consistency comparison
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

from src.data_loader import load_session_light, get_event_schedule, enable_cache
from src.visualizations import apply_f1_theme, save_chart, COLORS
from src.utils import lap_time_to_seconds, format_gap
from src.feature_engineering import sector_gap_analysis

# ============================================================================
# CONFIGURATION
# ============================================================================
YEAR = 2024
TEAMMATE_PAIRS = [
    ('VER', 'PER', 'Red Bull Racing'),
    ('NOR', 'PIA', 'McLaren'),
    ('LEC', 'SAI', 'Ferrari'),
    ('HAM', 'RUS', 'Mercedes'),
]

print("=" * 70)
print("🏎️  F1 PULSE — Qualifying Head-to-Head Battle")
print(f"    {YEAR} Season Analysis")
print("=" * 70)

# ============================================================================
# LOAD DATA
# ============================================================================
print("\n🔄 Loading qualifying data for all races...")
enable_cache()
schedule = get_event_schedule(YEAR)

quali_data = {}
for _, event in schedule.iterrows():
    round_num = event['RoundNumber']
    event_name = event['EventName']

    try:
        session = load_session_light(YEAR, round_num, 'Q')
        quali_data[round_num] = {
            'session': session,
            'event_name': event_name,
        }
        print(f"   ✅ Loaded: R{round_num} {event_name}")
    except Exception as e:
        print(f"   ⚠️  Skipped: R{round_num} {event_name} ({e})")

print(f"\n   Loaded {len(quali_data)} qualifying sessions")

# ============================================================================
# ANALYSIS: Teammate Gaps
# ============================================================================
for d1, d2, team in TEAMMATE_PAIRS:
    print(f"\n{'─' * 50}")
    print(f"  ⚔️  {d1} vs {d2} ({team})")
    print(f"{'─' * 50}")

    gaps = []
    sector_gaps_all = {'Sector1': [], 'Sector2': [], 'Sector3': []}

    for round_num, data in quali_data.items():
        session = data['session']
        event_name = data['event_name']

        try:
            d1_laps = session.laps.pick_drivers(d1)
            d2_laps = session.laps.pick_drivers(d2)

            if d1_laps.empty or d2_laps.empty:
                continue

            d1_fastest = d1_laps.pick_fastest()
            d2_fastest = d2_laps.pick_fastest()

            if d1_fastest is None or d2_fastest is None:
                continue

            d1_time = lap_time_to_seconds(d1_fastest['LapTime'])
            d2_time = lap_time_to_seconds(d2_fastest['LapTime'])

            if np.isnan(d1_time) or np.isnan(d2_time):
                continue

            gap = d1_time - d2_time  # Negative = d1 faster

            gaps.append({
                'Round': round_num,
                'EventName': event_name,
                'Gap': gap,
                f'{d1}_Time': d1_time,
                f'{d2}_Time': d2_time,
            })

            # Sector gaps
            sector_gap = sector_gap_analysis(d1_fastest, d2_fastest)
            for i in range(1, 4):
                val = sector_gap.get(f'Sector{i}', np.nan)
                if not np.isnan(val):
                    sector_gaps_all[f'Sector{i}'].append({
                        'EventName': event_name,
                        'Gap': val,
                    })

        except Exception:
            continue

    if not gaps:
        print("   No data available for this pair.")
        continue

    gaps_df = pd.DataFrame(gaps)

    # Stats
    d1_wins = len(gaps_df[gaps_df['Gap'] < 0])
    d2_wins = len(gaps_df[gaps_df['Gap'] > 0])
    avg_gap = gaps_df['Gap'].mean()
    median_gap = gaps_df['Gap'].median()

    print(f"\n   📊 H2H Record: {d1} {d1_wins} — {d2_wins} {d2}")
    print(f"   📊 Average Gap: {format_gap(avg_gap)} ({'→ ' + d1 + ' faster' if avg_gap < 0 else '→ ' + d2 + ' faster'})")
    print(f"   📊 Median Gap:  {format_gap(median_gap)}")

    # ── Chart 1: Qualifying Gaps Bar Chart ──
    apply_f1_theme()
    fig, ax = plt.subplots(figsize=(16, 6))

    colors = [COLORS['accent2'] if g < 0 else COLORS['accent'] for g in gaps_df['Gap']]
    ax.bar(range(len(gaps_df)), gaps_df['Gap'], color=colors,
           edgecolor=COLORS['background'], linewidth=0.3)

    ax.set_xticks(range(len(gaps_df)))
    ax.set_xticklabels(
        [name[:3].upper() for name in gaps_df['EventName']],
        fontsize=7, rotation=45, ha='right'
    )
    ax.axhline(y=0, color=COLORS['text_secondary'], linewidth=0.8)
    ax.set_ylabel('Gap (seconds)')
    ax.set_title(
        f"Qualifying Gap — {d1} vs {d2} | {YEAR} Season (↓ = {d1} faster)",
        fontsize=14, fontweight='bold', color=COLORS['white']
    )

    # Add H2H record as annotation
    ax.text(0.02, 0.95, f"{d1}: {d1_wins} | {d2}: {d2_wins}",
            transform=ax.transAxes, fontsize=11, color=COLORS['white'],
            verticalalignment='top',
            bbox=dict(boxstyle='round,pad=0.3', facecolor=COLORS['card'], alpha=0.8))

    save_chart(fig, f'02_quali_gaps_{d1.lower()}_{d2.lower()}.png')

    # ── Chart 2: Sector Advantage ──
    apply_f1_theme()
    fig, axes = plt.subplots(1, 3, figsize=(16, 5))

    for idx, (sector_name, sector_data_list) in enumerate(sector_gaps_all.items()):
        if not sector_data_list:
            continue
        sec_df = pd.DataFrame(sector_data_list)

        colors = [COLORS['accent2'] if g < 0 else COLORS['accent'] for g in sec_df['Gap']]
        axes[idx].bar(range(len(sec_df)), sec_df['Gap'], color=colors,
                      edgecolor=COLORS['background'], linewidth=0.3)
        axes[idx].set_title(f'{sector_name}', fontsize=12, fontweight='bold', color=COLORS['white'])
        axes[idx].axhline(y=0, color=COLORS['text_secondary'], linewidth=0.5)
        axes[idx].set_ylabel('Gap (s)' if idx == 0 else '')
        axes[idx].tick_params(axis='x', labelbottom=False)

        # Avg sector advantage
        avg = sec_df['Gap'].mean()
        label = d1 if avg < 0 else d2
        axes[idx].text(0.5, 0.02, f"Avg: {format_gap(avg)} ({label})",
                       transform=axes[idx].transAxes, ha='center', fontsize=9,
                       color=COLORS['text_secondary'])

    fig.suptitle(
        f"Sector Advantage — {d1} vs {d2} | {YEAR}",
        fontsize=14, fontweight='bold', color=COLORS['white'], y=1.02
    )
    save_chart(fig, f'02_sector_advantage_{d1.lower()}_{d2.lower()}.png')

# ============================================================================
# CHART 3: Multi-Team Consistency Comparison
# ============================================================================
print(f"\n📊 Chart 3: Team-wide Qualifying Consistency")
apply_f1_theme()

fig, ax = plt.subplots(figsize=(12, 6))
bar_width = 0.35
x_positions = np.arange(len(TEAMMATE_PAIRS))

for pair_idx, (d1, d2, team) in enumerate(TEAMMATE_PAIRS):
    stdevs = {d1: [], d2: []}

    for round_num, data in quali_data.items():
        session = data['session']
        for driver in [d1, d2]:
            try:
                laps = session.laps.pick_drivers(driver)
                if not laps.empty:
                    fastest = laps.pick_fastest()
                    if fastest is not None and pd.notna(fastest['LapTime']):
                        stdevs[driver].append(lap_time_to_seconds(fastest['LapTime']))
            except Exception:
                continue

    d1_cv = np.std(stdevs[d1]) / np.mean(stdevs[d1]) * 100 if stdevs[d1] else 0
    d2_cv = np.std(stdevs[d2]) / np.mean(stdevs[d2]) * 100 if stdevs[d2] else 0

    ax.bar(pair_idx - bar_width / 2, d1_cv, bar_width,
           label=d1 if pair_idx == 0 else '', color=COLORS['accent'], alpha=0.8)
    ax.bar(pair_idx + bar_width / 2, d2_cv, bar_width,
           label=d2 if pair_idx == 0 else '', color=COLORS['accent2'], alpha=0.8)

    ax.text(pair_idx - bar_width / 2, d1_cv + 0.1, d1, ha='center',
            fontsize=8, color=COLORS['text'])
    ax.text(pair_idx + bar_width / 2, d2_cv + 0.1, d2, ha='center',
            fontsize=8, color=COLORS['text'])

ax.set_xticks(x_positions)
ax.set_xticklabels([team for _, _, team in TEAMMATE_PAIRS], fontsize=9)
ax.set_ylabel('Coefficient of Variation (%)')
ax.set_title(f"Qualifying Pace Variability by Team — {YEAR} (lower = more consistent)",
             fontsize=14, fontweight='bold', color=COLORS['white'])

save_chart(fig, '02_consistency_comparison.png')

print(f"\n✅ All qualifying charts saved to: output/")
print("=" * 70)
