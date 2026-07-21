"""
F1 Pulse — Telemetry Report Generator
Produces comprehensive, realistic F1-style telemetry analysis reports
matching the detail level seen in official F1 broadcasts and pit wall systems.
"""

import pandas as pd
import numpy as np
from datetime import datetime
from src.utils import (
    lap_time_to_seconds, format_timedelta, calculate_telemetry_statistics,
    get_weather_summary, clean_laps, format_gap
)
from src.data_loader import get_team_color, get_total_race_laps, get_driver_fastest_lap


def generate_telemetry_report(session, driver1: str, driver2: str = None) -> dict:
    """
    Generate a comprehensive telemetry report for one or two drivers.
    Returns a structured dict matching real F1 telemetry report formats.
    """
    report = {
        'session_info': _get_session_info(session),
        'weather': get_weather_summary(session),
        'track_info': _get_track_info(session),
    }

    drivers_to_analyze = [driver1]
    if driver2:
        drivers_to_analyze.append(driver2)

    report['drivers'] = {}
    for drv in drivers_to_analyze:
        report['drivers'][drv] = _analyze_driver_telemetry(session, drv)

    if driver2:
        report['comparison'] = _compare_drivers_telemetry(
            session, driver1, driver2,
            report['drivers'][driver1],
            report['drivers'][driver2]
        )

    report['key_moments'] = _identify_key_moments(session, driver1, driver2)
    report['summary'] = _generate_summary(report)

    return report


def _get_session_info(session) -> dict:
    info = {
        'event': session.event['EventName'],
        'year': session.event.year,
        'session_type': session.session_name,
        'date': str(session.event['EventDate'].date()) if hasattr(session.event['EventDate'], 'date') else str(session.event['EventDate']),
        'country': session.event.get('Country', ''),
        'location': session.event.get('Location', ''),
        'total_laps': get_total_race_laps(session),
    }
    try:
        circuit = session.get_circuit_info()
        info['circuit_length_km'] = round(circuit['Length'], 3) if 'Length' in circuit else 0
        info['number_of_corners'] = int(circuit['Corners']) if 'Corners' in circuit else 0
    except Exception:
        info['circuit_length_km'] = 0
        info['number_of_corners'] = 0
    return info


def _get_track_info(session) -> dict:
    info = {}
    try:
        circuit = session.get_circuit_info()
        info['name'] = circuit.get('Name', session.event['EventName'])
        info['length_km'] = round(circuit.get('Length', 0), 3)
        info['corners'] = int(circuit.get('Corners', 0))
        info['drs_zones'] = int(circuit.get('DRSZoneCount', 0))
    except Exception:
        info['name'] = session.event['EventName']
        info['length_km'] = 0
        info['corners'] = 0
        info['drs_zones'] = 0
    return info


