import pandas as pd
import plotly.express as px
import streamlit as st

from health_data import apply_dashboard_theme, load_saved_data


st.set_page_config(page_title="Participant Detail", layout="wide")
apply_dashboard_theme()
st.title("Workouts")
st.caption("Workout sessions imported from Apple Health.")

daily, heart_rate, workouts, metadata = load_saved_data()
if workouts.empty:
    st.info("No workouts were found in your imported data yet. Re-import your Apple Health export if needed.")
    st.stop()

workouts = workouts.sort_values("start").copy()
workouts["date"] = workouts["start"].dt.date

filter_col1, filter_col2 = st.columns(2)
with filter_col1:
    workout_types = ["All workout types"] + sorted(workouts["workout_type"].dropna().unique().tolist())
    selected_type = st.selectbox("Workout type", options=workout_types)
with filter_col2:
    workout_dates = workouts["date"]
    selected_range = st.slider(
        "Date range",
        min_value=workout_dates.min(),
        max_value=workout_dates.max(),
        value=(workout_dates.min(), workout_dates.max()),
    )

filtered_workouts = workouts[
    (workouts["date"] >= selected_range[0]) & (workouts["date"] <= selected_range[1])
].copy()
if selected_type != "All workout types":
    filtered_workouts = filtered_workouts[filtered_workouts["workout_type"] == selected_type]

profile_col1, profile_col2, profile_col3, profile_col4 = st.columns(4)
profile_col1.metric("Workouts", f"{len(filtered_workouts):,}")
profile_col2.metric("Minutes", f"{filtered_workouts['duration_minutes'].sum():,.0f}")
profile_col3.metric("Calories", f"{filtered_workouts['energy_burned_kcal'].sum():,.0f} kcal")
profile_col4.metric("Distance", f"{filtered_workouts['distance_km'].sum():,.1f} km")

chart_col1, chart_col2 = st.columns(2)

with chart_col1:
    type_summary = (
        filtered_workouts.groupby("workout_type", as_index=False)
        .size()
        .rename(columns={"size": "count"})
        .sort_values("count", ascending=False)
    )
    fig_steps = px.bar(
        type_summary,
        x="workout_type",
        y="count",
        title="Workout Types",
        labels={"workout_type": "Workout type", "count": "Sessions"},
    )
    fig_steps.update_traces(marker_color="#567c8d")
    fig_steps.update_layout(
        height=340,
        margin=dict(l=20, r=20, t=60, b=20),
        plot_bgcolor="white",
        paper_bgcolor="white",
        xaxis_tickangle=-25,
    )
    st.plotly_chart(fig_steps, use_container_width=True)

with chart_col2:
    minutes_by_day = filtered_workouts.groupby("date", as_index=False)["duration_minutes"].sum()
    fig_hr = px.bar(
        minutes_by_day,
        x="date",
        y="duration_minutes",
        labels={"date": "Date", "duration_minutes": "Minutes"},
        title="Workout Minutes by Day",
    )
    fig_hr.update_traces(marker_color="#d96c48")
    fig_hr.update_layout(
        height=340,
        margin=dict(l=20, r=20, t=60, b=20),
        plot_bgcolor="white",
        paper_bgcolor="white",
    )
    st.plotly_chart(fig_hr, use_container_width=True)

st.markdown("### Workout Log")
session_table = filtered_workouts.loc[
    :,
    ["start", "end", "workout_type", "duration_minutes", "energy_burned_kcal", "distance_km", "source_name"],
].copy()
session_table["start"] = session_table["start"].dt.strftime("%Y-%m-%d %H:%M")
session_table["end"] = session_table["end"].dt.strftime("%Y-%m-%d %H:%M")
session_table["duration_minutes"] = session_table["duration_minutes"].round(1)
session_table["energy_burned_kcal"] = session_table["energy_burned_kcal"].round(1)
session_table["distance_km"] = session_table["distance_km"].round(2)
st.dataframe(session_table, use_container_width=True, hide_index=True)
