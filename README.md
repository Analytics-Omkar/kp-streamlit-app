# 🗑️ Feeder Point Performance Intelligence Dashboard

> **Secondary Waste Collection Analytics | Dry & Wet | Jan–Feb 2026 | Pune Municipal Corporation**  
> Built for transport planners, waste operations managers, and public policy analysts.

---

## 📌 Overview

This Streamlit dashboard provides an end-to-end analytical view of **feeder point trip performance** across 18 sub-wards in Pune. It transforms raw trip-level data into operational intelligence — surfacing inefficiencies, missed collections, delay patterns, and policy-ready recommendations.

| Metric | Value |
|---|---|
| Data Period | January 2026 – February 2026 |
| Total Feeder Rows | 2,040 |
| Sub-Wards Covered | 18 |
| Waste Streams | Dry, Wet, Both |
| Total Trip-Days Analyzed | ~104,000+ |
| On-Time Threshold | ±30 minutes from scheduled time |

---

## 🗂️ Project Structure

```
📁 your-project-folder/
│
├── feeder_dashboard.py                    ← Main Streamlit app
├── Omkar_FeederData_Summary_Sheet.xlsx    ← Source data (required)
└── README.md                              ← This file
```

> ⚠️ Both `feeder_dashboard.py` and the `.xlsx` file **must be in the same folder**.

---

## ⚙️ Requirements

### Python Version
Python 3.8 or higher recommended.

### Dependencies

```bash
pip install streamlit pandas plotly pydeck openpyxl
```

| Package | Purpose |
|---|---|
| `streamlit` | Dashboard framework |
| `pandas` | Data loading and transformation |
| `plotly` | Interactive charts and visualizations |
| `pydeck` | GIS map rendering (Mapbox) |
| `openpyxl` | Reading `.xlsx` files |

---

## 🚀 Running the Dashboard

**Step 1 — Clone or download the project files**

**Step 2 — Install dependencies**
```bash
pip install streamlit pandas plotly pydeck openpyxl
```

**Step 3 — Navigate to the project folder**
```bash
cd /path/to/your-project-folder
```

**Step 4 — Launch the app**
```bash
streamlit run feeder_dashboard.py
```

**Step 5 — Open in browser**  
Streamlit will automatically open `http://localhost:8501` in your browser.

---

## 🧭 Dashboard Sections

### 📊 Section A — KPI Summary Cards
Six top-row metric cards showing:
- Total Feeder Points and Trip-Days
- On-Time Rate (%) with Jan→Feb delta indicator
- Delayed Trip Rate (%)
- Missed Trips count and percentage
- Overall Completion Rate (%)

Color coding: 🟢 Green = healthy | 🟡 Orange = warning | 🔴 Red = critical

---

### 📈 Section B — Trip Status & Performance Distributions
- **Donut chart** — System-wide on-time / delayed / missed split
- **Stacked horizontal bar** — Per sub-ward status breakdown, sorted by on-time rate
- **Daily time-series line chart** — Volume trends across Jan–Feb 2026, highlighting anomalies

---

### 🗺️ Section C — GIS Feeder Point Map
Interactive PyDeck scatter map plotting all feeder points with:
- **Color** = On-time rate (green → red gradient)
- **Size** = Trip volume
- **Hover tooltips** = Feeder name, sub-ward, on-time %, missed %, waste type

> Coordinates are validated for Pune's bounding box (18.3–18.8°N, 73.5–74.2°E). Points outside this range are excluded.

---

### 📊 Section D — Comparative Analysis
- **Top 10 best performing** feeder points (bar chart)
- **Top 10 worst performing** feeder points (bar chart)
- **Dry vs Wet comparison** — On-time % grouped by sub-ward with a 70% target reference line

---

### 📉 Section E — Temporal Patterns
- **Day-of-week stacked bar** — Trip status volume by weekday
- **Scheduled start hour bar** — Delay patterns by hour of day
- **Sub-Ward × Week heatmap** — On-time % matrix to track degradation and recovery

---

### 🚨 Alert Section — Top 5 Problematic Feeder Points
Auto-generated alerts for the 5 worst-performing feeder points, tagged as CRITICAL or HIGH RISK with on-time rate, missed trip %, and sub-ward.

---