def _analyze_driver_telemetry(session, driver: str) -> dict:
    """Deep telemetry analysis for a single driver."""
    analysis = {
        'driver_code': driver,
        'fastest_lap': None,
        'telemetry_stats': {},
        'speed_analysis': {},
        'throttle_brake_analysis': {},
        'sector_analysis': {},
        'gear_analysis': {},
        'drs_analysis': {},
        'consistency': {},
    }

    try:
        info = session.get_driver(driver)
        analysis['full_name'] = info.get('FullName', driver)
        analysis['team'] = info.get('TeamName', 'Unknown')
        analysis['number'] = int(info.get('DriverNumber', 0))
        analysis['team_color'] = get_team_color(session, driver)
    except Exception:
        analysis['full_name'] = driver
        analysis['team'] = 'Unknown'
        analysis['number'] = 0
        analysis['team_color'] = 'e10600'

    fastest = get_driver_fastest_lap(session, driver)
    if fastest is not None:
        try:
            analysis['fastest_lap'] = {
                'time': format_timedelta(fastest['LapTime']),
                'time_seconds': round(lap_time_to_seconds(fastest['LapTime']), 3),
                'lap_number': int(fastest['LapNumber']),
                'compound': fastest.get('Compound', 'UNKNOWN'),
                'stint': int(fastest.get('Stint', 0)),
                'speed_trap': float(fastest.get('SpeedFL', 0)) if 'SpeedFL' in fastest else 0,
                'sector1': format_timedelta(fastest.get('Sector1Time')),
                'sector2': format_timedelta(fastest.get('Sector2Time')),
                'sector3': format_timedelta(fastest.get('Sector3Time')),
            }
        except Exception:
            pass

        try:
            tel = fastest.get_telemetry()
            if tel is not None and not tel.empty:
                tel_with_dist = tel.add_distance()
                analysis['telemetry_stats'] = calculate_telemetry_statistics(tel_with_dist)
                analysis['speed_analysis'] = _analyze_speed(tel_with_dist)
                analysis['throttle_brake_analysis'] = _analyze_throttle_brake(tel_with_dist)
                analysis['gear_analysis'] = _analyze_gears(tel_with_dist)
                analysis['drs_analysis'] = _analyze_drs(tel_with_dist)
                analysis['sector_analysis'] = _analyze_sectors(fastest, tel_with_dist)
        except Exception:
            pass

    try:
        driver_laps = session.laps.pick_drivers(driver)
        if not driver_laps.empty:
            clean = clean_laps(driver_laps)
            if not clean.empty:
                times = clean['LapTime'].apply(lap_time_to_seconds)
                analysis['consistency'] = {
                    'mean': round(times.mean(), 3),
                    'median': round(times.median(), 3),
                    'std': round(times.std(), 3),
                    'min': round(times.min(), 3),
                    'max': round(times.max(), 3),
                    'range': round(times.max() - times.min(), 3),
                    'total_laps': len(times),
                    'clean_laps': len(clean),
                }
    except Exception:
        pass

    try:
        laps = session.laps.pick_drivers(driver)
        if not laps.empty:
            analysis['stints'] = _analyze_stints(laps)
    except Exception:
        pass

    return analysis


def _analyze_speed(tel: pd.DataFrame) -> dict:
    if tel.empty:
        return {}
    speed = tel['Speed']
    return {
        'top_speed': round(float(speed.max()), 1),
        'avg_speed': round(float(speed.mean()), 1),
        'min_speed': round(float(speed.min()), 1),
        'median_speed': round(float(speed.median()), 1),
        'speed_std': round(float(speed.std()), 1),
        'top_speed_location': float(tel.loc[speed.idxmax(), 'Distance']) if 'Distance' in tel else 0,
    }


def _analyze_throttle_brake(tel: pd.DataFrame) -> dict:
    if tel.empty:
        return {}
    throttle = tel['Throttle']
    brake = tel['Brake']
    return {
        'full_throttle_pct': round(float((throttle >= 95).mean() * 100), 1),
        'no_throttle_pct': round(float((throttle < 5).mean() * 100), 1),
        'avg_throttle': round(float(throttle.mean()), 1),
        'braking_pct': round(float((brake > 0).mean() * 100), 1),
        'braking_zones': _count_braking_zones(tel),
        'time_on_brakes_sec': round(float((brake > 0).sum() * 0.04), 2),
    }


def _count_braking_zones(tel: pd.DataFrame) -> int:
    if 'Brake' not in tel.columns:
        return 0
    brakes = tel['Brake'].values > 0
    transitions = np.diff(brakes.astype(int))
    return int(np.sum(transitions == 1))


def _analyze_gears(tel: pd.DataFrame) -> dict:
    if tel.empty or 'nGear' not in tel.columns:
        return {}
    gears = tel['nGear']
    gear_counts = gears.value_counts().sort_index()
    total = len(gears)
    return {
        'avg_gear': round(float(gears.mean()), 1),
        'max_gear': int(gears.max()),
        'min_gear': int(gears.min()),
        'gear_distribution': {int(k): {'count': int(v), 'pct': round(float(v / total * 100), 1)} for k, v in gear_counts.items()},
        'time_in_highest_gear_pct': round(float((gears == gears.max()).mean() * 100), 1),
    }


