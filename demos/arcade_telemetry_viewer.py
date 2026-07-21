"""
F1 Pulse — Arcade Telemetry Viewer
Full GUI menu system + interactive track visualization.
Controls: SPACE=P/P  R=Reset  <-/->=Step  Up/Down=Speed  C=Compare  W=Weather  ESC=Menu
"""

import sys, os, math, time
import arcade
import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from src.data_loader import load_session, get_driver_fastest_lap, get_event_schedule
from src.utils import format_timedelta

# ── Constants ──────────────────────────────────────────────────────────────
W, H = 1400, 900
TITLE = "F1 Pulse — Arcade Telemetry Viewer"

TL, TB, TW, TH = 50, 50, 700, 800
PL, PB, PW, PH = 800, 50, 550, 800

BG   = (13, 17, 23)
SF   = (22, 27, 34)
CARD  = (30, 35, 42)
TX    = (232, 232, 232)
TX2   = (160, 160, 160)
RED   = (225, 6, 0)
TEAL  = (0, 210, 190)
YLW   = (255, 199, 51)
GRID  = (42, 42, 74)
WHITE = (255, 255, 255)
GREEN = (0, 200, 83)

TIME_SCALE = 0.5
FPS = 30

DRS_COLORS = {
    0:  (60, 60, 90),
    1:  TEAL,
    10: (0, 180, 220),
    12: (0, 210, 100),
}

# ── Helpers ────────────────────────────────────────────────────────────────

def speed_color(s, lo, hi):
    if hi <= lo: r = 0.5
    else: r = max(0, min(1, (s - lo) / (hi - lo)))
    return (int(min(255, 255*(1-r)*1.8)), int(min(255, 255*r*1.5)), int(min(100, 50*(1-abs(r-0.5)*2))))

def hex_rgb(h):
    try: return tuple(int(str(h).lstrip('#')[i:i+2], 16) for i in (0, 2, 4))
    except: return TEAL

def norm_coords(x, y, pad=40):
    x, y = np.asarray(x, float), np.asarray(y, float)
    xr = max(x.ptp(), 1); yr = max(y.ptp(), 1)
    s = min((TW-2*pad)/xr, (TH-2*pad)/yr)
    return (x - x.min())*s + TL + pad, (y - y.min())*s + TB + pad

# ── Button ─────────────────────────────────────────────────────────────────

class Button:
    def __init__(self, x, y, w, h, text, color=RED, txt_color=WHITE, size=14):
        self.rect = (x, y, w, h)
        self.text = text; self.color = color; self.tc = txt_color; self.size = size
        self.hover = False
    def draw(self):
        c = (min(255, self.color[0]+40), min(255, self.color[1]+40), min(255, self.color[2]+40)) if self.hover else self.color
        arcade.draw_lbwh_rectangle_filled(*self.rect, c)
        arcade.draw_lbwh_rectangle_outline(*self.rect, GRID, 1)
        arcade.draw_text(self.text, self.rect[0]+self.rect[2]//2, self.rect[1]+self.rect[3]//2-7,
                        self.tc, self.size, anchor_x="center", bold=True)
    def hit(self, mx, my):
        x, y, w, h = self.rect
        return x <= mx <= x+w and y <= my <= y+h

