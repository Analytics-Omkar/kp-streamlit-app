# 🗑️ Feeder Point Performance Intelligence Dashboard

An interactive Streamlit dashboard for analysing secondary waste collection trip performance across 18 sub-wards of Pune Municipal Corporation (Jan–Feb 2026).

---

## 📋 Requirements

| Requirement | Detail |
|---|---|
| Python | 3.8 or above |
| Data file | `Omkar_FeederData_Summary_Sheet.xlsx` (sheet: `Final Analysis`) |
| Libraries | `streamlit`, `pandas`, `numpy`, `plotly`, `openpyxl` |

---

## ⚙️ Installation

**1. Clone or download the project folder**

**2. Install dependencies**
```bash
pip install streamlit pandas numpy plotly openpyxl
```

**3. Place the Excel data file in the same folder as `feeder_dashboard.py`**

```
your-folder/
│
├── feeder_dashboard.py
└── Omkar_FeederData_Summary_Sheet.xlsx
```

---

## ▶️ Running the Dashboard

```bash
cd path/to/your-folder
streamlit run feeder_dashboard.py
```

The dashboard will open automatically at **http://localhost:8501** in your browser.

---

## 🗂️ Data File Requirements

The Excel file must have a sheet named **`Final Analysis`** with at least these columns:

| Column | Description |
|---|---|
| `Trip Status` | Row type — rows with `TOTALS` are excluded |
| `Sub-Ward` | Name of the sub-ward |
| `Feeder Name` | Name of the feeder point |
| `Type of Waste` | `Dry`, `Wet`, or `Both` |
| `Coordinator Name` | Assigned coordinator |
| `Start Time ` | Scheduled start time (note trailing space) |
| `On-Time Trips` | Count of on-time trips |
| `Delayed Trips` | Count of delayed trips |
| `Trips Didn't Happen` | Count of missed trips |
| `Latitude` / `Longitude` | GPS coordinates (valid Pune range used for filtering) |
| Date columns | Daily trip log columns with `datetime` headers (year = 2026) |

---

## 📊 Dashboard Sections

### Section A — Key Performance Indicators
Six KPI cards showing total feeders, total trip-days, on-time rate, delayed rate, missed trips, and completion rate. Includes a Jan vs Feb month-on-month delta indicator.

### Section B — Trip Status & Performance Distributions
- Donut chart of overall On Time / Delayed / Missed split
- Stacked horizontal bar chart comparing all sub-wards
- Daily time-series line chart for the selected date range

### Section D — Comparative Feeder Point Analysis
- Top 10 best performing feeder points (bar chart)
- Top 10 worst performing feeder points (bar chart)
- Dry vs Wet on-time % grouped bar chart by sub-ward with a 70% target line

### Section E — Temporal Patterns & Scheduling Analysis
- Day-of-week stacked bar chart (Mon–Sat)
- Scheduled start hour vs trip status bar chart
- Weekly on-time % heatmap (Sub-Ward × Week)

### 🚨 Top 5 Problematic Feeder Points
Auto-generated alert cards for the 5 lowest performing feeders, flagged as **CRITICAL** (<40% on-time) or **HIGH RISK**.

### 🧠 Policy Intelligence — 12 Data-Backed Insights
Expandable insight cards covering worst/best feeders, wet vs dry gap, missed trip hotspots, delay-prone hours, week-on-week trends, Sunday coverage gaps, and more — each with a short-term operational recommendation and a long-term policy recommendation.

### 📋 Feeder Point Data Table
Sortable, colour-coded summary table for all feeder points with download buttons for:
- `feeder_summary.csv` — aggregated feeder-level stats
- `daily_trip_log.csv` — full daily trip log for the selected filters

---

## 🎛️ Sidebar Filters

All sections respond dynamically to these filters:

| Filter | Options |
|---|---|
| Date Range | Any range within Jan–Feb 2026 |
| Sub-Ward | One or more of the 18 sub-wards |
| Waste Type | Dry, Wet, Both |
| Feeder Points | Individual feeder selection within chosen sub-wards |

---

## 📁 Output Files (downloadable from dashboard)

| File | Contents |
|---|---|
| `feeder_summary.csv` | Aggregated on-time %, miss %, trip counts per feeder |
| `daily_trip_log.csv` | Daily trip status log with date, sub-ward, feeder, waste type, day of week, week number |

---

## 🔧 Notes

- **Sunday trips** are excluded from all analysis as they are not recorded in the source data.
- A feeder point must have **≥ 5 total trip-days** to appear in comparative charts (to avoid noise from sparse data).
- GPS coordinates outside the valid Pune range (lat 18.3–18.8, lon 73.5–74.2) are treated as missing.
- On-time tolerance window is **±30 minutes** from the scheduled start time.

---

## 🏛️ Context

**Project:** Pune Municipal Corporation — Secondary Waste Collection Monitoring  
**Period:** January – February 2026  
**Coverage:** 18 Sub-Wards | Dry & Wet Waste Streams  
**Purpose:** Operational performance review, route optimisation, and policy planning