def _analyze_drs(tel: pd.DataFrame) -> dict:
    if tel.empty or 'DRS' not in tel.columns:
        return {}
    drs = tel['DRS'].values
    active = drs > 0
    return {
        'drs_active_pct': round(float(active.mean() * 100), 1),
        'drs_active_distance': round(float(active.sum() * (tel['Distance'].diff().mean() if len(tel) > 1 else 0)), 1),
        'drs_activations': int(np.sum(np.diff(active.astype(int)) == 1)),
        'avg_speed_with_drs': round(float(tel.loc[active, 'Speed'].mean()), 1) if active.any() else 0,
        'avg_speed_without_drs': round(float(tel.loc[~active, 'Speed'].mean()), 1) if (~active).any() else 0,
    }


def _analyze_sectors(lap, tel: pd.DataFrame) -> dict:
    sectors = {}
    for i, s in enumerate(['Sector1Time', 'Sector2Time', 'Sector3Time'], 1):
        if s in lap and pd.notna(lap[s]):
            sectors[f'sector{i}_time'] = format_timedelta(lap[s])
            sectors[f'sector{i}_seconds'] = round(lap[s].total_seconds(), 3)

    if not tel.empty and 'Distance' in tel and len(tel) > 2:
        dist = tel['Distance'].values
        total_dist = dist[-1]
        sector_boundaries = [0, total_dist / 3, 2 * total_dist / 3, total_dist]

        for i in range(3):
            mask = (dist >= sector_boundaries[i]) & (dist < sector_boundaries[i + 1])
            s_tel = tel[mask]
            if not s_tel.empty:
                sectors[f'sector{i+1}_avg_speed'] = round(float(s_tel['Speed'].mean()), 1)
                sectors[f'sector{i+1}_top_speed'] = round(float(s_tel['Speed'].max()), 1)

    return sectors


def _analyze_stints(laps: pd.DataFrame) -> list:
    stints = []
    current_compound = None
    stint_start = None
    stint_laps = []

    for _, lap in laps.iterrows():
        compound = lap.get('Compound', 'UNKNOWN')
        if compound != current_compound:
            if current_compound is not None and stint_laps:
                stints.append(_summarize_stint(stint_laps, current_compound))
            current_compound = compound
            stint_start = lap['LapNumber']
            stint_laps = []

        stint_laps.append(lap)

    if current_compound is not None and stint_laps:
        stints.append(_summarize_stint(stint_laps, current_compound))

    return stints


def _summarize_stint(laps_list, compound: str) -> dict:
    df = pd.DataFrame(laps_list)
    times = df['LapTime'].dropna().apply(lap_time_to_seconds)
    stint = {
        'compound': compound,
        'start_lap': int(laps_list[0]['LapNumber']),
        'end_lap': int(laps_list[-1]['LapNumber']),
        'length': int(laps_list[-1]['LapNumber'] - laps_list[0]['LapNumber'] + 1),
        'avg_time': round(float(times.mean()), 3) if not times.empty else 0,
        'best_time': round(float(times.min()), 3) if not times.empty else 0,
        'degradation': 0.0,
    }
    if len(times) >= 3:
        try:
            from scipy import stats
            x = np.arange(len(times))
            y = times.values
            slope, _, _, _, _ = stats.linregress(x, y)
            stint['degradation'] = round(float(slope), 4)
        except Exception:
            pass
    return stint


