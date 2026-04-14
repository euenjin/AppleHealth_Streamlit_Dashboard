import plotly.express as px
import streamlit as st
from health_data import apply_dashboard_theme, load_saved_data


st.set_page_config(
    page_title="Apple Health Personal Dashboard",
    layout="wide",
    initial_sidebar_state="expanded",
)
apply_dashboard_theme()

st.title("Apple Health Personal Dashboard")
st.caption("A personal Apple Watch and Apple Health dashboard built around your own export.")

daily, heart_rate, workouts, metadata = load_saved_data()

if daily.empty:
    st.info(
        "No Apple Health data has been imported yet. Open the `Sync Apple Health` page in the sidebar "
        "to upload your Apple Health ZIP export and sync this dashboard to your data."
    )
    st.stop()

latest_day = daily.sort_values("date").iloc[-1]
avg_resting_hr = daily.loc[daily["resting_heart_rate"] > 0, "resting_heart_rate"].mean()
avg_resting_hr_label = "N/A" if avg_resting_hr != avg_resting_hr else f"{avg_resting_hr:.1f} bpm"

col1, col2, col3, col4 = st.columns(4)
col1.metric("Tracked Days", f"{len(daily):,}")
col2.metric("Latest Steps", f"{latest_day['steps']:,.0f}")
col3.metric("Average Resting HR", avg_resting_hr_label)
col4.metric("Workouts", f"{len(workouts):,}")

st.markdown("### Dashboard Pages")
page_col1, page_col2, page_col3 = st.columns(3)
page_col1.markdown(
    "**Daily Trends**  \nReview your daily steps, heart-rate trends, distance, and exercise minutes."
)
page_col2.markdown(
    "**Workouts**  \nReview workout sessions and the history imported from Apple Health."
)
page_col3.markdown(
    "**Sync Apple Health**  \nUpload a fresh Apple Health ZIP export whenever you want to sync your data."
)

st.markdown("### Snapshot of Recent Data")
preview_col1, preview_col2 = st.columns((3, 2))

with preview_col1:
    recent_steps = daily.sort_values("date").tail(30)
    fig = px.line(
        recent_steps,
        x="date",
        y=["steps", "exercise_minutes"],
        markers=True,
        labels={"date": "Date", "value": "Daily total", "variable": "Metric"},
        title="Last 30 Days of Activity",
    )
    fig.update_layout(
        margin=dict(l=20, r=20, t=60, b=20),
        height=320,
        plot_bgcolor="white",
        paper_bgcolor="white",
    )
    st.plotly_chart(fig, use_container_width=True)

with preview_col2:
    latest_preview = daily.sort_values("date", ascending=False).head(8).copy()
    latest_preview["date"] = latest_preview["date"].dt.strftime("%Y-%m-%d")
    st.dataframe(latest_preview, use_container_width=True, hide_index=True)

st.markdown("### Import Summary")
st.write(f"Last import: {metadata.get('imported_at', 'Unknown')}")
st.write(f"Sources found: {', '.join(metadata.get('sources', [])) or 'Unknown'}")