class Selector:
    def __init__(self, x, y, w, h, label, options, default=0):
        self.x, self.y, self.w, self.h = x, y, w, h
        self.label = label; self.options = list(options); self.idx = default
        self.left_b = Button(x, y, 30, h, "<", RED, WHITE, 16)
        self.right_b = Button(x+w-30, y, 30, h, ">", RED, WHITE, 16)
    @property
    def value(self): return self.options[self.idx] if self.options else None
    def draw(self):
        arcade.draw_text(self.label, self.x, self.y+self.h+4, TX2, 11)
        arcade.draw_lbwh_rectangle_filled(self.x+30, self.y, self.w-60, self.h, CARD)
        arcade.draw_lbwh_rectangle_outline(self.x+30, self.y, self.w-60, self.h, GRID, 1)
        txt = str(self.options[self.idx]) if self.options else "N/A"
        arcade.draw_text(txt, self.x+self.w//2, self.y+self.h//2-7, TX, 14, anchor_x="center", bold=True)
        self.left_b.draw(); self.right_b.draw()
    def click(self, mx, my):
        if self.left_b.hit(mx, my) and self.options:
            self.idx = (self.idx - 1) % len(self.options); return True
        if self.right_b.hit(mx, my) and self.options:
            self.idx = (self.idx + 1) % len(self.options); return True
        return False

# ── Speed Trail ────────────────────────────────────────────────────────────

class Trail:
    def __init__(self, n=250):
        self.pts, self.spds, self.n = [], [], n
    def add(self, x, y, s):
        self.pts.append((float(x), float(y))); self.spds.append(float(s))
        if len(self.pts) > self.n: self.pts.pop(0); self.spds.pop(0)
    def clear(self): self.pts.clear(); self.spds.clear()
    def draw(self):
        if len(self.pts) < 2: return
        lo, hi = min(self.spds), max(self.spds)
        for i in range(1, len(self.pts)):
            a = i/len(self.pts)
            c = speed_color(self.spds[i], lo, hi)
            f = tuple(int(v*a) for v in c)
            arcade.draw_line(self.pts[i-1][0], self.pts[i-1][1], self.pts[i][0], self.pts[i][1], f, int(2*a+1))

# ── Track Renderer ─────────────────────────────────────────────────────────

class Track:
    def __init__(self, tel):
        self.xo, self.yo, self.so = tel['X'].values, tel['Y'].values, tel['Speed'].values
        self.nx, self.ny = norm_coords(self.xo, self.yo)
        self.lo, self.hi = float(self.so.min()), float(self.so.max())
        self.dist = tel['Distance'].values if 'Distance' in tel.columns else np.arange(len(self.xo))
        self.drs = tel['DRS'].values if 'DRS' in tel.columns else np.zeros(len(self.xo), int)
    def draw_line(self, a=0.7):
        for i in range(1, len(self.nx)):
            c = speed_color(self.so[i], self.lo, self.hi)
            arcade.draw_line(self.nx[i-1], self.ny[i-1], self.nx[i], self.ny[i], tuple(int(v*a) for v in c), 3)
    def draw_drs_zones(self):
        for i in range(1, len(self.nx)):
            drs_val = int(self.drs[i])
            if drs_val > 0:
                c = DRS_COLORS.get(drs_val, TEAL)
                arcade.draw_line(self.nx[i-1], self.ny[i-1], self.nx[i], self.ny[i], c + (100,), 6)
    def draw_outline(self, c=GRID, w=1):
        for i in range(5, len(self.nx), 5):
            arcade.draw_line(self.nx[i-5], self.ny[i-5], self.nx[i], self.ny[i], c, w)
    def pos(self, d):
        if not len(self.dist): return self.nx[0], self.ny[0]
        return float(self.nx[min(np.searchsorted(self.dist, d), len(self.nx)-1)]), \
               float(self.ny[min(np.searchsorted(self.dist, d), len(self.ny)-1)])

# ── Car ────────────────────────────────────────────────────────────────────

class Car:
    def __init__(self, x, y, color=TEAL, label=""):
        self.x, self.y, self.px, self.py = x, y, x, y
        self.color, self.label, self.angle, self.speed = color, label, 0.0, 0
        self.pulse = 0.0
    def move(self, x, y):
        self.px, self.py = self.x, self.y; self.x, self.y = float(x), float(y)
        dx, dy = self.x-self.px, self.y-self.py
        if abs(dx) > 0.0001 or abs(dy) > 0.0001: self.angle = math.degrees(math.atan2(dy, dx))
    def draw(self, alpha=1.0):
        r = 10; ri = 6
        arcade.draw_circle_filled(self.x, self.y, r, CARD)
        arcade.draw_circle_filled(self.x, self.y, ri, self.color)
        pr = int(abs(math.sin(self.pulse)) * 4)
        arcade.draw_circle_outline(self.x, self.y, ri+pr, (255,255,255,int(alpha*100)), 1)
        arcade.draw_line(self.x, self.y, self.x+10*math.cos(math.radians(self.angle)),
                        self.y+10*math.sin(math.radians(self.angle)), WHITE, 2)
        arcade.draw_text(self.label, self.x+12, self.y-5, (255,255,255,int(alpha*255)), 11, bold=True)
    def update_pulse(self, dt):
        self.pulse = (self.pulse + dt * 3) % (2 * math.pi)

# ── Weather Panel ──────────────────────────────────────────────────────────

class WeatherPanel:
    def __init__(self, x, y, w, h):
        self.x, self.y, self.w, self.h = x, y, w, h
        self.data = []
        self.visible = False
    def load(self, session):
        self.data = []
        try:
            wd = session.weather_data
            if wd is not None and not wd.empty:
                wd = wd.copy()
                for col in ['AirTemp','TrackTemp','Humidity','Pressure','WindSpeed','WindDirection','Rainfall']:
                    if col not in wd.columns: wd[col] = None
                    else: wd[col] = wd[col].ffill()
                idx = len(wd)//2
                self.data = {
                    'air_temp': wd['AirTemp'].iloc[idx] if pd.notna(wd['AirTemp'].iloc[idx]) else '--',
                    'track_temp': wd['TrackTemp'].iloc[idx] if pd.notna(wd['TrackTemp'].iloc[idx]) else '--',
                    'humidity': wd['Humidity'].iloc[idx] if pd.notna(wd['Humidity'].iloc[idx]) else '--',
                    'pressure': wd['Pressure'].iloc[idx] if pd.notna(wd['Pressure'].iloc[idx]) else '--',
                    'wind_speed': wd['WindSpeed'].iloc[idx] if pd.notna(wd['WindSpeed'].iloc[idx]) else '--',
                    'wind_dir': wd['WindDirection'].iloc[idx] if pd.notna(wd['WindDirection'].iloc[idx]) else '--',
                    'rainfall': bool(wd['Rainfall'].iloc[idx]) if pd.notna(wd['Rainfall'].iloc[idx]) else False,
                }
            else:
                self.data = {'air_temp': 22, 'track_temp': 28, 'humidity': 45,
                             'pressure': 1013, 'wind_speed': 3, 'wind_dir': 180, 'rainfall': False}
        except:
            self.data = {'air_temp': '--', 'track_temp': '--', 'humidity': '--',
                         'pressure': '--', 'wind_speed': '--', 'wind_dir': '--', 'rainfall': False}
    def toggle(self): self.visible = not self.visible
    def draw(self):
        if not self.visible or not self.data: return
        x, y, w, h = self.x, self.y, self.w, self.h
        arcade.draw_lbwh_rectangle_filled(x, y, w, h, (20, 25, 30, 220))
        arcade.draw_lbwh_rectangle_outline(x, y, w, h, GRID, 1)
        arcade.draw_text("WEATHER", x+10, y+h-22, WHITE, 12, bold=True)
        arcade.draw_line(x+10, y+h-28, x+w-10, y+h-28, RED, 1)

        d = self.data
        items = [
            ("Air Temp", f"{d.get('air_temp','--')}°C"),
            ("Track Temp", f"{d.get('track_temp','--')}°C"),
            ("Humidity", f"{d.get('humidity','--')}%"),
            ("Pressure", f"{d.get('pressure','--')} hPa"),
            ("Wind", f"{d.get('wind_speed','--')} m/s {d.get('wind_dir','--')}°"),
            ("Rainfall", "YES" if d.get('rainfall',False) else "NO"),
        ]
        for i, (lbl, val) in enumerate(items):
            ly = y+h-45 - i*24
            arcade.draw_text(lbl+":", x+12, ly, TX2, 11)
            val_col = RED if (lbl == "Rainfall" and val == "YES") else TX
            arcade.draw_text(str(val), x+w-15, ly, val_col, 11, bold=True, anchor_x="right")

# ── Dashboard ──────────────────────────────────────────────────────────────

class Dash:
    def __init__(self): self.x, self.y, self.w, self.h = PL, PB, PW, PH; self.data = {}
    def update(self, d): self.data = d or {}
    def draw(self, lap_time=None):
        arcade.draw_lbwh_rectangle_filled(self.x, self.y, self.w, self.h, SF)
        arcade.draw_lbwh_rectangle_outline(self.x, self.y, self.w, self.h, GRID, 1)
        arcade.draw_text("TELEMETRY DASHBOARD", self.x+20, self.y+self.h-35, WHITE, 18, bold=True)
        arcade.draw_line(self.x+20, self.y+self.h-45, self.x+self.w-20, self.y+self.h-45, RED, 2)
        d = self.data.get('telemetry', self.data)
        if not self.data: return

        dc = self.data.get('driver_code', '?')
        tc = self.data.get('team_color', RED)
        cy = self.y+self.h-110
        arcade.draw_lbwh_rectangle_filled(self.x+15, cy-20, self.w-30, 65, CARD)
        arcade.draw_line(self.x+15, cy-20, self.x+15, cy+45, tc, 3)
        arcade.draw_text(f"#{self.data.get('number',0)} {dc}", self.x+30, cy+20, WHITE, 20, bold=True)
        arcade.draw_text(self.data.get('full_name',''), self.x+30, cy, TX2, 13)
        arcade.draw_text(self.data.get('team',''), self.x+30, cy-14, TX2, 11)

        spd = float(d.get('speed',0)); thr = float(d.get('throttle',0))
        brk = float(d.get('brake',0)); gr = int(d.get('gear',d.get('nGear',0)))
        drs = int(d.get('drs',0)); rpm = float(d.get('rpm',0))
        lt = self.data.get('lap_time','')
        cx, sy = self.x+self.w//2, self.y+self.h-230

        arcade.draw_text("SPEED", cx, sy+10, TX2, 12, anchor_x="center")
        arcade.draw_text(f"{spd:.0f}", cx, sy-55, WHITE, 60, anchor_x="center", font_name="Arial", bold=True)
        arcade.draw_text("km/h", cx, sy-85, TX2, 14, anchor_x="center")
        for i in range(180, 361, 6):
            a, sc = math.radians(i), speed_color((i-180)/180*350, 0, 350)
            arcade.draw_circle_filled(cx+120*math.cos(a), sy-40+120*math.sin(a), 3, sc)

        by = self.y+self.h-380; bw = (self.w-60)//2
        arcade.draw_text("THROTTLE", self.x+25, by+30, TX2, 11)
        arcade.draw_lbwh_rectangle_filled(self.x+25, by, bw, 20, CARD)
        if thr > 0: arcade.draw_lbwh_rectangle_filled(self.x+25, by, bw*thr/100, 20, TEAL if thr>50 else (60,180,160))
        arcade.draw_text(f"{thr:.0f}%", self.x+25+bw-10, by-18, TX2, 10, anchor_x="right")

        bx2 = self.x+50+bw
        arcade.draw_text("BRAKE", bx2, by+30, TX2, 11)
        arcade.draw_lbwh_rectangle_filled(bx2, by, bw, 20, CARD)
        if brk > 0: arcade.draw_lbwh_rectangle_filled(bx2, by, bw*brk/100, 20, RED if brk>30 else (180,60,60))
        arcade.draw_text(f"{brk:.0f}%", bx2+bw-10, by-18, TX2, 10, anchor_x="right")

        gy = self.y+self.h-460
        arcade.draw_text("GEAR", self.x+30, gy, TX2, 11)
        arcade.draw_text(str(gr), self.x+80, gy-3, WHITE, 28, bold=True)
        arcade.draw_text("DRS", self.x+180, gy, TX2, 11)
        dc2 = TEAL if drs > 0 else TX2
        arcade.draw_text("ACTIVE" if drs>0 else "OFF", self.x+225, gy-2, dc2, 14, bold=True)
        arcade.draw_text("RPM", self.x+320, gy, TX2, 11)
        arcade.draw_text(f"{rpm:.0f}", self.x+365, gy-2, WHITE, 14, bold=True)

        if lt:
            arcade.draw_text("FASTEST LAP", self.x+20, gy-55, TX2, 11)
            arcade.draw_text(lt, self.x+20, gy-83, YLW, 24, bold=True)

        sty = gy-120
        for i, (lbl, val) in enumerate([("Lap", self.data.get('lap_number','?')),
                                        ("Stint", self.data.get('stint','?')),
                                        ("Compound", self.data.get('compound','?'))]):
            arcade.draw_text(lbl, self.x+25, sty-i*28, TX2, 14, anchor_x="left")
            arcade.draw_text(str(val), self.x+self.w-60, sty-i*28, TX, 14, anchor_x="right", bold=True)

        sd = self.data.get('sector_times', {})
        if sd:
            tim_y = sty-90
            arcade.draw_text("TIMING", self.x+20, tim_y, TX2, 11)
            for i, sn in enumerate(['Sector 1','Sector 2','Sector 3']):
                k = f'sector{i+1}'
                if k in sd and sd[k] is not None:
                    v = sd[k]
                    if isinstance(v, (int, float)): v = format_timedelta(pd.Timedelta(seconds=v))
                    arcade.draw_text(f"{sn}: {v}", self.x+25, tim_y-25-i*22, TX, 12)

        # Lap timer delta
        if lap_time is not None:
            arcade.draw_text(f"CURRENT LAP", self.x+20, self.y+self.h-690, YLW, 11)
            arcade.draw_text(format_timedelta(pd.Timedelta(seconds=lap_time)),
                           self.x+self.w-20, self.y+self.h-690, WHITE, 16, bold=True, anchor_x="right")

        arcade.draw_text("F1 PULSE", self.x+20, self.y+10, TX2, 10)

# ── Lap Timer ──────────────────────────────────────────────────────────────

class LapTimer:
    def __init__(self):
        self.lap_times = []
        self.current_start = time.time()
        self.current_lap = 0.0
        self.delta = 0.0
        self.best = None
    def start_new_lap(self):
        if self.current_start > 0:
            lap = time.time() - self.current_start
            min_lap = 120
            if 5 < lap < 600:
                self.lap_times.append(lap)
                if self.best is None or lap < self.best:
                    self.best = lap
        self.current_start = time.time()
    def tick(self):
        self.current_lap = time.time() - self.current_start
        if self.best:
            self.delta = self.current_lap - self.best

# ── Menu View ──────────────────────────────────────────────────────────────

class MenuView(arcade.View):
    def __init__(self):
        super().__init__()
        self.year_s = Selector(W//2-180, H-230, 360, 34, "Season", list(range(2025, 2017, -1)), 7)
        self.gp_list = ["Loading..."]
        self.gp_s = Selector(W//2-180, H-278, 360, 34, "Grand Prix", self.gp_list, 0)
        self.stype_s = Selector(W//2-180, H-326, 360, 34, "Session", ["Q", "R", "FP1", "FP2", "FP3", "S"], 0)
        self.drv_list = ["VER", "NOR", "LEC", "HAM", "RUS", "PER", "SAI", "PIA"]
        self.drv_s = Selector(W//2-180, H-374, 360, 34, "Driver", self.drv_list, 0)
        self.drv2_list = ["-- None --", "VER", "NOR", "LEC", "HAM", "RUS", "PER", "SAI", "PIA"]
        self.drv2_s = Selector(W//2-180, H-422, 360, 34, "Compare", self.drv2_list, 0)
        self.status = "Loading schedule..."
        self._load_schedule()

    def _load_schedule(self):
        try:
            y = self.year_s.options[self.year_s.idx]
            sched = get_event_schedule(y)
            names = list(sched['EventName'].dropna().unique())
            self.gp_list = names if names else ["Bahrain"]
            self.gp_s.options = self.gp_list
            self.gp_s.idx = 0
            self.status = "Select session and press START"
        except Exception:
            self.gp_list = ["Bahrain", "Jeddah", "Melbourne", "Suzuka", "Shanghai",
                           "Miami", "Imola", "Monaco", "Montreal", "Barcelona",
                           "Spielberg", "Silverstone", "Budapest", "Spa", "Zandvoort",
                           "Monza", "Baku", "Singapore", "Austin", "Mexico",
                           "Sao Paulo", "Las Vegas", "Lusail", "Abu Dhabi"]
            self.gp_s.options = self.gp_list
            self.status = "Offline mode - using GP list"

    def _load_drivers(self):
        try:
            y = self.year_s.value; gp = self.gp_s.value; st = self.stype_s.value
            s = load_session(y, gp, st)
            drs = sorted(s.laps['Driver'].dropna().unique())
            self.drv_list = list(drs) if len(drs) > 0 else ["VER", "NOR", "LEC", "HAM"]
            self.drv_s.options = self.drv_list
            self.drv_s.idx = self.drv_list.index("VER") if "VER" in self.drv_list else 0
            self.drv2_list = ["-- None --"] + self.drv_list
            self.drv2_s.options = self.drv2_list
            self.drv2_s.idx = 0
            return True
        except:
            self.drv_list = ["VER", "NOR", "LEC", "SAI", "HAM", "RUS", "PIA",
                            "ALB", "GAS", "TSU", "PER", "BEA", "OCO", "STR"]
            self.drv_s.options = self.drv_list
            self.drv_s.idx = 0
            self.drv2_list = ["-- None --"] + self.drv_list
            self.drv2_s.options = self.drv2_list
            self.drv2_s.idx = 0
            return False

    def on_show(self):
        arcade.set_background_color(BG)

    def on_draw(self):
        self.clear()
        arcade.draw_lbwh_rectangle_filled(0, 0, W, H, BG)

        arcade.draw_lbwh_rectangle_filled(0, H-100, W, 100, SF)
        arcade.draw_line(0, H-100, W, H-100, RED, 3)
        arcade.draw_text("F1 PULSE", W//2, H-75, WHITE, 42, anchor_x="center", bold=True, font_name="Arial")
        arcade.draw_text("TELEMETRY VIEWER", W//2, H-95, TX2, 14, anchor_x="center")

        card_x, card_y = W//2-220, H-160
        arcade.draw_lbwh_rectangle_filled(card_x, card_y-320, 440, 340, SF)
        arcade.draw_lbwh_rectangle_outline(card_x, card_y-320, 440, 340, GRID, 1)
        arcade.draw_text("SESSION CONFIG", W//2, card_y+10, WHITE, 16, anchor_x="center", bold=True)
        arcade.draw_line(card_x+10, card_y-5, card_x+430, card_y-5, GRID, 1)

        self.year_s.draw()
        self.gp_s.draw()
        self.stype_s.draw()
        self.drv_s.draw()
        self.drv2_s.draw()

        dl_btn = Button(W//2+20, H-468, 140, 30, "LOAD DRIVERS", CARD, TX, 11)
        dl_btn.draw()
        self._dl_btn = dl_btn

        start_btn = Button(W//2-100, 68, 200, 50, "START", RED, WHITE, 22)
        start_btn.draw()
        self._start_btn = start_btn

        arcade.draw_text(self.status, W//2, 45, TX2, 12, anchor_x="center")
        arcade.draw_text("SPACE=P/P  R=Reset  <-/->=Step  /\\ \\/=Spd  C=Cmp  W=Wea  D=DRS  ESC=Menu", W//2, 20, TX2, 11, anchor_x="center")

        arcade.draw_lbwh_rectangle_filled(50, 126, W-100, 72, SF)
        arcade.draw_lbwh_rectangle_outline(50, 126, W-100, 72, GRID, 1)
        arcade.draw_text("PREVIEW", 70, 175, TX2, 11)
        cmp = f" vs {self.drv2_s.value}" if self.drv2_s.value and self.drv2_s.value != "-- None --" else ""
        info = f"{self.year_s.value} {self.gp_s.value} — {self.stype_s.value} — {self.drv_s.value}{cmp}"
        arcade.draw_text(info, W//2, 160, TX, 20, anchor_x="center", bold=True)
        arcade.draw_text("Press START to view telemetry", W//2, 138, TX2, 13, anchor_x="center")

    def on_mouse_press(self, mx, my, btn, mod):
        if self._start_btn.hit(mx, my):
            self._launch_viewer(); return
        if self._dl_btn.hit(mx, my):
            self.status = "Loading drivers..."
            self._load_drivers()
            self.status = "Drivers loaded"; return
        self.year_s.click(mx, my) or self.gp_s.click(mx, my) or \
        self.stype_s.click(mx, my) or self.drv_s.click(mx, my) or \
        self.drv2_s.click(mx, my)

    def on_key_press(self, key, mod):
        if key == arcade.key.ENTER:
            self._launch_viewer()

    def _launch_viewer(self):
        self.status = f"Loading {self.year_s.value} {self.gp_s.value} {self.stype_s.value}..."
        y, gp, st, drv = self.year_s.value, self.gp_s.value, self.stype_s.value, self.drv_s.value
        drv2 = self.drv2_s.value if self.drv2_s.value and self.drv2_s.value != "-- None --" else None
        v = TelemetryView(self, y, gp, st, drv, drv2)
        v.setup()
        if v.loaded:
            self.window.show_view(v)
        else:
            self.status = f"Failed: {v.status}"

# ── Telemetry View ─────────────────────────────────────────────────────────

class TelemetryView(arcade.View):
    def __init__(self, menu, year, gp, stype, driver, driver2=None):
        super().__init__()
        self.menu = menu
        self.year, self.gp, self.stype, self.driver = year, gp, stype, driver
        self.driver2 = driver2
        self.session = None; self.track = None
        self.car = None; self.car2 = None
        self.trail = Trail(); self.trail2 = Trail()
        self.dash = Dash(); self.dash2 = Dash()
        self.weather = WeatherPanel(TL+10, TB+TH-310, 280, 310)
        self.lap_timer = LapTimer()
        self.frames = []; self.frames2 = []
        self.fi = 0; self.playing = True
        self.loaded = False; self.status = "Loading..."; self.last_t = time.time()
        self.dd = {}; self.dd2 = {}
        self.show_drs = True
        self.show_car2 = driver2 is not None

    def setup(self):
        try:
            self.session = load_session(self.year, self.gp, self.stype)
            self.weather.load(self.session)

            fastest = get_driver_fastest_lap(self.session, self.driver)
            if fastest is None: self.status = f"No fastest lap for {self.driver}"; return
            tel = fastest.get_telemetry().add_distance()
            if tel is None or tel.empty: self.status = "No telemetry"; return

            self.track = Track(tel)
            self.frames = tel.to_dict('records'); self.fi = 0
            info = self.session.get_driver(self.driver)
            tc = hex_rgb(info.get('TeamColor','e10600'))
            self.dd = self._build_driver_dict(self.driver, info, fastest, tc)

            sx, sy = self.track.pos(0)
            self.car = Car(sx, sy, tc, self.driver)
            self.trail.clear()
            self.loaded = True
            self.status = f"{self.driver} Best: {self.dd['lap_time']}"
            self._upd(0)

            # Compare driver
            if self.driver2:
                f2 = get_driver_fastest_lap(self.session, self.driver2)
                if f2 is not None:
                    t2 = f2.get_telemetry().add_distance()
                    if t2 is not None and not t2.empty:
                        self.frames2 = t2.to_dict('records')
                        info2 = self.session.get_driver(self.driver2)
                        tc2 = hex_rgb(info2.get('TeamColor','00d2be'))
                        self.dd2 = self._build_driver_dict(self.driver2, info2, f2, tc2)
                        self.car2 = Car(sx, sy, tc2, self.driver2)
                        self.show_car2 = True

        except Exception as e: self.status = f"Error: {e}"

    def _build_driver_dict(self, code, info, fastest, team_color):
        d = {
            'driver_code': code, 'full_name': info.get('FullName',code),
            'number': int(info.get('DriverNumber',0)), 'team': info.get('TeamName',''),
            'team_color': team_color, 'lap_time': format_timedelta(fastest['LapTime']),
            'lap_number': int(fastest['LapNumber']), 'stint': int(fastest.get('Stint',0)),
            'compound': fastest.get('Compound',''), 'sector_times': {},
        }
        for k in ['Sector1Time','Sector2Time','Sector3Time']:
            v = fastest.get(k)
            sk = f'sector{["1","2","3"][["Sector1Time","Sector2Time","Sector3Time"].index(k)]}'
            if pd.notna(v): d['sector_times'][sk] = v.total_seconds()
            else: d['sector_times'][sk] = None
        return d

    def _upd(self, idx):
        if not self.frames or idx >= len(self.frames): return
        f = self.frames[idx]; d = float(f.get('Distance',0))
        x, y = self.track.pos(d); spd = float(f.get('Speed',0))
        if self.car: self.car.move(x, y); self.car.speed = spd
        self.trail.add(x, y, spd)
        self.dash.update({**self.dd, 'telemetry': {
            'speed': spd, 'throttle': float(f.get('Throttle',0)),
            'brake': float(f.get('Brake',0)), 'gear': int(f.get('nGear',0)),
            'drs': int(f.get('DRS',0)), 'rpm': float(f.get('RPM',0)),
        }})

        # Second driver: find matching distance point
        if self.show_car2 and self.car2 and self.frames2:
            f2_dist = float(f.get('Distance',0))
            f2_idx = min(np.searchsorted(
                [fr.get('Distance',0) for fr in self.frames2], f2_dist
            ), len(self.frames2)-1) if self.frames2 else 0
            if f2_idx < len(self.frames2):
                f2 = self.frames2[f2_idx]
                x2, y2 = self.track.pos(float(f2.get('Distance',0)))
                spd2 = float(f2.get('Speed',0))
                self.car2.move(x2, y2); self.car2.speed = spd2
                self.trail2.add(x2, y2, spd2)
                self.dash2.update({**self.dd2, 'telemetry': {
                    'speed': spd2, 'throttle': float(f2.get('Throttle',0)),
                    'brake': float(f2.get('Brake',0)), 'gear': int(f2.get('nGear',0)),
                    'drs': int(f2.get('DRS',0)), 'rpm': float(f2.get('RPM',0)),
                }})

    def on_show(self):
        arcade.set_background_color(BG)

    def on_draw(self):
        self.clear()
        arcade.draw_lbwh_rectangle_filled(0, 0, W, H, BG)
        arcade.draw_lbwh_rectangle_filled(TL-10, TB-10, TW+20, TH+20, SF)
        arcade.draw_lbwh_rectangle_outline(TL-10, TB-10, TW+20, TH+20, GRID, 1)

        if not self.loaded:
            arcade.draw_text(self.status, W//2, H//2, TX, 18, anchor_x="center", anchor_y="center")
            return

        if self.track:
            self.track.draw_outline((60,60,80), 1)
            self.track.draw_line(0.6)
            if self.show_drs: self.track.draw_drs_zones()

        if self.trail: self.trail.draw()
        if self.trail2: self.trail2.draw()
        if self.track:
            sx, sy = self.track.pos(0)
            arcade.draw_line(sx-5, sy-5, sx+5, sy+5, WHITE, 2)
            arcade.draw_line(sx-5, sy+5, sx+5, sy-5, WHITE, 2)
        if self.car: self.car.draw()
        if self.show_car2 and self.car2: self.car2.draw()
        self.dash.draw()

        self.weather.draw()

        # HUD overlay
        ctrls = [("SPACE","P/P"), ("R","Rst"), ("<- ->","Step"), ("/\\ \\/","Spd"),
                 ("C","Cmp"), ("W","Wea"), ("D","DRS"), ("ESC","Menu")]
        for i, (k, a) in enumerate(ctrls):
            arcade.draw_text(f"[{k}] {a}", 20+i*130, 15, TX2, 11)

        if self.frames:
            t = len(self.frames); p = min(self.fi/t, 1) if t > 0 else 0
            bw, bx = 300, W//2-150
            arcade.draw_lbwh_rectangle_filled(bx, 8, bw, 8, CARD)
            arcade.draw_lbwh_rectangle_filled(bx, 8, bw*p, 8, RED)
            arcade.draw_text(f"{self.fi}/{t}  |  {self.status}", W//2, 22, TX2, 10, anchor_x="center")

        # Progress time
        if self.frames:
            total_d = float(self.frames[-1].get('Distance',1))
            cur_d = float(self.frames[min(self.fi, len(self.frames)-1)].get('Distance',0))
            pct = cur_d / total_d * 100 if total_d > 0 else 0
            arcade.draw_text(f"{pct:.1f}%", TL+TW-10, TB+TH-10, TX2, 10, anchor_x="right")

        arcade.draw_lbwh_rectangle_filled(0, H-30, W, 30, SF)
        cmp = f" + {self.driver2}" if self.show_car2 else ""
        arcade.draw_text(f"{self.year} {self.gp} | {self.stype} | {self.driver}{cmp}", 15, H-24, TX2, 11)
        arcade.draw_text(f"x{TIME_SCALE:.1f}", W-60, H-24, TX2, 11)

    def on_key_press(self, key, mod):
        global TIME_SCALE
        if key == arcade.key.SPACE: self.playing = not self.playing
        elif key == arcade.key.R:
            self.fi = 0; self.trail.clear(); self.trail2.clear(); self._upd(0)
        elif key == arcade.key.RIGHT: self.fi = min(self.fi+30, len(self.frames)-1); self._upd(self.fi)
        elif key == arcade.key.LEFT: self.fi = max(self.fi-30, 0); self._upd(self.fi)
        elif key == arcade.key.UP: TIME_SCALE = min(3.0, TIME_SCALE+0.25)
        elif key == arcade.key.DOWN: TIME_SCALE = max(0.1, TIME_SCALE-0.25)
        elif key == arcade.key.ESCAPE: self.window.show_view(self.menu)
        elif key == arcade.key.D: self.show_drs = not self.show_drs
        elif key == arcade.key.C:
            if self.driver2 and self.frames2:
                self.show_car2 = not self.show_car2
        elif key == arcade.key.W: self.weather.toggle()

    def on_update(self, dt):
        if not self.loaded or not self.playing or not self.frames: return
        now = time.time(); ddt = now-self.last_t; self.last_t = now
        self.fi = min(self.fi+TIME_SCALE*FPS*ddt, len(self.frames)-1)
        if self.fi >= len(self.frames)-1:
            self.fi = 0; self.trail.clear(); self.trail2.clear()
        self._upd(int(self.fi))
        if self.car: self.car.update_pulse(dt)
        if self.car2: self.car2.update_pulse(dt)

# ── Entry ──────────────────────────────────────────────────────────────────

def main():
    try:
        print("F1 Pulse starting... (look for the Arcade window)")
        win = arcade.Window(W, H, TITLE)
        win.set_location(50, 50)
        win.show_view(MenuView())
        win.flip()
        arcade.run()
    except Exception as e:
        print(f"F1 Pulse failed to start: {e}")
        import traceback
        traceback.print_exc()
        input("Press Enter to exit...")

if __name__ == "__main__":
    main()