def _compare_drivers_telemetry(session, d1: str, d2: str, a1: dict, a2: dict) -> dict:
    """Compare telemetry between two drivers."""
    comparison = {
        'drivers': [d1, d2],
        'fastest_lap_gap': None,
        'top_speed_gap': None,
        'sector_comparison': {},
        'driving_style_differences': [],
    }

    fl1 = a1.get('fastest_lap', {})
    fl2 = a2.get('fastest_lap', {})

    if fl1 and fl2 and 'time_seconds' in fl1 and 'time_seconds' in fl2:
        gap = fl1['time_seconds'] - fl2['time_seconds']
        comparison['fastest_lap_gap'] = {
            'gap_seconds': round(gap, 3),
            'gap_formatted': format_gap(gap),
            'faster_driver': d1 if gap < 0 else d2,
        }

    ts1 = a1.get('speed_analysis', {}).get('top_speed', 0)
    ts2 = a2.get('speed_analysis', {}).get('top_speed', 0)
    if ts1 and ts2:
        comparison['top_speed_gap'] = {
            'difference': round(ts1 - ts2, 1),
            'faster_driver': d1 if ts1 > ts2 else d2,
        }

    s1 = a1.get('sector_analysis', {})
    s2 = a2.get('sector_analysis', {})
    for i in range(1, 4):
        key = f'sector{i}_seconds'
        if key in s1 and key in s2:
            gap = s1[key] - s2[key]
            comparison['sector_comparison'][f'sector{i}'] = {
                f'{d1}': s1[key],
                f'{d2}': s2[key],
                'gap': round(gap, 3),
                'advantage': d1 if gap < 0 else d2,
            }

    tb1 = a1.get('throttle_brake_analysis', {})
    tb2 = a2.get('throttle_brake_analysis', {})

    if tb1 and tb2:
        ft_diff = tb1.get('full_throttle_pct', 0) - tb2.get('full_throttle_pct', 0)
        if abs(ft_diff) > 1:
            comparison['driving_style_differences'].append(
                f"{d1 if ft_diff > 0 else d2} spends {abs(ft_diff):.1f}% more time at full throttle"
            )

        bk_diff = tb1.get('braking_pct', 0) - tb2.get('braking_pct', 0)
        if abs(bk_diff) > 0.5:
            comparison['driving_style_differences'].append(
                f"{d1 if bk_diff > 0 else d2} spends {abs(bk_diff):.1f}% more time braking"
            )

    drs1 = a1.get('drs_analysis', {})
    drs2 = a2.get('drs_analysis', {})
    if drs1 and drs2:
        drs_diff = drs1.get('drs_active_pct', 0) - drs2.get('drs_active_pct', 0)
        if abs(drs_diff) > 2:
            comparison['driving_style_differences'].append(
                f"{d1 if drs_diff > 0 else d2} has DRS active {abs(drs_diff):.1f}% more of the lap"
            )

    return comparison


def _identify_key_moments(session, driver1: str, driver2: str = None) -> list:
    """Identify key moments from the session for the report."""
    moments = []
    try:
        laps = session.laps
        if laps.empty:
            return moments

        drivers_to_check = [driver1]
        if driver2:
            drivers_to_check.append(driver2)

        for drv in drivers_to_check:
            driver_laps = laps.pick_drivers(drv)
            if driver_laps.empty:
                continue

            fastest = driver_laps.pick_fastest()
            if fastest is not None and pd.notna(fastest['LapTime']):
                moments.append({
                    'type': 'fastest_lap',
                    'driver': drv,
                    'lap': int(fastest['LapNumber']),
                    'description': f"{drv} set fastest lap of {format_timedelta(fastest['LapTime'])} on lap {int(fastest['LapNumber'])}",
                    'detail': format_timedelta(fastest['LapTime']),
                })

            pit_laps = driver_laps[driver_laps['PitInTime'].notna()]
            for _, pl in pit_laps.iterrows():
                moments.append({
                    'type': 'pit_stop',
                    'driver': drv,
                    'lap': int(pl['LapNumber']),
                    'description': f"{drv} pitted on lap {int(pl['LapNumber'])} for {pl.get('Compound', 'unknown')} tires",
                    'detail': pl.get('Compound', 'unknown'),
                })

            try:
                results = session.results
                dr = results[results['Abbreviation'] == drv]
                if not dr.empty:
                    r = dr.iloc[0]
                    if pd.notna(r.get('GridPosition')) and pd.notna(r.get('Position')):
                        grid = int(r['GridPosition'])
                        fin = int(r['Position'])
                        gained = grid - fin
                        if gained > 0:
                            moments.append({
                                'type': 'position_gain',
                                'driver': drv,
                                'lap': None,
                                'description': f"{drv} gained {gained} positions (P{grid} to P{fin})",
                                'detail': f"P{grid} → P{fin}",
                            })
            except Exception:
                pass

        dnfs = session.results[~session.results['Status'].isin(['Finished', '+1 Lap', '+2 Laps', '+3 Laps'])]
        for _, r in dnfs.iterrows():
            if r['Abbreviation'] in drivers_to_check:
                moments.append({
                    'type': 'dnf',
                    'driver': r['Abbreviation'],
                    'lap': None,
                    'description': f"{r['Abbreviation']} did not finish: {r['Status']}",
                    'detail': r['Status'],
                })

    except Exception:
        pass

    moments.sort(key=lambda x: (x['lap'] if x['lap'] else 999))
    return moments


