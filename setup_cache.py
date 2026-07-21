"""
F1 Pulse — Cache Setup Script
Run this once before any analysis to create the local data cache.
FastF1 caches session data locally to avoid repeated API requests.
"""

import os
import fastf1

CACHE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'cache')


def setup_cache():
    """Create the cache directory and enable FastF1 caching."""
    os.makedirs(CACHE_DIR, exist_ok=True)
    fastf1.Cache.enable_cache(CACHE_DIR)
    print(f"[SUCCESS] Cache directory created at: {CACHE_DIR}")
    print("   FastF1 will store session data here for faster reloads.")
    print()

    # Pre-load a small session to verify everything works
    print("[INFO] Verifying setup by loading a test session (2024 Bahrain GP, Race)...")
    try:
        session = fastf1.get_session(2024, 'Bahrain', 'R')
        session.load(telemetry=False, laps=False, weather=False)
        print(f"[SUCCESS] Successfully loaded: {session.event['EventName']} {session.event.year}")
        print(f"   Winner: {session.results.iloc[0]['FullName']}")
        print()
        print("[SUCCESS] Setup complete! You're ready to run the analysis notebooks.")
    except Exception as e:
        print(f"[WARNING] Test load failed: {e}")
        print("   This may be a network issue. The cache directory is still set up.")
        print("   Try running again when you have internet connectivity.")


if __name__ == '__main__':
    setup_cache()
