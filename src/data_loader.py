import os
import sys
import time
import fastf1
import pandas as pd
import warnings
import logging

warnings.filterwarnings('ignore')
logging.basicConfig(level=logging.WARNING)

CACHE_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'cache')
_CACHE_ENABLED = False

def enable_cache():
    global _CACHE_ENABLED
    if not _CACHE_ENABLED:
        os.makedirs(CACHE_DIR, exist_ok=True)
        fastf1.Cache.enable_cache(CACHE_DIR)
        _CACHE_ENABLED = True

def _resolve_gp(year, gp):
    if isinstance(gp, (int, float)):
        return int(gp)
    if isinstance(gp, str) and gp.strip().isdigit():
        return int(gp)
    return gp

def _safe_load(year, gp, session_type, telemetry=True, laps=True, weather=True, retries=2):
    enable_cache()
    gp_resolved = _resolve_gp(year, gp)
    last_error = None

    for attempt in range(retries + 1):
        try:
            session = fastf1.get_session(year, gp_resolved, session_type)
            session.load(telemetry=telemetry, laps=laps, weather=weather)
            return session
        except Exception as e:
            last_error = e
            if attempt < retries:
                time.sleep(2)
            continue

    raise RuntimeError(f"Failed to load {year} {gp} {session_type} after {retries+1} attempts: {last_error}")

def load_session(year, gp, session_type='R'):
    return _safe_load(year, gp, session_type, telemetry=True, laps=True, weather=True)

def load_session_light(year, gp, session_type='R'):
    return _safe_load(year, gp, session_type, telemetry=False, laps=True, weather=False)

def load_session_results_only(year, gp, session_type='R'):
    return _safe_load(year, gp, session_type, telemetry=False, laps=False, weather=False)

def get_event_schedule(year):
    enable_cache()
    schedule = fastf1.get_event_schedule(year)
    if 'RoundNumber' not in schedule.columns:
        return schedule
    schedule = schedule[schedule['RoundNumber'] > 0]
    return schedule

def get_driver_laps(session, driver, clean=True):
    laps = session.laps.pick_drivers(driver)
    if clean:
        laps = laps.pick_quicklaps(threshold=1.07)
    return laps

def get_all_drivers(session):
    drivers = list(session.laps['Driver'].unique())
    return sorted(drivers)

def get_driver_info(session, driver):
    info = session.get_driver(driver)
    return {
        'Abbreviation': info['Abbreviation'],
        'FirstName': info['FirstName'],
        'LastName': info['LastName'],
        'FullName': info['FullName'],
        'TeamName': info['TeamName'],
        'TeamColor': info.get('TeamColor', 'FFFFFF'),
        'DriverNumber': info['DriverNumber'],
    }

def get_team_color(session, driver, fallback='e10600'):
    try:
        color = session.get_driver(driver).get('TeamColor', fallback)
        if pd.isna(color) or not color:
            return fallback
        return str(color)
    except Exception:
        return fallback

def get_total_race_laps(session):
    try:
        return int(session.laps['LapNumber'].max())
    except Exception:
        return 0

def get_driver_fastest_lap(session, driver):
    laps = session.laps.pick_drivers(driver)
    if laps.empty:
        return None
    return laps.pick_fastest()

def load_season_results(year):
    enable_cache()
    schedule = get_event_schedule(year)
    all_results = []

    for _, event in schedule.iterrows():
        try:
            session = _safe_load(year, event['RoundNumber'], 'R', telemetry=False, laps=False, weather=False, retries=1)
            results = session.results.copy()
            results['Round'] = event['RoundNumber']
            results['EventName'] = event['EventName']
            all_results.append(results)
        except Exception:
            continue

    if all_results:
        return pd.concat(all_results, ignore_index=True)
    return pd.DataFrame()

def get_head_to_head_data(year, driver1, driver2):
    enable_cache()
    schedule = get_event_schedule(year)
    comparisons = []

    for _, event in schedule.iterrows():
        round_num = event['RoundNumber']
        event_name = event['EventName']

        row = {
            'Round': round_num,
            'EventName': event_name,
        }

        try:
            quali = _safe_load(year, round_num, 'Q', telemetry=False, laps=True, weather=False, retries=1)

            d1_laps = quali.laps.pick_drivers(driver1)
            d2_laps = quali.laps.pick_drivers(driver2)

            d1_best = d1_laps.pick_fastest()
            d2_best = d2_laps.pick_fastest()

            if d1_best is not None and d2_best is not None:
                d1_time = d1_best['LapTime'].total_seconds()
                d2_time = d2_best['LapTime'].total_seconds()
                row[f'{driver1}_QualiTime'] = d1_time
                row[f'{driver2}_QualiTime'] = d2_time
                row['QualiGap'] = d1_time - d2_time

                for sector in ['Sector1Time', 'Sector2Time', 'Sector3Time']:
                    if pd.notna(d1_best[sector]) and pd.notna(d2_best[sector]):
                        row[f'{driver1}_{sector}'] = d1_best[sector].total_seconds()
                        row[f'{driver2}_{sector}'] = d2_best[sector].total_seconds()
        except Exception:
            pass

        try:
            race = _safe_load(year, round_num, 'R', telemetry=False, laps=False, weather=False, retries=1)

            results = race.results
            d1_result = results[results['Abbreviation'] == driver1]
            d2_result = results[results['Abbreviation'] == driver2]

            if not d1_result.empty:
                r = d1_result.iloc[0]
                row[f'{driver1}_RacePos'] = int(r['Position']) if pd.notna(r['Position']) else None
                row[f'{driver1}_Points'] = float(r['Points']) if pd.notna(r['Points']) else 0
                row[f'{driver1}_GridPos'] = int(r['GridPosition']) if pd.notna(r['GridPosition']) else None
                row[f'{driver1}_Status'] = r['Status']

            if not d2_result.empty:
                r = d2_result.iloc[0]
                row[f'{driver2}_RacePos'] = int(r['Position']) if pd.notna(r['Position']) else None
                row[f'{driver2}_Points'] = float(r['Points']) if pd.notna(r['Points']) else 0
                row[f'{driver2}_GridPos'] = int(r['GridPosition']) if pd.notna(r['GridPosition']) else None
                row[f'{driver2}_Status'] = r['Status']
        except Exception:
            pass

        comparisons.append(row)

    return pd.DataFrame(comparisons)