def _generate_summary(report: dict) -> dict:
    """Generate a concise summary of the telemetry report."""
    summary_lines = []
    session_info = report.get('session_info', {})
    summary_lines.append(f"{session_info.get('event', '')} {session_info.get('year', '')}")
    summary_lines.append(f"{session_info.get('session_type', '')} — {session_info.get('country', '')}")

    drivers_data = report.get('drivers', {})
    for code, data in drivers_data.items():
        fl = data.get('fastest_lap', {})
        if fl:
            summary_lines.append(f"{code}: Best {fl.get('time', 'N/A')} (Lap {fl.get('lap_number', '?')}, {fl.get('compound', '?')})")
        ts = data.get('speed_analysis', {}).get('top_speed', 0)
        if ts:
            summary_lines.append(f"{code}: Top Speed {ts} km/h")

    comparison = report.get('comparison', {})
    if comparison and comparison.get('fastest_lap_gap'):
        flg = comparison['fastest_lap_gap']
        summary_lines.append(f"Gap: {flg['gap_formatted']} (advantage {flg['faster_driver']})")

    weather = report.get('weather', {})
    if weather:
        summary_lines.append(f"Weather: {weather.get('air_temp', '?')}°C air, {weather.get('track_temp', '?')}°C track")

    key_moments = report.get('key_moments', [])
    if key_moments:
        summary_lines.append(f"Key Events: {len(key_moments)} identified")

    return {
        'lines': summary_lines,
        'text': '\n'.join(summary_lines),
    }


