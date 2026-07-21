import pandas as pd
import numpy as np
from scipy import stats
from src.utils import lap_time_to_seconds, clean_laps, get_stint_info


def calculate_tire_degradation(laps: pd.DataFrame) -> pd.DataFrame:
    if laps.empty:
        return pd.DataFrame()
    clean = laps.dropna(subset=['LapTime', 'Compound']).copy()
    clean['LapTimeSeconds'] = clean['LapTime'].apply(lap_time_to_seconds)
    stints = get_stint_info(clean)
    results = []
    for stint_idx, stint in stints.iterrows():
        stint_laps = clean[
            (clean['LapNumber'] >= stint['StartLap']) &
            (clean['LapNumber'] <= stint['EndLap']) &
            (clean['Compound'] == stint['Compound'])
        ].copy()
        if len(stint_laps) < 3:
            continue
        stint_laps = stint_laps.iloc[1:]
        if len(stint_laps) < 3:
            continue
        x = stint_laps['LapNumber'].values
        y = stint_laps['LapTimeSeconds'].values
        mean_time = np.mean(y)
        std_time = np.std(y)
        mask = np.abs(y - mean_time) < 2 * std_time
        x = x[mask]
        y = y[mask]
        if len(x) < 3:
            continue
        try:
            slope, intercept, r_value, p_value, std_err = stats.linregress(x, y)
            results.append({
                'Stint': stint_idx + 1,
                'Compound': stint['Compound'],
                'StartLap': stint['StartLap'],
                'EndLap': stint['EndLap'],
                'DegradationRate': round(slope, 4),
                'StintLength': stint['StintLength'],
                'AvgLapTime': round(np.mean(y), 3),
                'R2': round(r_value ** 2, 4),
            })
        except Exception:
            continue
    return pd.DataFrame(results)


def driver_consistency_score(laps: pd.DataFrame) -> dict:
    clean = laps.dropna(subset=['LapTime']).copy()
    clean['LapTimeSeconds'] = clean['LapTime'].apply(lap_time_to_seconds)
    if clean.empty:
        return {'consistency_score': np.nan, 'std_dev': np.nan, 'mean': np.nan, 'median': np.nan, 'num_laps': 0}
    times = clean['LapTimeSeconds'].values
    mean_time = np.mean(times)
    std_time = np.std(times)
    return {
        'consistency_score': round((std_time / mean_time) * 100, 4),
        'std_dev': round(std_time, 4),
        'mean': round(mean_time, 3),
        'median': round(np.median(times), 3),
        'num_laps': len(times),
    }


def sector_gap_analysis(driver1_lap, driver2_lap) -> dict:
    gaps = {}
    total_gap = 0
    for i, sector in enumerate(['Sector1Time', 'Sector2Time', 'Sector3Time'], 1):
        d1_time = driver1_lap[sector]
        d2_time = driver2_lap[sector]
        if pd.notna(d1_time) and pd.notna(d2_time):
            d1_sec = d1_time.total_seconds()
            d2_sec = d2_time.total_seconds()
            gap = d1_sec - d2_sec
            gaps[f'Sector{i}'] = round(gap, 4)
            total_gap += gap
        else:
            gaps[f'Sector{i}'] = np.nan
    gaps['Total'] = round(total_gap, 4)
    return gaps


def normalize_lap_times(laps: pd.DataFrame, reference: str = 'leader') -> pd.DataFrame:
    result = laps.copy()
    result['LapTimeSeconds'] = result['LapTime'].apply(lap_time_to_seconds)
    if reference == 'leader':
        ref_time = result['LapTimeSeconds'].min()
    elif reference == 'median':
        ref_time = result['LapTimeSeconds'].median()
    else:
        ref_time = result['LapTimeSeconds'].min()
    result['NormalizedTime'] = ((result['LapTimeSeconds'] - ref_time) / ref_time) * 100
    return result


