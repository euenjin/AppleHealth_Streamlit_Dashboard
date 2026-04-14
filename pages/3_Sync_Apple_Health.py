import streamlit as st

from health_data import apply_dashboard_theme, import_apple_health_file, load_saved_data


st.set_page_config(page_title="Therapist Flags", layout="wide")
apply_dashboard_theme()
st.title("Sync Apple Health")
st.caption("Upload the Apple Health ZIP export from your iPhone to refresh your dashboard.")

daily, heart_rate, workouts, metadata = load_saved_data()

with st.container(border=True):
    st.markdown(
        """
        **How to export from Apple Health**

        On your iPhone, open the Health app, tap your profile photo, choose **Export All Health Data**,
        then upload the exported ZIP file here.
        """
    )

window_options = {
    "30 days": 30,
    "90 days": 90,
    "All": None,
}
selected_window = st.selectbox("Import range", options=list(window_options.keys()), index=0)
selected_days = window_options[selected_window]
st.caption("Parsing might take more time if you choose a longer date range.")

uploaded_file = st.file_uploader(
    "Apple Health ZIP export",
    type=["zip"],
    help="Upload the ZIP file downloaded from Apple Health.",
)

if uploaded_file is not None:
    st.caption(f"Selected file: `{uploaded_file.name}` ({uploaded_file.size / (1024 * 1024):.1f} MB)")

if uploaded_file is not None and st.button("Sync my data", type="primary"):
    progress_bar = st.progress(0, text="Starting import...")
    status_text = st.empty()

    def update_progress(value: float, message: str) -> None:
        progress_bar.progress(int(value * 100), text=message)
        status_text.caption(message)

    try:
        result = import_apple_health_file(
            uploaded_file.getvalue(),
            uploaded_file.name,
            days_back=selected_days,
            progress_callback=update_progress,
        )
    except ValueError as exc:
        progress_bar.empty()
        status_text.empty()
        st.error(str(exc))
    except Exception as exc:
        progress_bar.empty()
        status_text.empty()
        st.error(f"Import failed: {exc}")
    else:
        st.cache_data.clear()
        progress_bar.progress(100, text="Import complete.")
        status_text.caption("Apple Health ZIP processed successfully.")
        st.success(
            f"Imported {result['days_imported']} days, {result['heart_rate_samples']} heart-rate samples, "
            f"and {result['workouts_imported']} workouts."
        )

if metadata:
    st.markdown("### Current Import")
    st.write(f"Imported at: {metadata.get('imported_at', 'Unknown')}")
    st.write(f"Import window: most recent {metadata.get('import_window_days', 30)} days")
    st.write(f"Cutoff date: {metadata.get('date_cutoff', 'Unknown')}")
    st.write(f"Sources: {', '.join(metadata.get('sources', [])) or 'Unknown'}")

    metric_col1, metric_col2, metric_col3 = st.columns(3)
    metric_col1.metric("Days Imported", metadata.get("days_imported", 0))
    metric_col2.metric("Heart Rate Samples", metadata.get("heart_rate_samples", 0))
    metric_col3.metric("Workouts Imported", metadata.get("workouts_imported", 0))
