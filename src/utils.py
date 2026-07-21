import pandas as pd
import numpy as np


def format_timedelta(td) -> str:
    if pd.isna(td):
        return 'N/A'
    total_seconds = td.total_seconds()
    if total_seconds < 0:
        sign = '-'
        total_seconds = abs(total_seconds)
    else:
        sign = ''
    minutes = int(total_seconds // 60)
    seconds = total_seconds % 60
    if minutes > 0:
        return f"{sign}{minutes}:{seconds:06.3f}"
    else:
        return f"{sign}{seconds:.3f}"


def format_gap(seconds: float) -> str:
    if pd.isna(seconds):
        return 'N/A'
    sign = '+' if seconds >= 0 else ''
    return f"{sign}{seconds:.3f}s"


def clean_laps(laps: pd.DataFrame, threshold: float = 1.07) -> pd.DataFrame:
    clean = laps[
        (laps['PitInTime'].isna()) &
        (laps['PitOutTime'].isna())
    ].copy()
    clean = clean.dropna(subset=['LapTime'])
    if not clean.empty:
        fastest = clean['LapTime'].min()
        max_time = fastest * threshold
        clean = clean[clean['LapTime'] <= max_time]
    return clean


def remove_safety_car_laps(laps: pd.DataFrame) -> pd.DataFrame:
    if 'TrackStatus' in laps.columns:
        return laps[laps['TrackStatus'].isin(['1', '2', 1, 2]) | laps['TrackStatus'].isna()]
    return laps


def get_stint_info(laps: pd.DataFrame) -> pd.DataFrame:
    if laps.empty:
        return pd.DataFrame()
    stints = []
    current_compound = None
    stint_start = None
    for _, lap in laps.iterrows():
        compound = lap.get('Compound', 'UNKNOWN')
        lap_num = lap['LapNumber']
        if compound != current_compound:
            if current_compound is not None:
                stints.append({
                    'Compound': current_compound,
                    'StartLap': stint_start,
                    'EndLap': prev_lap,
                    'StintLength': prev_lap - stint_start + 1,
                })
            current_compound = compound
            stint_start = lap_num
        prev_lap = lap_num
    if current_compound is not None:
        stints.append({
            'Compound': current_compound,
            'StartLap': stint_start,
            'EndLap': prev_lap,
            'StintLength': prev_lap - stint_start + 1,
        })
    return pd.DataFrame(stints)


def points_system() -> dict:
    return {1: 25, 2: 18, 3: 15, 4: 12, 5: 10, 6: 8, 7: 6, 8: 4, 9: 2, 10: 1}


def compound_colors() -> dict:
    return {
        'SOFT': '#FF3333',
        'MEDIUM': '#FFC733',
        'HARD': '#F0F0EC',
        'INTERMEDIATE': '#43B02A',
        'WET': '#0067AD',
        'UNKNOWN': '#999999',
    }


def team_colors_fallback() -> dict:
    return {
        'Red Bull Racing': '#3671C6',
        'McLaren': '#FF8000',
        'Ferrari': '#E8002D',
        'Mercedes': '#27F4D2',
        'Aston Martin': '#229971',
        'Alpine': '#FF87BC',
        'Williams': '#64C4FF',
        'RB': '#6692FF',
        'Kick Sauber': '#52E252',
        'Haas F1 Team': '#B6BABD',
    }


def lap_time_to_seconds(lap_time) -> float:
    if pd.isna(lap_time):
        return np.nan
    return lap_time.total_seconds()


def classify_circuit(circuit_name: str) -> str:
    street_circuits = ['Monaco', 'Singapore', 'Jeddah', 'Baku', 'Las Vegas', 'Melbourne']
    high_speed = ['Monza', 'Spa', 'Silverstone', 'Bahrain', 'Lusail']
    technical = ['Budapest', 'Barcelona', 'Suzuka', 'Zandvoort', 'Imola']
    for name in street_circuits:
        if name.lower() in circuit_name.lower():
            return 'Street'
    for name in high_speed:
        if name.lower() in circuit_name.lower():
            return 'High-Speed'
    for name in technical:
        if name.lower() in circuit_name.lower():
            return 'Technical'
    return 'Mixed'


def calculate_sector_time_from_telemetry(tel, dist_boundaries):
    """Calculate sector times from telemetry using distance boundaries."""
    sector_times = {}
    for i, (start, end) in enumerate(dist_boundaries):
        mask = (tel['Distance'] >= start) & (tel['Distance'] < end)
        sector_tel = tel[mask]
        if not sector_tel.empty:
            time_range = sector_tel['Time'].iloc[-1] - sector_tel['Time'].iloc[0]
            sector_times[f'Sector{i+1}'] = time_range.total_seconds()
    return sector_times


def calculate_telemetry_statistics(tel: pd.DataFrame) -> dict:
    """Calculate comprehensive telemetry statistics for a lap."""
    stats = {}
    if tel.empty:
        return stats
    stats['top_speed'] = float(tel['Speed'].max())
    stats['avg_speed'] = float(tel['Speed'].mean())
    stats['min_speed'] = float(tel['Speed'].min())
    stats['full_throttle_pct'] = float((tel['Throttle'] >= 95).mean() * 100)
    stats['braking_pct'] = float((tel['Brake'] > 0).mean() * 100)
    stats['avg_throttle'] = float(tel['Throttle'].mean())
    if 'nGear' in tel.columns:
        gear_counts = tel['nGear'].value_counts().sort_index()
        stats['gear_usage'] = gear_counts.to_dict()
        stats['avg_gear'] = float(tel['nGear'].mean())
    if 'DRS' in tel.columns:
        stats['drs_active_pct'] = float((tel['DRS'] > 0).mean() * 100)
    if 'RPM' in tel.columns:
        stats['avg_rpm'] = float(tel['RPM'].mean())
        stats['max_rpm'] = float(tel['RPM'].max())
    return stats


def get_weather_summary(session) -> dict:
    """Extract weather summary from session."""
    weather = {}
    try:
        wd = session.weather_data
        if wd is not None and not wd.empty:
            weather['track_temp'] = float(wd['TrackTemp'].mean())
            weather['air_temp'] = float(wd['AirTemp'].mean())
            weather['humidity'] = float(wd['Humidity'].mean())
            weather['wind_speed'] = float(wd['WindSpeed'].mean())
            weather['wind_direction'] = float(wd['WindDirection'].mean())
            weather['rainfall'] = bool(wd['Rainfall'].any())
    except Exception:
        pass
    return weather


def format_telemetry_table(tel: pd.DataFrame, max_rows: int = 50) -> pd.DataFrame:
    """Format telemetry data for readable display."""
    cols = ['Distance', 'Speed', 'Throttle', 'Brake', 'nGear', 'DRS', 'RPM']
    existing = [c for c in cols if c in tel.columns]
    if not existing:
        return pd.DataFrame()
    display = tel[existing].copy()
    display['Distance'] = display['Distance'].round(1)
    display['Speed'] = display['Speed'].round(1)
    if 'Throttle' in display:
        display['Throttle'] = display['Throttle'].round(1)
    if 'Brake' in display:
        display['Brake'] = display['Brake'].round(0).astype(int)
    if 'DRS' in display:
        display['DRS'] = display['DRS'].round(0).astype(int)
    if 'RPM' in display:
        display['RPM'] = display['RPM'].round(0).astype(int)
    if len(display) > max_rows and len(display) > 1:
        indices = np.linspace(0, len(display) - 1, min(max_rows, len(display)), dtype=int)
        indices = np.unique(indices)
        display = display.iloc[indices]
    return display