def render_report_html(report: dict) -> str:
    """Render the telemetry report as an HTML document with F1 styling."""
    drivers = report.get('drivers', {})
    comparison = report.get('comparison', {})
    session_info = report.get('session_info', {})
    weather = report.get('weather', {})
    moments = report.get('key_moments', [])
    summary = report.get('summary', {})

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>F1 Telemetry Report — {session_info.get('event', '')} {session_info.get('year', '')}</title>
<style>
* {{ margin: 0; padding: 0; box-sizing: border-box; }}
body {{ font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif; background: #0d1117; color: #e8e8e8; padding: 20px; }}
.container {{ max-width: 1200px; margin: 0 auto; }}
.header {{ background: linear-gradient(135deg, #1a1a2e 0%, #e10600 100%); padding: 30px; border-radius: 12px; margin-bottom: 24px; }}
.header h1 {{ font-size: 28px; font-weight: 800; color: #fff; }}
.header .subtitle {{ font-size: 14px; color: rgba(255,255,255,0.7); margin-top: 4px; }}
.grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 16px; margin-bottom: 20px; }}
.card {{ background: rgba(255,255,255,0.04); border: 1px solid rgba(255,255,255,0.08); border-radius: 10px; padding: 20px; }}
.card h2 {{ font-size: 16px; font-weight: 700; color: #fff; margin-bottom: 12px; border-bottom: 2px solid #e10600; padding-bottom: 6px; }}
.stat-row {{ display: flex; justify-content: space-between; padding: 6px 0; border-bottom: 1px solid rgba(255,255,255,0.04); font-size: 13px; }}
.stat-label {{ color: #a0a0a0; }}
.stat-value {{ color: #fff; font-weight: 600; }}
.highlight {{ color: #00d2be; }}
.driver-section {{ background: rgba(255,255,255,0.04); border: 1px solid rgba(255,255,255,0.08); border-radius: 10px; padding: 20px; margin-bottom: 16px; }}
.driver-header {{ display: flex; align-items: center; gap: 12px; margin-bottom: 16px; }}
.driver-color {{ width: 4px; height: 40px; border-radius: 4px; }}
.driver-header h3 {{ font-size: 20px; font-weight: 700; }}
.comparison-box {{ background: linear-gradient(135deg, rgba(0,210,190,0.05) 0%, rgba(225,6,0,0.05) 100%); border: 1px solid rgba(255,255,255,0.08); border-radius: 10px; padding: 20px; margin-bottom: 16px; }}
.moment-item {{ padding: 8px 0; border-bottom: 1px solid rgba(255,255,255,0.04); font-size: 13px; }}
.moment-badge {{ display: inline-block; padding: 2px 8px; border-radius: 4px; font-size: 11px; font-weight: 700; margin-right: 8px; }}
.badge-fl {{ background: #00d2be; color: #000; }}
.badge-pit {{ background: #FFC733; color: #000; }}
.badge-pos {{ background: #3671C6; color: #fff; }}
.badge-dnf {{ background: #e10600; color: #fff; }}
.weather-grid {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px; }}
.diff-list {{ list-style: none; margin-top: 8px; }}
.diff-list li {{ padding: 6px 0; font-size: 13px; color: #e8e8e8; padding-left: 16px; border-left: 2px solid #e10600; margin-bottom: 4px; }}
.full-width {{ grid-column: 1 / -1; }}
table {{ width: 100%; border-collapse: collapse; font-size: 13px; }}
th {{ text-align: left; padding: 8px 6px; color: #a0a0a0; font-weight: 600; border-bottom: 1px solid rgba(255,255,255,0.08); }}
td {{ padding: 6px; border-bottom: 1px solid rgba(255,255,255,0.04); }}
@media (max-width: 768px) {{ .grid {{ grid-template-columns: 1fr; }} }}
</style>
</head>
<body>
<div class="container">
<div class="header">
<h1>F1 TELEMETRY REPORT</h1>
<div class="subtitle">{session_info.get('event', '')} {session_info.get('year', '')} — {session_info.get('session_type', '')}</div>
</div>

<div class="grid">
<div class="card">
<h2>Session Information</h2>
<div class="stat-row"><span class="stat-label">Event</span><span class="stat-value">{session_info.get('event', 'N/A')}</span></div>
<div class="stat-row"><span class="stat-label">Date</span><span class="stat-value">{session_info.get('date', 'N/A')}</span></div>
<div class="stat-row"><span class="stat-label">Country</span><span class="stat-value">{session_info.get('country', 'N/A')}</span></div>
<div class="stat-row"><span class="stat-label">Circuit</span><span class="stat-value">{session_info.get('location', 'N/A')}</span></div>
<div class="stat-row"><span class="stat-label">Race Laps</span><span class="stat-value">{session_info.get('total_laps', 'N/A')}</span></div>
</div>

<div class="card">
<h2>Weather Conditions</h2>
<div class="weather-grid">
<div><div class="stat-label">Air Temp</div><div class="stat-value">{weather.get('air_temp', 'N/A')}°C</div></div>
<div><div class="stat-label">Track Temp</div><div class="stat-value">{weather.get('track_temp', 'N/A')}°C</div></div>
<div><div class="stat-label">Humidity</div><div class="stat-value">{weather.get('humidity', 'N/A')}%</div></div>
<div><div class="stat-label">Wind</div><div class="stat-value">{weather.get('wind_speed', 'N/A')} km/h</div></div>
<div><div class="stat-label">Wind Dir</div><div class="stat-value">{weather.get('wind_direction', 'N/A')}°</div></div>
<div><div class="stat-label">Rainfall</div><div class="stat-value">{'YES' if weather.get('rainfall') else 'NO'}</div></div>
</div>
</div>
</div>
"""

    for code, data in drivers.items():
        team_color = data.get('team_color', 'e10600')
        fl = data.get('fastest_lap', {})
        ts = data.get('speed_analysis', {})
        tb = data.get('throttle_brake_analysis', {})
        ga = data.get('gear_analysis', {})
        da = data.get('drs_analysis', {})
        sa = data.get('sector_analysis', {})
        cs = data.get('consistency', {})
        stints = data.get('stints', [])

        html += f"""
<div class="driver-section">
<div class="driver-header">
<div class="driver-color" style="background: #{team_color};"></div>
<h3>{data.get('full_name', code)} <span style="color: #a0a0a0; font-weight: 400;">({code})</span></h3>
<span style="margin-left: auto; font-size: 13px; color: #a0a0a0;">#{data.get('number', '')} | {data.get('team', '')}</span>
</div>

<div class="grid">
<div class="card">
<h2>Fastest Lap</h2>
<div class="stat-row"><span class="stat-label">Time</span><span class="stat-value highlight">{fl.get('time', 'N/A')}</span></div>
<div class="stat-row"><span class="stat-label">Lap</span><span class="stat-value">{fl.get('lap_number', 'N/A')}</span></div>
<div class="stat-row"><span class="stat-label">Compound</span><span class="stat-value">{fl.get('compound', 'N/A')}</span></div>
<div class="stat-row"><span class="stat-label">Stint</span><span class="stat-value">{fl.get('stint', 'N/A')}</span></div>
</div>

<div class="card">
<h2>Speed Analysis</h2>
<div class="stat-row"><span class="stat-label">Top Speed</span><span class="stat-value">{ts.get('top_speed', 'N/A')} km/h</span></div>
<div class="stat-row"><span class="stat-label">Avg Speed</span><span class="stat-value">{ts.get('avg_speed', 'N/A')} km/h</span></div>
<div class="stat-row"><span class="stat-label">Min Speed</span><span class="stat-value">{ts.get('min_speed', 'N/A')} km/h</span></div>
<div class="stat-row"><span class="stat-label">Speed Variance</span><span class="stat-value">{ts.get('speed_std', 'N/A')} km/h</span></div>
</div>

<div class="card">
<h2>Throttle & Brake</h2>
<div class="stat-row"><span class="stat-label">Full Throttle</span><span class="stat-value">{tb.get('full_throttle_pct', 'N/A')}%</span></div>
<div class="stat-row"><span class="stat-label">Avg Throttle</span><span class="stat-value">{tb.get('avg_throttle', 'N/A')}%</span></div>
<div class="stat-row"><span class="stat-label">Braking</span><span class="stat-value">{tb.get('braking_pct', 'N/A')}%</span></div>
<div class="stat-row"><span class="stat-label">Braking Zones</span><span class="stat-value">{tb.get('braking_zones', 'N/A')}</span></div>
</div>

<div class="card">
<h2>Gear & DRS</h2>
<div class="stat-row"><span class="stat-label">Avg Gear</span><span class="stat-value">{ga.get('avg_gear', 'N/A')}</span></div>
<div class="stat-row"><span class="stat-label">Max Gear</span><span class="stat-value">{ga.get('max_gear', 'N/A')}</span></div>
<div class="stat-row"><span class="stat-label">DRS Active</span><span class="stat-value">{da.get('drs_active_pct', 'N/A')}%</span></div>
<div class="stat-row"><span class="stat-label">DRS Activations</span><span class="stat-value">{da.get('drs_activations', 'N/A')}</span></div>
</div>

<div class="card">
<h2>Sector Times</h2>
"""
        for i in range(1, 4):
            sk = f'sector{i}_time'
            sk_speed = f'sector{i}_avg_speed'
            if sk in sa:
                html += f'<div class="stat-row"><span class="stat-label">Sector {i}</span><span class="stat-value">{sa.get(sk, "N/A")}'
                if sk_speed in sa:
                    html += f' ({sa[sk_speed]} km/h avg)'
                html += '</span></div>'

        html += f"""
</div>

<div class="card">
<h2>Consistency</h2>
<div class="stat-row"><span class="stat-label">Mean Lap</span><span class="stat-value">{cs.get('mean', 'N/A')}s</span></div>
<div class="stat-row"><span class="stat-label">Median Lap</span><span class="stat-value">{cs.get('median', 'N/A')}s</span></div>
<div class="stat-row"><span class="stat-label">Std Dev</span><span class="stat-value">{cs.get('std', 'N/A')}s</span></div>
<div class="stat-row"><span class="stat-label">Lap Range</span><span class="stat-value">{cs.get('range', 'N/A')}s</span></div>
</div>
</div>
"""

        if stints:
            html += '<div class="card full-width"><h2>Stint Analysis</h2><table><thead><tr><th>Stint</th><th>Compound</th><th>Laps</th><th>Avg Time</th><th>Best</th><th>Degradation</th></tr></thead><tbody>'
            for s in stints:
                html += f'<tr><td>{s["start_lap"]}-{s["end_lap"]}</td><td>{s["compound"]}</td><td>{s["length"]}</td><td>{s["avg_time"]}s</td><td>{s["best_time"]}s</td><td>{s["degradation"]} s/lap</td></tr>'
            html += '</tbody></table></div>'

        html += '</div>'

    if comparison and comparison.get('fastest_lap_gap'):
        html += f"""
<div class="comparison-box">
<h2 style="font-size: 18px; font-weight: 700; margin-bottom: 12px;">DRIVER COMPARISON</h2>
<div class="grid">
<div class="card">
<h2>Head-to-Head</h2>
<div class="stat-row"><span class="stat-label">Fastest Lap Gap</span><span class="stat-value">{comparison['fastest_lap_gap'].get('gap_formatted', 'N/A')}</span></div>
<div class="stat-row"><span class="stat-label">Advantage</span><span class="stat-value highlight">{comparison['fastest_lap_gap'].get('faster_driver', 'N/A')}</span></div>
</div>
<div class="card">
<h2>Sector Breakdown</h2>
"""
        for sec_num, sec_data in comparison.get('sector_comparison', {}).items():
            adv = sec_data.get('advantage', '')
            html += f'<div class="stat-row"><span class="stat-label">{sec_num.upper()}</span><span class="stat-value">{sec_data.get("gap", "N/A")}s ({adv})</span></div>'
        html += '</div></div>'

        if comparison.get('driving_style_differences'):
            html += '<div class="card full-width"><h2>Driving Style Differences</h2><ul class="diff-list">'
            for diff in comparison['driving_style_differences']:
                html += f'<li>{diff}</li>'
            html += '</ul></div>'

        html += '</div>'

    if moments:
        html += '<div class="card full-width"><h2>Key Moments</h2>'
        for m in moments[:10]:
            badge_class = {'fastest_lap': 'badge-fl', 'pit_stop': 'badge-pit', 'position_gain': 'badge-pos', 'dnf': 'badge-dnf'}.get(m['type'], '')
            html += f'<div class="moment-item"><span class="moment-badge {badge_class}">{m["type"].replace("_", " ").upper()}</span>{m["description"]}</div>'
        html += '</div>'

    html += """
<div class="card full-width" style="margin-top: 16px;">
<h2>Report Summary</h2>
<p style="font-size: 13px; color: #a0a0a0; line-height: 1.6; white-space: pre-line;">
"""
    html += summary.get('text', '')
    html += f"""
</p>
<div style="margin-top: 12px; font-size: 11px; color: #555;">
Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} | F1 Pulse Analytics System
</div>
</div>

</div>
</body>
</html>"""
    return html
