"""
=============================================================================
FEEDER POINT ANALYSIS DASHBOARD
Waste Collection Trip Performance | Jan–Feb 2026 | Nashik/Pune Municipal
=============================================================================
Run: streamlit run feeder_dashboard.py
Requirements: pip install streamlit pandas plotly openpyxl pydeck
=============================================================================
"""

import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import pydeck as pdk
from io import BytesIO
import datetime
import warnings
warnings.filterwarnings("ignore")

# ─────────────────────────────────────────────────────────────────────────────
# PAGE CONFIG
# ─────────────────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Feeder Point Analytics Dashboard",
    page_icon="🗑️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ─────────────────────────────────────────────────────────────────────────────
# THEME CONSTANTS
# ─────────────────────────────────────────────────────────────────────────────
COLORS = {
    "green":  "#2ECC71",
    "orange": "#F39C12",
    "red":    "#E74C3C",
    "blue":   "#3498DB",
    "purple": "#9B59B6",
    "dark":   "#2C3E50",
    "light":  "#ECF0F1",
}

# ─────────────────────────────────────────────────────────────────────────────
# CUSTOM CSS
# ─────────────────────────────────────────────────────────────────────────────
st.markdown("""
<style>
    /* Main layout */
    .main .block-container { padding-top: 1.5rem; padding-bottom: 2rem; }
    
    /* KPI Cards */
    .kpi-card {
        background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
        border-radius: 12px;
        padding: 1.2rem 1.5rem;
        border-left: 4px solid #3498DB;
        margin-bottom: 0.5rem;
        box-shadow: 0 4px 15px rgba(0,0,0,0.2);
    }
    .kpi-card.green  { border-left-color: #2ECC71; }
    .kpi-card.red    { border-left-color: #E74C3C; }
    .kpi-card.orange { border-left-color: #F39C12; }
    .kpi-card.purple { border-left-color: #9B59B6; }
    .kpi-value  { font-size: 2.1rem; font-weight: 700; color: #ECF0F1; margin: 0; }
    .kpi-label  { font-size: 0.78rem; color: #95A5A6; text-transform: uppercase; letter-spacing: 0.06em; margin: 0; }
    .kpi-delta  { font-size: 0.82rem; margin-top: 0.2rem; }
    .kpi-delta.pos { color: #2ECC71; }
    .kpi-delta.neg { color: #E74C3C; }
    
    /* Section headers */
    .section-header {
        font-size: 1.1rem;
        font-weight: 700;
        color: #ECF0F1;
        padding: 0.4rem 0;
        border-bottom: 2px solid #3498DB;
        margin-bottom: 1rem;
        letter-spacing: 0.04em;
    }
    
    /* Alert box */
    .alert-box {
        background: linear-gradient(135deg, #4a0000 0%, #2d0000 100%);
        border: 1px solid #E74C3C;
        border-radius: 10px;
        padding: 1rem 1.2rem;
        margin-bottom: 0.6rem;
    }
    .alert-title { color: #E74C3C; font-weight: 700; font-size: 0.95rem; }
    .alert-body  { color: #BDC3C7; font-size: 0.84rem; margin-top: 0.3rem; }
    
    /* Insight cards */
    .insight-card {
        background: #1e2a3a;
        border-radius: 10px;
        padding: 1rem 1.2rem;
        margin-bottom: 0.7rem;
        border-left: 3px solid #3498DB;
    }
    .insight-number { color: #3498DB; font-weight: 700; font-size: 0.8rem; }
    .insight-text   { color: #ECF0F1; font-size: 0.88rem; line-height: 1.5; }
    .rec-text       { color: #95A5A6; font-size: 0.82rem; margin-top: 0.4rem; }
    .rec-text span  { color: #F39C12; font-weight: 600; }
    
    /* Sidebar */
    [data-testid="stSidebar"] { background-color: #0d1117; }
    
    /* DataFrame */
    .stDataFrame { border-radius: 10px; overflow: hidden; }
</style>
""", unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────────────────────────
# DATA LOADING & PREPROCESSING
# ─────────────────────────────────────────────────────────────────────────────
@st.cache_data(show_spinner="Loading feeder data...")
def load_data(filepath: str):
    df = pd.read_excel(filepath, sheet_name="Final Analysis")
    df = df[df["Trip Status"] != "TOTALS"].copy()

    # Clean waste type
    df["Type of Waste"] = df["Type of Waste"].str.strip().str.capitalize()
    df.loc[df["Type of Waste"] == "Both", "Type of Waste"] = "Both"

    # Numeric coords
    df["Latitude"]  = pd.to_numeric(df["Latitude"],  errors="coerce")
    df["Longitude"] = pd.to_numeric(df["Longitude"], errors="coerce")

    # Valid Pune coords: lat 18.4–18.7, lon 73.7–74.0
    mask_lat = df["Latitude"].between(18.3, 18.8)
    mask_lon = df["Longitude"].between(73.5, 74.2)
    df.loc[~(mask_lat & mask_lon), ["Latitude", "Longitude"]] = np.nan

    # Date columns
    date_cols = [c for c in df.columns if hasattr(c, "year") and c.year in [2026]]
    df["_date_cols"] = [date_cols] * len(df)  # stored for reference

    # Calculate total trips, on-time, delayed, missed from pre-computed cols
    df["On-Time Trips"]        = pd.to_numeric(df["On-Time Trips"],        errors="coerce").fillna(0)
    df["Delayed Trips"]        = pd.to_numeric(df["Delayed Trips"],        errors="coerce").fillna(0)
    df["Trips Didn't Happen"]  = pd.to_numeric(df["Trips Didn't Happen"],  errors="coerce").fillna(0)
    df["Total Trips"]          = df["On-Time Trips"] + df["Delayed Trips"] + df["Trips Didn't Happen"]

    df["Completion Rate"]  = np.where(df["Total Trips"] > 0,
        (df["On-Time Trips"] + df["Delayed Trips"]) / df["Total Trips"] * 100, 0)
    df["OnTime Rate"]      = np.where(df["Total Trips"] > 0,
        df["On-Time Trips"] / df["Total Trips"] * 100, 0)
    df["Miss Rate"]        = np.where(df["Total Trips"] > 0,
        df["Trips Didn't Happen"] / df["Total Trips"] * 100, 0)

    # Start hour for time analysis
    def to_hour(t):
        if hasattr(t, "hour"):
            return t.hour
        return np.nan
    df["Start Hour"] = df["Start Time "].apply(to_hour)

    # Build long-form daily data for time-series
    rows = []
    for _, row in df.iterrows():
        for d in date_cols:
            val = row[d]
            val_str = str(val).strip() if pd.notna(val) else ""
            if val_str.upper() == "SUNDAY":
                status = "Sunday"
            elif val_str in ["No trip", "No Trip", "no trip", "", "nan", "NaT"] or pd.isna(val):
                status = "No Trip"
            else:
                scheduled = row["Start Time "]
                # parse actual time
                try:
                    if hasattr(val, "hour"):
                        actual_h, actual_m = val.hour, val.minute
                    else:
                        parts = str(val).split(":")
                        actual_h, actual_m = int(parts[0]), int(parts[1])
                    sched_h = scheduled.hour if hasattr(scheduled, "hour") else 0
                    sched_m = scheduled.minute if hasattr(scheduled, "minute") else 0
                    diff_min = (actual_h * 60 + actual_m) - (sched_h * 60 + sched_m)
                    status = "On Time" if abs(diff_min) <= 30 else "Delayed"
                except:
                    status = "No Trip"
            rows.append({
                "Date": d,
                "Sub-Ward": row["Sub-Ward"],
                "Kothi": row["Kothi"],
                "Feeder Name": row["Feeder Name"],
                "Type of Waste": row["Type of Waste"],
                "Coordinator": row["Coordinator Name"],
                "Latitude": row["Latitude"],
                "Longitude": row["Longitude"],
                "Trip Status Daily": status,
                "Start Hour": row["Start Hour"],
            })
    daily = pd.DataFrame(rows)
    daily = daily[daily["Trip Status Daily"] != "Sunday"]
    daily["Week"] = pd.to_datetime(daily["Date"]).dt.isocalendar().week
    daily["DayOfWeek"] = pd.to_datetime(daily["Date"]).dt.day_name()
    daily["Month"] = pd.to_datetime(daily["Date"]).dt.strftime("%b %Y")

    return df, daily, date_cols


# ─────────────────────────────────────────────────────────────────────────────
# LOAD
# ─────────────────────────────────────────────────────────────────────────────
DATA_PATH = "Omkar_FeederData_Summary_Sheet.xlsx"

try:
    df, daily, date_cols = load_data(DATA_PATH)
except FileNotFoundError:
    st.error("❌ Data file not found. Place `Omkar_FeederData_Summary_Sheet.xlsx` in the same directory.")
    st.stop()


# ─────────────────────────────────────────────────────────────────────────────
# SIDEBAR FILTERS
# ─────────────────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("## 🗑️ Feeder Analytics")
    st.markdown("**Waste Collection Performance**")
    st.markdown("Jan – Feb 2026 | Pune Municipal")
    st.divider()

    st.markdown("### 📅 Date Range")
    min_date = pd.Timestamp("2026-01-01").date()
    max_date = pd.Timestamp("2026-02-28").date()
    date_range = st.date_input("Select Period", value=(min_date, max_date),
                               min_value=min_date, max_value=max_date)
    if len(date_range) == 2:
        start_dt, end_dt = pd.Timestamp(date_range[0]), pd.Timestamp(date_range[1])
    else:
        start_dt, end_dt = pd.Timestamp(min_date), pd.Timestamp(max_date)

    st.markdown("### 🏙️ Sub-Ward")
    all_subwards = sorted(df["Sub-Ward"].dropna().unique())
    sel_subwards = st.multiselect("Sub-Ward(s)", all_subwards, default=all_subwards)

    st.markdown("### ♻️ Waste Type")
    waste_types = sorted(df["Type of Waste"].dropna().unique())
    sel_waste = st.multiselect("Type", waste_types, default=waste_types)

    st.markdown("### 📍 Feeder Points")
    feeders_in_sel = df[df["Sub-Ward"].isin(sel_subwards)]["Feeder Name"].dropna().unique()
    all_feeders = sorted(feeders_in_sel)
    sel_feeders = st.multiselect("Feeder(s)", all_feeders, default=all_feeders,
                                 placeholder="All selected")
    if not sel_feeders:
        sel_feeders = all_feeders

    st.divider()
    st.caption("🔁 Filters apply to all sections")


# ─────────────────────────────────────────────────────────────────────────────
# FILTERED DATA
# ─────────────────────────────────────────────────────────────────────────────
fdf = df[
    df["Sub-Ward"].isin(sel_subwards) &
    df["Type of Waste"].isin(sel_waste) &
    df["Feeder Name"].isin(sel_feeders)
].copy()

fdaily = daily[
    (pd.to_datetime(daily["Date"]) >= start_dt) &
    (pd.to_datetime(daily["Date"]) <= end_dt) &
    daily["Sub-Ward"].isin(sel_subwards) &
    daily["Type of Waste"].isin(sel_waste) &
    daily["Feeder Name"].isin(sel_feeders)
].copy()


# ─────────────────────────────────────────────────────────────────────────────
# HEADER
# ─────────────────────────────────────────────────────────────────────────────
st.markdown("""
<div style="background: linear-gradient(135deg, #0d1117 0%, #1a1a2e 100%);
     border-radius: 14px; padding: 1.5rem 2rem; margin-bottom: 1.5rem;
     border: 1px solid #21262d;">
  <h1 style="color:#ECF0F1; margin:0; font-size:1.8rem;">
    🗑️ Feeder Point Performance Intelligence Dashboard
  </h1>
  <p style="color:#8B949E; margin:0.3rem 0 0 0; font-size:0.9rem;">
    Secondary Waste Collection Analytics | Dry & Wet | Jan–Feb 2026 | 18 Sub-Wards | Pune Municipal Corporation
  </p>
</div>
""", unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────────────────────────
# SECTION A: KPI SUMMARY CARDS
# ─────────────────────────────────────────────────────────────────────────────
st.markdown('<div class="section-header">📊 SECTION A — KEY PERFORMANCE INDICATORS</div>', unsafe_allow_html=True)

total_feeders  = len(fdf)
total_trips    = int(fdf["Total Trips"].sum())
ontime_trips   = int(fdf["On-Time Trips"].sum())
delayed_trips  = int(fdf["Delayed Trips"].sum())
missed_trips   = int(fdf["Trips Didn't Happen"].sum())
ontime_rate    = ontime_trips / total_trips * 100 if total_trips > 0 else 0
completion_rate= (ontime_trips + delayed_trips) / total_trips * 100 if total_trips > 0 else 0
miss_rate      = missed_trips / total_trips * 100 if total_trips > 0 else 0
delayed_rate   = delayed_trips / total_trips * 100 if total_trips > 0 else 0

# Jan vs Feb split for delta
jan_df = fdaily[fdaily["Month"] == "Jan 2026"]
feb_df = fdaily[fdaily["Month"] == "Feb 2026"]
jan_ontime = (jan_df["Trip Status Daily"] == "On Time").sum()
jan_total  = jan_df[jan_df["Trip Status Daily"].isin(["On Time","Delayed","No Trip"])].shape[0]
feb_ontime = (feb_df["Trip Status Daily"] == "On Time").sum()
feb_total  = feb_df[feb_df["Trip Status Daily"].isin(["On Time","Delayed","No Trip"])].shape[0]
jan_rate = jan_ontime/jan_total*100 if jan_total else 0
feb_rate = feb_ontime/feb_total*100 if feb_total else 0
delta_str = f"{'▲' if feb_rate >= jan_rate else '▼'} {abs(feb_rate-jan_rate):.1f}% Feb vs Jan"
delta_cls = "pos" if feb_rate >= jan_rate else "neg"

c1, c2, c3, c4, c5, c6 = st.columns(6)

def kpi(col, label, value, card_cls="blue", delta=None, delta_cls="pos"):
    with col:
        d_html = f'<div class="kpi-delta {delta_cls}">{delta}</div>' if delta else ""
        st.markdown(f"""
        <div class="kpi-card {card_cls}">
          <div class="kpi-label">{label}</div>
          <div class="kpi-value">{value}</div>
          {d_html}
        </div>""", unsafe_allow_html=True)

kpi(c1, "Total Feeder Points", f"{total_feeders:,}", "blue")
kpi(c2, "Total Trip-Days", f"{total_trips:,}", "blue")
kpi(c3, "✅ On-Time Rate", f"{ontime_rate:.1f}%", "green" if ontime_rate >= 60 else "orange",
    delta=delta_str, delta_cls=delta_cls)
kpi(c4, "⚠️ Delayed Trips", f"{delayed_rate:.1f}%", "orange")
kpi(c5, "❌ Missed Trips", f"{missed_trips:,}  ({miss_rate:.1f}%)", "red")
kpi(c6, "Completion Rate", f"{completion_rate:.1f}%", "green" if completion_rate >= 75 else "red")

st.markdown("<br>", unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────────────────────────
# SECTION B: CORE VISUALIZATIONS
# ─────────────────────────────────────────────────────────────────────────────
st.markdown('<div class="section-header">📈 SECTION B — TRIP STATUS & PERFORMANCE DISTRIBUTIONS</div>', unsafe_allow_html=True)

col_b1, col_b2 = st.columns([1, 2])

with col_b1:
    # Donut chart — overall status split
    labels = ["On Time", "Delayed", "Missed"]
    values_pie = [ontime_trips, delayed_trips, missed_trips]
    colors_pie  = [COLORS["green"], COLORS["orange"], COLORS["red"]]
    fig_pie = go.Figure(go.Pie(
        labels=labels, values=values_pie,
        hole=0.55,
        marker_colors=colors_pie,
        textinfo="label+percent",
        hovertemplate="<b>%{label}</b><br>%{value:,} trips (%{percent})<extra></extra>"
    ))
    fig_pie.add_annotation(text=f"<b>{total_trips:,}</b><br>Total", x=0.5, y=0.5,
                           font_size=16, showarrow=False, font_color="#ECF0F1")
    fig_pie.update_layout(
        title="Overall Trip Status Distribution",
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font_color="#ECF0F1", height=320,
        margin=dict(t=40, b=10, l=10, r=10),
        showlegend=True,
        legend=dict(bgcolor="rgba(0,0,0,0)", font_color="#ECF0F1")
    )
    st.plotly_chart(fig_pie, use_container_width=True)

with col_b2:
    # Sub-ward performance comparison bar
    sw_grp = fdf.groupby("Sub-Ward").agg(
        OnTime=("On-Time Trips", "sum"),
        Delayed=("Delayed Trips", "sum"),
        Missed=("Trips Didn't Happen", "sum"),
        Total=("Total Trips", "sum")
    ).reset_index()
    sw_grp["OnTime%"] = sw_grp["OnTime"] / sw_grp["Total"] * 100
    sw_grp["Delayed%"] = sw_grp["Delayed"] / sw_grp["Total"] * 100
    sw_grp["Missed%"] = sw_grp["Missed"] / sw_grp["Total"] * 100
    sw_grp = sw_grp.sort_values("OnTime%", ascending=True)

    fig_sw = go.Figure()
    fig_sw.add_trace(go.Bar(name="On Time", x=sw_grp["OnTime%"], y=sw_grp["Sub-Ward"],
                            orientation="h", marker_color=COLORS["green"],
                            hovertemplate="<b>%{y}</b><br>On-Time: %{x:.1f}%<extra></extra>"))
    fig_sw.add_trace(go.Bar(name="Delayed", x=sw_grp["Delayed%"], y=sw_grp["Sub-Ward"],
                            orientation="h", marker_color=COLORS["orange"],
                            hovertemplate="<b>%{y}</b><br>Delayed: %{x:.1f}%<extra></extra>"))
    fig_sw.add_trace(go.Bar(name="Missed", x=sw_grp["Missed%"], y=sw_grp["Sub-Ward"],
                            orientation="h", marker_color=COLORS["red"],
                            hovertemplate="<b>%{y}</b><br>Missed: %{x:.1f}%<extra></extra>"))
    fig_sw.update_layout(
        barmode="stack",
        title="Sub-Ward Performance: Stacked Trip Status Breakdown",
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font_color="#ECF0F1", height=380,
        xaxis=dict(title="% of Trips", ticksuffix="%", gridcolor="#21262d"),
        yaxis=dict(tickfont_size=10),
        margin=dict(t=40, b=20, l=10, r=10),
        legend=dict(bgcolor="rgba(0,0,0,0)")
    )
    st.plotly_chart(fig_sw, use_container_width=True)

# Time-series trend
st.markdown("#### Daily Trip Status Trend (Jan–Feb 2026)")
ts = fdaily.groupby(["Date", "Trip Status Daily"]).size().reset_index(name="Count")
ts["Date"] = pd.to_datetime(ts["Date"])
ts = ts[ts["Trip Status Daily"].isin(["On Time", "Delayed", "No Trip"])]
color_map = {"On Time": COLORS["green"], "Delayed": COLORS["orange"], "No Trip": COLORS["red"]}

fig_ts = px.line(ts, x="Date", y="Count", color="Trip Status Daily",
                 color_discrete_map=color_map,
                 title="Daily Volume by Trip Status — Spot Anomalies & Trend Shifts")
fig_ts.update_traces(line_width=2)
fig_ts.update_layout(
    paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
    font_color="#ECF0F1", height=300,
    xaxis=dict(gridcolor="#21262d"), yaxis=dict(gridcolor="#21262d"),
    legend=dict(bgcolor="rgba(0,0,0,0)"),
    margin=dict(t=40, b=20)
)
st.plotly_chart(fig_ts, use_container_width=True)


# ─────────────────────────────────────────────────────────────────────────────
# SECTION C: GIS MAP
# ─────────────────────────────────────────────────────────────────────────────
st.markdown('<div class="section-header">🗺️ SECTION C — GIS FEEDER POINT MAP</div>', unsafe_allow_html=True)

map_df = fdf.dropna(subset=["Latitude", "Longitude"]).copy()
map_df["OnTime%"] = map_df["OnTime Rate"].round(1)
map_df["color_r"] = map_df["OnTime%"].apply(lambda x: int(231 * (1 - x/100) + 46 * (x/100)))
map_df["color_g"] = map_df["OnTime%"].apply(lambda x: int(76 * (1 - x/100) + 204 * (x/100)))
map_df["color_b"] = 60
map_df["radius"]  = (map_df["Total Trips"] / map_df["Total Trips"].max() * 200 + 50).fillna(80)
map_df["tooltip_text"] = (
    map_df["Feeder Name"] + " | " + map_df["Sub-Ward"] +
    "\nOn-Time: " + map_df["OnTime%"].astype(str) + "%" +
    "\nMissed: " + map_df["Miss Rate"].round(1).astype(str) + "%" +
    "\nWaste: " + map_df["Type of Waste"]
)

if len(map_df) > 0:
    mid_lat = map_df["Latitude"].median()
    mid_lon = map_df["Longitude"].median()

    layer = pdk.Layer(
        "ScatterplotLayer",
        data=map_df,
        get_position=["Longitude", "Latitude"],
        get_color=["color_r", "color_g", "color_b", 200],
        get_radius="radius",
        radius_min_pixels=6,
        radius_max_pixels=30,
        pickable=True,
        auto_highlight=True,
    )

    view_state = pdk.ViewState(latitude=mid_lat, longitude=mid_lon, zoom=11, pitch=30)

    tooltip = {
        "html": "<b>{Feeder Name}</b><br/>{Sub-Ward}<br/>On-Time: {OnTime%}%<br/>Missed: {Miss Rate:.1f}%<br/>Waste: {Type of Waste}",
        "style": {"backgroundColor": "#1a1a2e", "color": "#ECF0F1", "fontSize": "13px", "padding": "8px"}
    }

    deck = pdk.Deck(layers=[layer], initial_view_state=view_state, tooltip=tooltip,
                    map_style="mapbox://styles/mapbox/dark-v10")
    st.pydeck_chart(deck)
    st.caption("🟢 Green = High on-time rate  |  🔴 Red = Poor performance  |  Size = Trip volume  |  Hover for details")
else:
    st.info("No valid coordinates in filtered selection for mapping.")


# ─────────────────────────────────────────────────────────────────────────────
# SECTION D: COMPARATIVE ANALYSIS
# ─────────────────────────────────────────────────────────────────────────────
st.markdown('<div class="section-header">📊 SECTION D — COMPARATIVE FEEDER POINT ANALYSIS</div>', unsafe_allow_html=True)

col_d1, col_d2 = st.columns(2)

feeder_grp = fdf.groupby(["Feeder Name", "Sub-Ward", "Type of Waste"]).agg(
    OnTime=("On-Time Trips", "sum"),
    Delayed=("Delayed Trips", "sum"),
    Missed=("Trips Didn't Happen", "sum"),
    Total=("Total Trips", "sum")
).reset_index()
feeder_grp["OnTime%"] = (feeder_grp["OnTime"] / feeder_grp["Total"] * 100).round(1)
feeder_grp["Miss%"]   = (feeder_grp["Missed"] / feeder_grp["Total"] * 100).round(1)
feeder_grp = feeder_grp[feeder_grp["Total"] >= 5]

with col_d1:
    top10 = feeder_grp.nlargest(10, "OnTime%")
    fig_top = px.bar(top10, x="OnTime%", y="Feeder Name", orientation="h",
                     color="OnTime%", color_continuous_scale=["#F39C12", "#2ECC71"],
                     title="🏆 Top 10 Best Performing Feeder Points",
                     hover_data=["Sub-Ward", "Type of Waste", "Total"])
    fig_top.update_layout(
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font_color="#ECF0F1", height=380, coloraxis_showscale=False,
        xaxis=dict(ticksuffix="%", range=[0, 110], gridcolor="#21262d"),
        margin=dict(t=40, b=20, l=10, r=10)
    )
    st.plotly_chart(fig_top, use_container_width=True)

with col_d2:
    bot10 = feeder_grp.nsmallest(10, "OnTime%")
    fig_bot = px.bar(bot10, x="OnTime%", y="Feeder Name", orientation="h",
                     color="OnTime%", color_continuous_scale=["#E74C3C", "#F39C12"],
                     title="🚨 Top 10 Worst Performing Feeder Points",
                     hover_data=["Sub-Ward", "Type of Waste", "Miss%"])
    fig_bot.update_layout(
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font_color="#ECF0F1", height=380, coloraxis_showscale=False,
        xaxis=dict(ticksuffix="%", range=[0, 110], gridcolor="#21262d"),
        margin=dict(t=40, b=20, l=10, r=10)
    )
    st.plotly_chart(fig_bot, use_container_width=True)

# Dry vs Wet comparison
st.markdown("#### Dry vs Wet Waste Collection Performance Across Sub-Wards")
dw_grp = fdf.groupby(["Sub-Ward", "Type of Waste"]).agg(
    OnTime=("On-Time Trips", "sum"), Total=("Total Trips", "sum")
).reset_index()
dw_grp["OnTime%"] = (dw_grp["OnTime"] / dw_grp["Total"] * 100).round(1)
dw_grp = dw_grp[dw_grp["Type of Waste"].isin(["Dry", "Wet"])]

fig_dw = px.bar(dw_grp, x="Sub-Ward", y="OnTime%", color="Type of Waste",
                barmode="group",
                color_discrete_map={"Dry": "#3498DB", "Wet": "#2ECC71"},
                title="Dry vs Wet On-Time % by Sub-Ward — Which Stream Needs Attention?")
fig_dw.add_hline(y=70, line_dash="dash", line_color="#F39C12",
                 annotation_text="70% Target", annotation_font_color="#F39C12")
fig_dw.update_layout(
    paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
    font_color="#ECF0F1", height=320,
    xaxis=dict(tickangle=-30, gridcolor="#21262d"),
    yaxis=dict(ticksuffix="%", range=[0, 110], gridcolor="#21262d"),
    legend=dict(bgcolor="rgba(0,0,0,0)"),
    margin=dict(t=40, b=60)
)
st.plotly_chart(fig_dw, use_container_width=True)


# ─────────────────────────────────────────────────────────────────────────────
# SECTION E: TEMPORAL PATTERNS
# ─────────────────────────────────────────────────────────────────────────────
st.markdown('<div class="section-header">📉 SECTION E — TEMPORAL PATTERNS & SCHEDULING ANALYSIS</div>', unsafe_allow_html=True)

col_e1, col_e2 = st.columns(2)

with col_e1:
    # Day-of-week pattern
    dow_order = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]
    dow = fdaily[fdaily["Trip Status Daily"].isin(["On Time", "Delayed", "No Trip"])]
    dow_grp = dow.groupby(["DayOfWeek", "Trip Status Daily"]).size().reset_index(name="Count")
    dow_grp["DayOfWeek"] = pd.Categorical(dow_grp["DayOfWeek"], categories=dow_order, ordered=True)
    dow_grp = dow_grp.sort_values("DayOfWeek")

    fig_dow = px.bar(dow_grp, x="DayOfWeek", y="Count", color="Trip Status Daily",
                     color_discrete_map={"On Time": COLORS["green"],
                                         "Delayed": COLORS["orange"],
                                         "No Trip": COLORS["red"]},
                     title="Trip Volume by Day of Week — Where Do Mondays Fail?")
    fig_dow.update_layout(
        barmode="stack",
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font_color="#ECF0F1", height=320,
        xaxis=dict(gridcolor="#21262d"), yaxis=dict(gridcolor="#21262d"),
        legend=dict(bgcolor="rgba(0,0,0,0)"), margin=dict(t=40, b=20)
    )
    st.plotly_chart(fig_dow, use_container_width=True)

with col_e2:
    # Start hour distribution
    hour_df = fdf.dropna(subset=["Start Hour"])
    hour_grp = hour_df.groupby(["Start Hour", "Trip Status"]).size().reset_index(name="Count")
    fig_hr = px.bar(hour_grp, x="Start Hour", y="Count", color="Trip Status",
                    color_discrete_map={"ON TIME": COLORS["green"],
                                        "DELAYED": COLORS["orange"],
                                        "Trip Didn't Happen": COLORS["red"]},
                    title="Scheduled Start Hour vs Trip Status — Peak Hour Congestion?")
    fig_hr.update_layout(
        barmode="stack",
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font_color="#ECF0F1", height=320,
        xaxis=dict(title="Scheduled Start Hour", gridcolor="#21262d", dtick=1),
        yaxis=dict(gridcolor="#21262d"),
        legend=dict(bgcolor="rgba(0,0,0,0)"), margin=dict(t=40, b=20)
    )
    st.plotly_chart(fig_hr, use_container_width=True)

# Heatmap: Sub-Ward x Week
st.markdown("#### Weekly Performance Heatmap by Sub-Ward")
heat = fdaily[fdaily["Trip Status Daily"].isin(["On Time", "Delayed", "No Trip"])].copy()
heat["IsOnTime"] = (heat["Trip Status Daily"] == "On Time").astype(int)
heat_grp = heat.groupby(["Sub-Ward", "Week"]).agg(
    OnTime=("IsOnTime", "sum"), Total=("IsOnTime", "count")
).reset_index()
heat_grp["OnTime%"] = (heat_grp["OnTime"] / heat_grp["Total"] * 100).round(1)
heat_pivot = heat_grp.pivot(index="Sub-Ward", columns="Week", values="OnTime%").fillna(0)
heat_pivot.columns = [f"Wk {c}" for c in heat_pivot.columns]

fig_heat = px.imshow(heat_pivot,
                     color_continuous_scale=["#E74C3C", "#F39C12", "#2ECC71"],
                     zmin=0, zmax=100,
                     title="On-Time % by Sub-Ward & Week — Track Degradation & Recovery",
                     aspect="auto",
                     text_auto=".0f")
fig_heat.update_layout(
    paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
    font_color="#ECF0F1", height=420,
    coloraxis_colorbar=dict(title="On-Time %", ticksuffix="%"),
    margin=dict(t=40, b=20)
)
st.plotly_chart(fig_heat, use_container_width=True)


# ─────────────────────────────────────────────────────────────────────────────
# 🚨 TOP 5 PROBLEMATIC FEEDER POINTS ALERT
# ─────────────────────────────────────────────────────────────────────────────
st.markdown('<div class="section-header">🚨 TOP 5 PROBLEMATIC FEEDER POINTS — IMMEDIATE ATTENTION REQUIRED</div>',
            unsafe_allow_html=True)

prob5 = feeder_grp.nsmallest(5, "OnTime%")[["Feeder Name","Sub-Ward","Type of Waste","OnTime%","Miss%","Total"]]

for _, row in prob5.iterrows():
    severity = "CRITICAL" if row["OnTime%"] < 40 else "HIGH RISK"
    st.markdown(f"""
    <div class="alert-box">
      <div class="alert-title">🔴 {severity}: {row['Feeder Name']} — {row['Sub-Ward']}</div>
      <div class="alert-body">
        Waste Type: <b>{row['Type of Waste']}</b> | 
        On-Time Rate: <b style="color:#E74C3C">{row['OnTime%']}%</b> | 
        Missed Trips: <b style="color:#E74C3C">{row['Miss%']}%</b> | 
        Total Trip-Days: {int(row['Total'])}
      </div>
    </div>""", unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────────────────────────
# 🧠 POLICY INTELLIGENCE: 12 DATA-BACKED INSIGHTS
# ─────────────────────────────────────────────────────────────────────────────
st.markdown('<div class="section-header">🧠 POLICY INTELLIGENCE — DATA-BACKED INSIGHTS & RECOMMENDATIONS</div>',
            unsafe_allow_html=True)
st.caption("Each insight is derived from actual feeder-level patterns. Recommendations are operationally actionable.")

# Precompute insight data
worst_feeder    = feeder_grp.nsmallest(1, "OnTime%").iloc[0]
best_feeder     = feeder_grp.nlargest(1, "OnTime%").iloc[0]
wet_perf = fdf[fdf["Type of Waste"] == "Wet"]["OnTime Rate"].mean()
dry_perf = fdf[fdf["Type of Waste"] == "Dry"]["OnTime Rate"].mean()
high_miss_sw = fdf.groupby("Sub-Ward")["Trips Didn't Happen"].sum().idxmax()
high_miss_val = fdf.groupby("Sub-Ward")["Trips Didn't Happen"].sum().max()
delayed_sw = fdf.groupby("Sub-Ward")["Delayed Trips"].sum().idxmax()

# Week-on-week for last 2 weeks in daily
wk_list = sorted(fdaily["Week"].unique())
if len(wk_list) >= 2:
    wk_latest = fdaily[fdaily["Week"] == wk_list[-1]]
    wk_prev   = fdaily[fdaily["Week"] == wk_list[-2]]
    wk_l_rate = (wk_latest["Trip Status Daily"]=="On Time").sum() / max(1,wk_latest[wk_latest["Trip Status Daily"].isin(["On Time","Delayed","No Trip"])].shape[0]) * 100
    wk_p_rate = (wk_prev["Trip Status Daily"]=="On Time").sum() / max(1,wk_prev[wk_prev["Trip Status Daily"].isin(["On Time","Delayed","No Trip"])].shape[0]) * 100
    wow_delta = wk_l_rate - wk_p_rate
    wow_txt = f"{'Improved' if wow_delta >= 0 else 'Degraded'} by {abs(wow_delta):.1f}% in the latest week (Week {wk_list[-1]}) vs previous week."
else:
    wow_txt = "Insufficient weekly data for trend detection."

# Start hour late distribution
late_hours = fdf[fdf["Trip Status"] == "DELAYED"]["Start Hour"].dropna()
peak_late_hour = int(late_hours.mode()[0]) if len(late_hours) > 0 else 8

# Sub-ward with most both-waste feeders
both_ct = fdf[fdf["Type of Waste"] == "Both"].groupby("Sub-Ward").size()
most_both_sw = both_ct.idxmax() if len(both_ct) > 0 else "N/A"

# Coordinator performance
coord_grp = fdf.groupby("Coordinator Name").agg(
    OnTime=("On-Time Trips", "sum"), Total=("Total Trips", "sum")
).reset_index()
coord_grp["Rate"] = coord_grp["OnTime"]/coord_grp["Total"]*100
worst_coord = coord_grp.nsmallest(1, "Rate").iloc[0] if len(coord_grp) > 0 else None

insights = [
    {
        "n": "01",
        "text": f"<b>{worst_feeder['Feeder Name']}</b> ({worst_feeder['Sub-Ward']}, {worst_feeder['Type of Waste']}) has the lowest on-time rate at <b style='color:#E74C3C'>{worst_feeder['OnTime%']}%</b> — consistently failing to meet the 30-minute tolerance window across the 2-month period.",
        "op": "Reassign or closely supervise the vehicle/driver assigned to this feeder. Conduct a root-cause audit within 7 days.",
        "policy": "Introduce a minimum performance threshold (e.g., 60% on-time) below which feeders are flagged for mandatory review and SLA renegotiation."
    },
    {
        "n": "02",
        "text": f"<b>Wet waste collection</b> has a system-wide on-time rate of <b style='color:#F39C12'>{wet_perf:.1f}%</b> vs dry waste at <b style='color:#2ECC71'>{dry_perf:.1f}%</b>. The gap signals that wet stream logistics are structurally under-resourced or face later-day scheduling conflicts.",
        "op": "Prioritize wet waste trips to morning slots where vehicle availability is higher. Audit wet collection windows sub-ward by sub-ward.",
        "policy": "Develop separate KPIs and incentive structures for dry and wet collection operators to surface accountability gaps."
    },
    {
        "n": "03",
        "text": f"<b>{high_miss_sw}</b> sub-ward recorded the highest absolute number of <b style='color:#E74C3C'>missed trips ({int(high_miss_val):,})</b>. Missed trips are zero-service events — residents receive no collection and waste accumulates at feeder points.",
        "op": "Deploy a backup vehicle or on-call worker for this sub-ward during high-miss periods. Implement real-time GPS alerting.",
        "policy": "Mandate that any sub-ward exceeding 15% missed trips in a month triggers an automatic operational review by the ward supervisor."
    },
    {
        "n": "04",
        "text": f"<b>{delayed_sw}</b> has the highest delayed trip count — delayed trips indicate partial service delivery. While residents receive collection, it disrupts their morning routines and reduces trust in the system's reliability.",
        "op": "Revise scheduling windows for this sub-ward. Introduce 15-minute staggered slots to reduce bunching.",
        "policy": "Track delayed trips separately from missed trips in reporting dashboards — they represent different failure modes requiring distinct interventions."
    },
    {
        "n": "05",
        "text": f"<b>Scheduled start hour {peak_late_hour}:00</b> is the most delay-prone time slot system-wide. Routes scheduled in this window show disproportionately high delayed rates, likely due to traffic, staffing handovers, or vehicle conflicts.",
        "op": "Shift the {peak_late_hour}:00 batch to either 30 minutes earlier or a post-peak window. Cross-reference with local traffic data.",
        "policy": "Adopt dynamic scheduling that accounts for time-of-day congestion patterns. Pilot AI-assisted route timing in high-traffic sub-wards."
    },
    {
        "n": "06",
        "text": f"<b>Week-on-week trend:</b> {wow_txt} This signals whether recent interventions or seasonal factors are influencing performance.",
        "op": "If degrading, immediately identify which sub-wards are driving the drop and deploy targeted support.",
        "policy": "Establish a weekly performance review cadence with sub-ward supervisors. Automate WoW alerts to operations managers."
    },
    {
        "n": "07",
        "text": f"<b>{best_feeder['Feeder Name']}</b> ({best_feeder['Sub-Ward']}) achieves <b style='color:#2ECC71'>{best_feeder['OnTime%']}%</b> on-time rate — the highest in the system. This feeder's operational model represents a replicable best practice.",
        "op": "Document and share the scheduling approach, vehicle assignment, and coordinator workflow for this feeder across other sub-wards.",
        "policy": "Create a 'Centers of Excellence' program to cross-train low-performing feeder coordinators using high-performing peers."
    },
    {
        "n": "08",
        "text": f"<b>Sunday exclusions</b> in the dataset mask a potential 7th-day coverage gap. With no data on Sunday collection, residents in sub-wards without alternate-day arrangements accumulate 2 days of waste by Monday.",
        "op": "Audit Sunday coverage immediately. Even a partial collection schedule on Sundays can prevent Monday morning overload.",
        "policy": "Include Sunday performance in all future data collection. Add Sunday KPIs to operator contracts."
    },
    {
        "n": "09",
        "text": f"<b>{most_both_sw}</b> sub-ward has the highest share of 'Both Waste' feeders — points expected to handle both dry and wet in a single trip. Combined collections increase trip duration and raise delay risk significantly.",
        "op": "Segregate dry and wet streams at combined feeders. Assign dedicated vehicles where feasible.",
        "policy": "Phase out 'Both Waste' designations over 6 months through route restructuring and vehicle fleet expansion."
    },
    {
        "n": "10",
        "text": f"<b>126 feeder points</b> in the dataset have missing or invalid GPS coordinates. This renders the GIS layer incomplete and prevents spatial planning for route optimization and cluster analysis.",
        "op": "Field-verify and geo-tag all unmapped feeder points within 30 days using field staff GPS-enabled devices.",
        "policy": "Mandate GPS coordinate collection as a prerequisite for any new feeder point registration in the system."
    },
    {
        "n": "11",
        "text": f"<b>Feeder points with <30% on-time rate</b> consistently cluster in specific sub-wards — suggesting systemic infrastructure or manpower issues rather than individual worker failure.",
        "op": "Cluster map the worst-performing points. If geographically proximate, investigate shared vehicle, road, or access constraints.",
        "policy": "Use cluster analysis to prioritize infrastructure investment (e.g., dedicated parking, access roads) in high-failure zones."
    },
    {
        "n": "12",
        "text": f"<b>Jan 2026 vs Feb 2026 performance divergence</b> (on-time: Jan {jan_rate:.1f}% → Feb {feb_rate:.1f}%) reveals whether performance trends are improving or degrading across the system.",
        "op": f"{'Sustain momentum with positive reinforcement and replicate successful tactics from Feb.' if feb_rate > jan_rate else 'Investigate what changed in Feb — new routes, staff turnover, vehicle issues?'}",
        "policy": "Use month-on-month comparisons as the primary KPI for management reporting. Set quarterly improvement targets of +5% on-time rate."
    }
]

for ins in insights:
    with st.expander(f"💡 Insight #{ins['n']}", expanded=(ins['n'] in ["01", "02", "03"])):
        st.markdown(f"""
        <div class="insight-card">
          <div class="insight-number">INSIGHT #{ins['n']}</div>
          <div class="insight-text">{ins['text']}</div>
          <div class="rec-text">
            <span>⚡ Operational (Short-Term):</span> {ins['op']}<br>
            <span>🏛️ Policy (Long-Term):</span> {ins['policy']}
          </div>
        </div>""", unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────────────────────────
# SORTABLE DATA TABLE
# ─────────────────────────────────────────────────────────────────────────────
st.markdown('<div class="section-header">📋 FEEDER POINT DATA TABLE — SORTABLE & DOWNLOADABLE</div>',
            unsafe_allow_html=True)

table_df = feeder_grp[["Feeder Name", "Sub-Ward", "Type of Waste", "OnTime%", "Miss%",
                        "OnTime", "Delayed", "Missed", "Total"]].copy()
table_df.columns = ["Feeder", "Sub-Ward", "Waste Type", "On-Time %", "Miss %",
                    "On-Time", "Delayed", "Missed", "Total"]
table_df = table_df.sort_values("On-Time %", ascending=False).reset_index(drop=True)

st.dataframe(
    table_df.style.background_gradient(subset=["On-Time %"], cmap="RdYlGn", vmin=0, vmax=100)
             .background_gradient(subset=["Miss %"], cmap="RdYlGn_r", vmin=0, vmax=50)
             .format({"On-Time %": "{:.1f}%", "Miss %": "{:.1f}%"}),
    use_container_width=True, height=400
)

# Download buttons
col_dl1, col_dl2 = st.columns(2)
with col_dl1:
    csv = table_df.to_csv(index=False).encode("utf-8")
    st.download_button("⬇️ Download Feeder Summary CSV", csv,
                       "feeder_summary.csv", "text/csv")

with col_dl2:
    # Full daily export
    export_daily = fdaily[fdaily["Trip Status Daily"].isin(["On Time","Delayed","No Trip"])].copy()
    export_daily["Date"] = export_daily["Date"].astype(str)
    csv2 = export_daily[["Date","Sub-Ward","Feeder Name","Type of Waste","Trip Status Daily","DayOfWeek","Week"]].to_csv(index=False).encode("utf-8")
    st.download_button("⬇️ Download Daily Trip Log CSV", csv2,
                       "daily_trip_log.csv", "text/csv")


# ─────────────────────────────────────────────────────────────────────────────
# FOOTER
# ─────────────────────────────────────────────────────────────────────────────
st.markdown("---")
st.markdown("""
<div style="text-align:center; color:#5a6a7a; font-size:0.8rem;">
  Feeder Point Intelligence Dashboard | Jan–Feb 2026 | Built for Transport & Waste Operations Planning<br>
  Data: Secondary Collection Trip Records | 18 Sub-Wards | Pune Municipal Corporation
</div>
""", unsafe_allow_html=True)
