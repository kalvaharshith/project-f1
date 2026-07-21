# 🏎️ F1 Pulse — Formula 1 Race Analytics Platform

An interactive data analytics platform and portfolio project built using **Python**, **FastF1 3.8**, and **Streamlit**. Designed to demonstrate end-to-end data analyst skills: data pipeline design, feature engineering, statistical modeling, custom metric calculation, and production-ready interactive dashboard deployment.

---

## 🌟 Key Features & Portfolio Showcase

| Component | Technical Depth | Analytical Value |
|:---|:---|:---|
| **Season Standings Tracker** | Aggregated season stats & points progression lines | Identifies constructors momentum and driver consistency |
| **Race & Stint Analysis** | Complete tire compound strategy mapping & stint length details | Visualizes actual racing strategies and team choices |
| **Driver vs Driver Face-Off** | Statistical hypothesis tests (t-tests), H2H scorecards | Determines if qualifying/race gaps are statistically significant |
| **Telemetry Explorer** | 100Hz telemetry data streams, synchronized speed/throttle charts | Locates exact track coordinates where speed is gained/lost |
| **Strategy Lab Simulator** | Ordinary Least Squares (OLS) linear regressions on tire wear rates | Simulates custom race strategies to calculate total race times |

---

## 🛠️ Advanced Feature Engineering

F1 Pulse moves beyond basic descriptive statistics by implementing custom F1-specific data science metrics:
1. **Tire Degradation Rate ($seconds/lap$):** Calculated using simple linear regression (scipy stats) over individual tire stints (excluding pit outlaps and safety car periods). The regression slope indicates how much time a driver loses per lap on a specific compound.
2. **Driver DNA Radar Score:** Maps drivers on a 6-axis polar grid scoring qualifying speed, race pace median relative to field, consistency variance, start gains, racecraft overtaking, and tire management.
3. **Qualifying Delta Significance Test:** Runs a one-sample t-test on teammate qualifying gaps across the season. If the $p$-value $< 0.05$, the model verifies that the performance gap is statistically significant rather than noise.

---

## 📂 Project Structure

```
d:\project f1\
├── README.md                          # Professional GitHub-ready documentation
├── requirements.txt                   # Project dependencies
├── setup_cache.py                     # Initial caching & verification script
│
├── src/                               # Core Python analysis package
│   ├── __init__.py
│   ├── data_loader.py                 # FastF1 interface (caching & preprocessing)
│   ├── feature_engineering.py         # Advanced F1 metrics (deg rates, DNA ratings)
│   ├── visualizations.py              # Consistent matplotlib F1-theme plotting
│   └── utils.py                       # Lap-time cleaners and F1 constants
│
├── notebooks/                         # Execution scripts for static exports
│   ├── 01_race_pace_analysis.py       # Stints & lap distribution heatmaps
│   ├── 02_qualifying_battle.py        # Teammate season qualifying gaps
│   ├── 03_telemetry_deep_dive.py      # Synced telemetry speed overlay
│   ├── 04_tire_strategy_optimizer.py  # Pit stops and stint timelines
│   ├── 05_season_overview.py          # Standings and points heatmap
│   └── 06_driver_vs_driver.py         # Head-to-head radar & scoreboard
│
├── dashboard/                         # Streamlit Interactive Web Application
│   ├── app.py                         # Application homepage
│   ├── styles/
│   │   └── theme.css                  # Custom F1 glassmorphism dark theme
│   ├── components/
│   │   ├── charts.py                  # Plotly interactive chart builders
│   │   ├── metrics.py                 # Infographic scoreboards & KPI cards
│   │   └── filters.py                 # Multi-level cascading filter selectors
│   └── pages/
│       ├── 1_🏠_Season_Overview.py    # Points progression & team standing
│       ├── 2_🏁_Race_Analysis.py      # Stint timeline & classification
│       ├── 3_⚔️_Driver_vs_Driver.py    # Donut charts & t-test pace delta
│       ├── 4_📡_Telemetry_Explorer.py  # 2D coordinates track speed map
│       └── 5_🔧_Strategy_Lab.py       # Interactive strategy optimizer
│
└── output/                            # High-DPI matplotlib static charts
```

---

## ⚡ Setup & Installation

### 1. Clone the repository and navigate to the directory
```bash
cd "d:\project f1"
```

### 2. Install dependencies
```bash
pip install -r requirements.txt
```

### 3. Initialize the cache directory
Run the cache configuration script. This creates a local directory named `cache/` to speed up future session data loading:
```bash
python setup_cache.py
```

### 4. Run static analysis scripts (optional)
Generate high-DPI charts (saved to `output/`):
```bash
python notebooks/01_race_pace_analysis.py
python notebooks/06_driver_vs_driver.py
```

### 5. Launch the Interactive Dashboard
To interact with the interactive Plotly maps, strategy simulator, and H2H scoreboards:
```bash
streamlit run dashboard/app.py
```

---

## 📈 Tech Stack

- **Data Access:** `FastF1 3.8.x` (Official F1 telemetry & schedules API)
- **Data Manipulation:** `Pandas`, `Numpy`
- **Statistical Modeling:** `SciPy` (Linear regression & significance testing)
- **Data Visualization:** `Plotly`, `Matplotlib`, `Seaborn`
- **Dashboard Framework:** `Streamlit`
