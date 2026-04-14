import pandas as pd
import plotly.express as px
import streamlit as st

from health_data import apply_dashboard_theme, load_saved_data


st.set_page_config(page_title="Study Overview", layout="wide")
apply_dashboard_theme()
st.title("Daily Trends")
st.caption("Your Apple Health activity patterns over time.")

daily, heart_rate, workouts, metadata = load_saved_data()
if daily.empty:
    st.info("No Apple Health data has been imported yet. Open the Sync page to upload your export.")
    st.stop()

min_date = daily["date"].min().date()
max_date = daily["date"].max().date()

filter_col1, filter_col2 = st.columns(2)
with filter_col1:
    default_start = max(min_date, (daily["date"].max() - pd.Timedelta(days=29)).date())
    start_date = st.date_input("Start date", value=default_start, min_value=min_date, max_value=max_date)
with filter_col2:
    end_date = st.date_input("End date", value=max_date, min_value=min_date, max_value=max_date)

if start_date > end_date:
    st.error("Start date must be on or before end date.")
    st.stop()

daily_filtered = daily[daily["date"].between(pd.Timestamp(start_date), pd.Timestamp(end_date))].copy()
heart_rate_filtered = heart_rate[
    heart_rate["datetime"].between(pd.Timestamp(start_date), pd.Timestamp(end_date) + pd.Timedelta(days=1))
].copy()

col1, col2, col3, col4 = st.columns(4)
avg_resting_hr = daily_filtered.loc[daily_filtered["resting_heart_rate"] > 0, "resting_heart_rate"].mean()
col1.metric("Average Daily Steps", f"{daily_filtered['steps'].mean():,.0f}")
col2.metric("Average Resting HR", "N/A" if avg_resting_hr != avg_resting_hr else f"{avg_resting_hr:.1f} bpm")
col3.metric("Exercise Minutes", f"{daily_filtered['exercise_minutes'].sum():,.0f}")
col4.metric("Distance", f"{daily_filtered['walking_running_distance_km'].sum():,.1f} km")

chart_col1, chart_col2 = st.columns(2)

with chart_col1:
    fig_steps = px.line(
        daily_filtered,
        x="date",
        y="steps",
        markers=True,
        labels={"date": "Date", "steps": "Steps"},
        title="Daily Steps Over Time",
    )
    fig_steps.update_traces(line_color="#1f6f78", marker_color="#1f6f78")
    fig_steps.update_layout(height=360, margin=dict(l=20, r=20, t=60, b=20), plot_bgcolor="white", paper_bgcolor="white")
    st.plotly_chart(fig_steps, use_container_width=True)

with chart_col2:
    fig_activity = px.line(
        daily_filtered,
        x="date",
        y=["exercise_minutes", "walking_running_distance_km"],
        markers=True,
        labels={"date": "Date", "value": "Daily total", "variable": "Metric"},
        title="Exercise Minutes and Distance",
    )
    fig_activity.update_layout(height=360, margin=dict(l=20, r=20, t=60, b=20), plot_bgcolor="white", paper_bgcolor="white")
    st.plotly_chart(fig_activity, use_container_width=True)

chart_col3, chart_col4 = st.columns(2)

with chart_col3:
    resting = daily_filtered[daily_filtered["resting_heart_rate"] > 0].copy()
    if not resting.empty:
        fig_rest = px.line(
            resting,
            x="date",
            y="resting_heart_rate",
            markers=True,
            labels={"date": "Date", "resting_heart_rate": "Resting heart rate (bpm)"},
            title="Resting Heart Rate",
        )
        fig_rest.update_traces(line_color="#d96c48", marker_color="#d96c48")
        fig_rest.update_layout(height=360, margin=dict(l=20, r=20, t=60, b=20), plot_bgcolor="white", paper_bgcolor="white")
        st.plotly_chart(fig_rest, use_container_width=True)

with chart_col4:
    if not heart_rate_filtered.empty:
        heart_rate_filtered["date"] = heart_rate_filtered["datetime"].dt.date
        day_options = sorted(heart_rate_filtered["date"].unique())
        selected_day = st.selectbox("Intraday heart rate date", options=day_options, index=len(day_options) - 1)
        intraday = heart_rate_filtered[heart_rate_filtered["date"] == selected_day].copy()
        fig_intraday = px.line(
            intraday,
            x="datetime",
            y="heart_rate",
            title=f"Heart Rate Samples on {selected_day}",
            labels={"datetime": "Time", "heart_rate": "BPM"},
        )
        fig_intraday.update_traces(line_color="#375a7f")
        fig_intraday.update_layout(height=360, margin=dict(l=20, r=20, t=60, b=20), plot_bgcolor="white", paper_bgcolor="white")
        st.plotly_chart(fig_intraday, use_container_width=True)

st.markdown("### Daily Data")
display = daily_filtered.copy()
display["date"] = display["date"].dt.strftime("%Y-%m-%d")
st.dataframe(display, use_container_width=True, hide_index=True)
