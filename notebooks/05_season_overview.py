"""
F1 Pulse — Notebook 05: Season Overview & Standings Tracker
============================================================
Story: "How has the 2024 championship battle evolved? Which teams
        improved the most, and what were the defining moments?"

Charts Generated:
  1. 05_championship_battle.png  — Cumulative points progression
  2. 05_team_pace_ranking.png   — Team median pace ranking per race
  3. 05_points_heatmap.png      — Driver × Race points heatmap
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns

from src.data_loader import load_season_results, get_event_schedule, enable_cache
from src.visualizations import apply_f1_theme, save_chart, COLORS
from src.utils import points_system

# ============================================================================
# CONFIGURATION
# ============================================================================
YEAR = 2024
TOP_N_DRIVERS = 10
TOP_N_TEAMS = 5

print("=" * 70)
print("🏎️  F1 PULSE — Season Overview & Standings Tracker")
print(f"    {YEAR} Season")
print("=" * 70)

# ============================================================================
# LOAD DATA
# ============================================================================
print("\n🔄 Loading season results (this may take a while on first run)...")
enable_cache()
season_results = load_season_results(YEAR)
schedule = get_event_schedule(YEAR)

print(f"   ✅ Loaded {len(season_results['Round'].unique())} races")
print(f"   Total result entries: {len(season_results)}")

# ============================================================================
# DATA PREPARATION
# ============================================================================
# Get top drivers by total points
driver_points = season_results.groupby('Abbreviation')['Points'].sum().sort_values(ascending=False)
top_drivers = list(driver_points.head(TOP_N_DRIVERS).index)

# Get unique races in order
races = season_results[['Round', 'EventName']].drop_duplicates().sort_values('Round')
race_names = dict(zip(races['Round'], races['EventName']))

# ============================================================================
# CHART 1: Championship Battle (Cumulative Points)
# ============================================================================
print("\n📊 Chart 1: Championship Points Progression")
apply_f1_theme()

fig, ax = plt.subplots(figsize=(18, 8))

for driver in top_drivers:
    driver_data = season_results[season_results['Abbreviation'] == driver].sort_values('Round')
    cumulative_points = driver_data.groupby('Round')['Points'].sum().cumsum()

    # Fill missing rounds with previous value
    all_rounds = sorted(season_results['Round'].unique())
    cumulative_points = cumulative_points.reindex(all_rounds, method='ffill').fillna(0)

    # Try to get team color
    try:
        team_color_row = season_results[season_results['Abbreviation'] == driver].iloc[0]
        color = '#' + str(team_color_row.get('TeamColor', 'FFFFFF'))
        if len(color) < 4:
            color = COLORS['text_secondary']
    except Exception:
        color = COLORS['text_secondary']

    ax.plot(cumulative_points.index, cumulative_points.values,
            linewidth=2.5, alpha=0.9, label=driver, color=color, marker='o', markersize=3)

    # Label at end
    ax.text(cumulative_points.index[-1] + 0.3, cumulative_points.values[-1],
            f"{driver} ({int(cumulative_points.values[-1])})",
            fontsize=8, color=color, verticalalignment='center')

ax.set_xlabel('Round', fontsize=11)
ax.set_ylabel('Cumulative Points', fontsize=11)
ax.set_title(f"Championship Battle — {YEAR} Season",
             fontsize=16, fontweight='bold', color=COLORS['white'])

# Add race name labels on x-axis
round_nums = sorted(season_results['Round'].unique())
ax.set_xticks(round_nums)
ax.set_xticklabels([race_names.get(r, str(r))[:3].upper() for r in round_nums],
                    fontsize=7, rotation=45, ha='right')

ax.legend(loc='upper left', fontsize=8, ncol=2)
save_chart(fig, '05_championship_battle.png')

# ============================================================================
# CHART 2: Team Pace Ranking per Race
# ============================================================================
print("\n📊 Chart 2: Team Pace Ranking Evolution")
apply_f1_theme()

# Calculate team average finishing position per race
team_rankings = []
for round_num in sorted(season_results['Round'].unique()):
    round_data = season_results[season_results['Round'] == round_num]
    team_avg = round_data.groupby('TeamName')['Position'].mean().sort_values()

    for rank, (team, avg_pos) in enumerate(team_avg.items(), 1):
        team_rankings.append({
            'Round': round_num,
            'Team': team,
            'AvgPosition': avg_pos,
            'Rank': rank,
        })

team_rank_df = pd.DataFrame(team_rankings)

# Get top teams
top_teams_list = list(
    team_rank_df.groupby('Team')['Rank'].mean()
    .sort_values().head(TOP_N_TEAMS).index
)

fig, ax = plt.subplots(figsize=(18, 8))

team_color_map = {}
for team in top_teams_list:
    try:
        team_data = season_results[season_results['TeamName'] == team].iloc[0]
        team_color_map[team] = '#' + str(team_data.get('TeamColor', 'FFFFFF'))
    except Exception:
        team_color_map[team] = COLORS['text_secondary']

for team in top_teams_list:
    team_data = team_rank_df[team_rank_df['Team'] == team].sort_values('Round')
    color = team_color_map.get(team, COLORS['text_secondary'])

    ax.plot(team_data['Round'], team_data['Rank'],
            linewidth=2.5, alpha=0.9, label=team, color=color, marker='o', markersize=5)

ax.set_ylim(TOP_N_TEAMS + 0.5, 0.5)  # Invert: P1 on top
ax.set_xlabel('Round', fontsize=11)
ax.set_ylabel('Team Ranking (by avg finish position)', fontsize=11)
ax.set_title(f"Team Pace Ranking Evolution — {YEAR} Season",
             fontsize=16, fontweight='bold', color=COLORS['white'])

ax.set_xticks(round_nums)
ax.set_xticklabels([race_names.get(r, str(r))[:3].upper() for r in round_nums],
                    fontsize=7, rotation=45, ha='right')

ax.legend(loc='lower right', fontsize=9)
save_chart(fig, '05_team_pace_ranking.png')

# ============================================================================
# CHART 3: Points Heatmap
# ============================================================================
print("\n📊 Chart 3: Points Heatmap (Driver × Race)")
apply_f1_theme()

# Build pivot table
pivot_data = season_results[season_results['Abbreviation'].isin(top_drivers)].pivot_table(
    values='Points', index='Abbreviation', columns='Round', aggfunc='sum', fill_value=0
)

# Reorder by total points
pivot_data = pivot_data.reindex(top_drivers)

fig, ax = plt.subplots(figsize=(20, 8))

sns.heatmap(pivot_data, annot=True, fmt='.0f', cmap='YlOrRd',
            linewidths=0.5, linecolor=COLORS['background'],
            cbar_kws={'shrink': 0.6, 'label': 'Points'},
            ax=ax, annot_kws={'fontsize': 8})

ax.set_xticklabels([race_names.get(r, str(r))[:3].upper() for r in pivot_data.columns],
                    fontsize=8, rotation=45, ha='right')
ax.set_yticklabels(pivot_data.index, fontsize=10)
ax.set_xlabel('Race')
ax.set_ylabel('Driver')
ax.set_title(f"Points Scored per Race — Top {TOP_N_DRIVERS} Drivers | {YEAR} Season",
             fontsize=16, fontweight='bold', color=COLORS['white'])

save_chart(fig, '05_points_heatmap.png')

# ============================================================================
# NARRATIVE SUMMARY
# ============================================================================
print("\n" + "=" * 70)
print("📋 SEASON SUMMARY")
print("=" * 70)

print(f"\n  🏆 Final Drivers' Standings (Top {TOP_N_DRIVERS}):")
for rank, (driver, points) in enumerate(driver_points.head(TOP_N_DRIVERS).items(), 1):
    print(f"     {rank:>2}. {driver}: {int(points)} pts")

# Win count
win_data = season_results[season_results['Position'] == 1]
win_counts = win_data['Abbreviation'].value_counts()
print(f"\n  🥇 Win Count:")
for driver, wins in win_counts.items():
    print(f"     {driver}: {wins} wins")

# Podium count
podium_data = season_results[season_results['Position'] <= 3]
podium_counts = podium_data['Abbreviation'].value_counts().head(10)
print(f"\n  🏅 Podium Count (Top 10):")
for driver, podiums in podium_counts.items():
    print(f"     {driver}: {podiums} podiums")

# Constructor standings
constructor_points = season_results.groupby('TeamName')['Points'].sum().sort_values(ascending=False)
print(f"\n  🏗️  Constructor Standings:")
for rank, (team, points) in enumerate(constructor_points.items(), 1):
    print(f"     {rank:>2}. {team}: {int(points)} pts")

print(f"\n✅ All season overview charts saved to: output/")
print("=" * 70)