### 🧠 Policy Intelligence — 12 Data-Backed Insights
Each insight is:
- Derived from actual feeder-level data (not generic)
- Paired with an **Operational recommendation** (short-term, actionable)
- Paired with a **Policy recommendation** (long-term, structural)

Insights cover: worst/best performers, wet vs dry gap, missed trip clusters, scheduling conflicts, week-on-week trends, coordinator accountability, GPS data gaps, Sunday coverage, and more.

---

### 📋 Data Table & Downloads
- Sortable, color-coded feeder summary table
- **Download Feeder Summary CSV** — aggregated on-time, delayed, missed per feeder
- **Download Daily Trip Log CSV** — full day-level trip status export

---

## 🔧 Sidebar Filters

All charts and KPIs respond dynamically to:

| Filter | Options |
|---|---|
| Date Range | Any range within Jan–Feb 2026 |
| Sub-Ward | Multi-select across 18 sub-wards |
| Waste Type | Dry, Wet, Both |
| Feeder Points | Multi-select within chosen sub-wards |

---

## 🔄 Adapting for a New Dataset

To use this dashboard with a different Excel file:

### 1. Sheet name
The app reads from a sheet named `Final Analysis`. Rename your sheet or update this line in `feeder_dashboard.py`:
```python
df = pd.read_excel(filepath, sheet_name="Final Analysis")
```

### 2. Required columns
Your dataset must include these columns (or be renamed to match):

| Column | Description |
|---|---|
| `Sub-Ward` | Geographic grouping |
| `Feeder Name` | Name of the feeder point |
| `Type of Waste` | Dry / Wet / Both |
| `Latitude`, `Longitude` | GPS coordinates |
| `Start Time ` | Scheduled start (time format) |
| `On-Time Trips` | Pre-computed count |
| `Delayed Trips` | Pre-computed count |
| `Trips Didn't Happen` | Pre-computed count |
| `Coordinator Name` | Assigned coordinator |
| Date columns (e.g. `2026-01-01`) | Daily actual arrival times |

### 3. Coordinate bounding box
Update the Pune-specific lat/lon validation for your city:
```python
mask_lat = df["Latitude"].between(18.3, 18.8)   # ← change for your city
mask_lon = df["Longitude"].between(73.5, 74.2)   # ← change for your city
```

### 4. On-time threshold
The default tolerance window is ±30 minutes. To change it, find this line in `load_data`:
```python
status = "On Time" if abs(diff_min) <= 30 else "Delayed"
#                                         ^^^ change this value
```

### 5. Data file path
Update the path constant at the top of the app:
```python
DATA_PATH = "Omkar_FeederData_Summary_Sheet.xlsx"  # ← replace with your filename
```

---

## 🗺️ Map Note (PyDeck / Mapbox)

The GIS map uses PyDeck's default Mapbox tile. If tiles don't render, you can set a free Mapbox token:
```bash
export MAPBOX_API_KEY="your_token_here"
```
Or change the map style in the code to a non-Mapbox option:
```python
map_style="mapbox://styles/mapbox/dark-v10"
# Replace with: map_style=None  (uses default OpenStreetMap)
```

---

## 🐛 Troubleshooting

| Problem | Fix |
|---|---|
| `FileNotFoundError` | Ensure the `.xlsx` file is in the same folder as the `.py` file |
| Map not rendering | Set a Mapbox API key or switch `map_style=None` |
| Blank charts after filtering | Selections may have no data — try widening your date range or filters |
| Slow load on first run | Normal — data is cached after first load; subsequent filter changes are fast |
| `ModuleNotFoundError` | Run `pip install streamlit pandas plotly pydeck openpyxl` |

---

## 📐 Design Decisions

- **30-minute on-time window** — aligned with dataset's own Trip Status classification logic
- **Sunday exclusion** — Sundays are marked in raw data and excluded from performance rates
- **Midnight / blank cells** treated as "Trip Didn't Happen" per the dataset's own assumption log
- **Both Waste** feeders are included in Dry + Wet totals where applicable
- **Minimum 5 trip-days** filter applied to feeder comparison charts to avoid statistical noise

---

## 📄 License & Usage

This dashboard was built for operational and policy use by municipal waste management teams. Please ensure source data is handled per applicable data privacy and municipal governance guidelines.

---

*Built with ❤️ for city operations | Streamlit + Plotly + PyDeck*