def driver_rating_components(session_race, session_quali, driver: str) -> dict:
    rating = {}
    try:
        quali_results = session_quali.results
        driver_quali = quali_results[quali_results['Abbreviation'] == driver]
        if not driver_quali.empty:
            quali_pos = int(driver_quali.iloc[0]['Position'])
            total_drivers = len(quali_results)
            rating['Qualifying'] = round(((total_drivers - quali_pos) / (total_drivers - 1)) * 100, 1)
        else:
            rating['Qualifying'] = 50
    except Exception:
        rating['Qualifying'] = 50

    try:
        driver_laps = clean_laps(session_race.laps.pick_drivers(driver))
        all_clean_laps = clean_laps(session_race.laps)
        if not driver_laps.empty and not all_clean_laps.empty:
            driver_median = driver_laps['LapTime'].apply(lap_time_to_seconds).median()
            field_median = all_clean_laps['LapTime'].apply(lap_time_to_seconds).median()
            field_fastest = all_clean_laps['LapTime'].apply(lap_time_to_seconds).min()
            field_spread = field_median - field_fastest
            if field_spread > 0:
                pace_score = max(0, min(100, ((field_median - driver_median) / field_spread) * 50 + 50))
            else:
                pace_score = 50
            rating['Race Pace'] = round(pace_score, 1)
        else:
            rating['Race Pace'] = 50
    except Exception:
        rating['Race Pace'] = 50

    try:
        if not driver_laps.empty:
            consistency = driver_consistency_score(driver_laps)
            cv = consistency['consistency_score']
            score = max(0, min(100, (3.0 - cv) / 2.5 * 100))
            rating['Consistency'] = round(score, 1)
        else:
            rating['Consistency'] = 50
    except Exception:
        rating['Consistency'] = 50

    try:
        if not driver_laps.empty:
            deg = calculate_tire_degradation(session_race.laps.pick_drivers(driver))
            if not deg.empty:
                avg_deg = deg['DegradationRate'].mean()
                score = max(0, min(100, (0.15 - avg_deg) / 0.13 * 100))
                rating['Tire Mgmt'] = round(score, 1)
            else:
                rating['Tire Mgmt'] = 50
        else:
            rating['Tire Mgmt'] = 50
    except Exception:
        rating['Tire Mgmt'] = 50

    driver_result = None
    try:
        race_results = session_race.results
        driver_result = race_results[race_results['Abbreviation'] == driver]
        if not driver_result.empty:
            grid = int(driver_result.iloc[0]['GridPosition'])
            finish = int(driver_result.iloc[0]['Position']) if pd.notna(driver_result.iloc[0]['Position']) else grid
            positions_gained = grid - finish
            score = max(0, min(100, (positions_gained + 10) / 20 * 100))
            rating['Racecraft'] = round(score, 1)
        else:
            rating['Racecraft'] = 50
    except Exception:
        rating['Racecraft'] = 50

    try:
        driver_all_laps = session_race.laps.pick_drivers(driver)
        lap1 = driver_all_laps[driver_all_laps['LapNumber'] == 1]
        if not lap1.empty and driver_result is not None and not driver_result.empty:
            grid = int(driver_result.iloc[0]['GridPosition'])
            lap1_pos = int(lap1.iloc[0]['Position'])
            start_gain = grid - lap1_pos
            score = max(0, min(100, (start_gain + 5) / 10 * 100))
            rating['Starts'] = round(score, 1)
        else:
            rating['Starts'] = 50
    except Exception:
        rating['Starts'] = 50

    return rating


def calculate_race_pace_comparison(session, driver1: str, driver2: str) -> dict:
    d1_laps = clean_laps(session.laps.pick_drivers(driver1))
    d2_laps = clean_laps(session.laps.pick_drivers(driver2))
    d1_times = d1_laps['LapTime'].apply(lap_time_to_seconds)
    d2_times = d2_laps['LapTime'].apply(lap_time_to_seconds)
    result = {
        f'{driver1}_mean': round(d1_times.mean(), 3) if not d1_times.empty else np.nan,
        f'{driver1}_median': round(d1_times.median(), 3) if not d1_times.empty else np.nan,
        f'{driver2}_mean': round(d2_times.mean(), 3) if not d2_times.empty else np.nan,
        f'{driver2}_median': round(d2_times.median(), 3) if not d2_times.empty else np.nan,
    }
    if not d1_times.empty and not d2_times.empty:
        result['gap_mean'] = round(result[f'{driver1}_mean'] - result[f'{driver2}_mean'], 3)
        result['gap_median'] = round(result[f'{driver1}_median'] - result[f'{driver2}_median'], 3)
    else:
        result['gap_mean'] = np.nan
        result['gap_median'] = np.nan
    return result


def calculate_overtaking_moves(session, driver: str) -> int:
    """Estimate overtaking moves by counting position changes between consecutive laps."""
    try:
        laps = session.laps.pick_drivers(driver).copy()
        laps = laps.dropna(subset=['Position'])
        laps = laps.sort_values('LapNumber')
        positions = laps['Position'].values
        overtakes = 0
        for i in range(1, len(positions)):
            diff = positions[i-1] - positions[i]
            if diff > 0:
                overtakes += int(diff)
        return overtakes
    except Exception:
        return 0


def calculate_pit_stop_performance(session, driver: str) -> dict:
    """Analyze pit stop performance for a driver."""
    try:
        laps = session.laps.pick_drivers(driver).copy()
        pit_laps = laps[laps['PitInTime'].notna()].copy()
        results = []
        for _, lap in pit_laps.iterrows():
            pit_out_lap = laps[laps['PitOutTime'].notna() & (laps['LapNumber'] > lap['LapNumber'])]
            if not pit_out_lap.empty:
                pit_duration = pit_out_lap.iloc[0]['PitOutTime'] - lap['PitInTime']
                results.append({
                    'LapIn': int(lap['LapNumber']),
                    'CompoundBefore': lap['Compound'],
                    'PitDuration': round(pit_duration.total_seconds(), 1),
                })
        return {
            'pit_stops': results,
            'total_pit_time': round(sum(r['PitDuration'] for r in results), 1),
            'num_pit_stops': len(results),
        }
    except Exception:
        return {'pit_stops': [], 'total_pit_time': 0, 'num_pit_stops': 0}
