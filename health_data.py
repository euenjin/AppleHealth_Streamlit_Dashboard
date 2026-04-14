from __future__ import annotations

import json
import zipfile
from io import BytesIO
from pathlib import Path
from typing import Any, Callable
from xml.etree.ElementTree import iterparse

import pandas as pd


BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
DAILY_DATA_PATH = DATA_DIR / "personal_daily_metrics.csv"
HEART_RATE_PATH = DATA_DIR / "personal_heart_rate.csv"
WORKOUTS_PATH = DATA_DIR / "personal_workouts.csv"
IMPORT_META_PATH = DATA_DIR / "personal_import_metadata.json"
ProgressCallback = Callable[[float, str], None]
DEFAULT_IMPORT_DAYS = 30


SUPPORTED_TYPES = {
    "HKQuantityTypeIdentifierStepCount": "steps",
    "HKQuantityTypeIdentifierActiveEnergyBurned": "active_energy_burned",
    "HKQuantityTypeIdentifierAppleExerciseTime": "exercise_minutes",
    "HKQuantityTypeIdentifierDistanceWalkingRunning": "walking_running_distance_km",
    "HKQuantityTypeIdentifierRestingHeartRate": "resting_heart_rate",
    "HKQuantityTypeIdentifierHeartRate": "heart_rate",
}


def apply_dashboard_theme() -> None:
    import streamlit as st

    st.markdown(
        """
        <style>
        .stApp {
            background:
                radial-gradient(circle at top left, rgba(222, 239, 255, 0.9), transparent 28%),
                linear-gradient(180deg, #f4f9ff 0%, #eef4f7 100%);
        }
        [data-testid="stMetric"] {
            background: rgba(255, 255, 255, 0.88);
            border: 1px solid #d5e1ea;
            border-radius: 18px;
            padding: 0.9rem;
            box-shadow: 0 10px 24px rgba(40, 68, 88, 0.06);
        }
        [data-testid="stFileUploader"] {
            background: rgba(255, 255, 255, 0.8);
            border-radius: 18px;
            padding: 0.35rem;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def data_files_exist() -> bool:
    return DAILY_DATA_PATH.exists() and HEART_RATE_PATH.exists() and WORKOUTS_PATH.exists()


def load_saved_data() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, dict[str, Any]]:
    daily = (
        pd.read_csv(DAILY_DATA_PATH, parse_dates=["date"])
        if DAILY_DATA_PATH.exists()
        else pd.DataFrame()
    )
    heart_rate = (
        pd.read_csv(HEART_RATE_PATH, parse_dates=["datetime"])
        if HEART_RATE_PATH.exists()
        else pd.DataFrame()
    )
    workouts = (
        pd.read_csv(WORKOUTS_PATH, parse_dates=["start", "end"])
        if WORKOUTS_PATH.exists()
        else pd.DataFrame()
    )
    metadata = json.loads(IMPORT_META_PATH.read_text()) if IMPORT_META_PATH.exists() else {}
    return daily, heart_rate, workouts, metadata


def import_apple_health_file(
    upload_bytes: bytes,
    filename: str,
    days_back: int | None = DEFAULT_IMPORT_DAYS,
    progress_callback: ProgressCallback | None = None,
) -> dict[str, Any]:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    _report_progress(progress_callback, 0.02, "Checking Apple Health ZIP...")
    xml_bytes = _extract_export_xml(upload_bytes, filename, progress_callback)
    _report_progress(progress_callback, 0.18, "Parsing Apple Health data...")
    daily, heart_rate, workouts, metadata = _parse_apple_health_export(
        xml_bytes,
        progress_callback,
        days_back=days_back,
    )
    _report_progress(progress_callback, 0.92, "Saving dashboard data...")
    _save_dataframes(daily, heart_rate, workouts, metadata)
    _report_progress(progress_callback, 1.0, "Import complete.")
    return metadata

def import_sync_payload(payload: dict[str, Any]) -> dict[str, Any]:
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    daily = pd.DataFrame(payload.get("daily_metrics", []))
    heart_rate = pd.DataFrame(payload.get("heart_rate_samples", []))
    workouts = pd.DataFrame(payload.get("workouts", []))

    if not daily.empty:
        daily["date"] = pd.to_datetime(daily["date"], errors="coerce")
        daily = daily.sort_values("date")
    else:
        daily = pd.DataFrame(
            columns=[
                "date",
                "steps",
                "resting_heart_rate",
                "exercise_minutes",
                "active_energy_burned",
                "walking_running_distance_km",
            ]
        )

    if not heart_rate.empty:
        heart_rate["datetime"] = pd.to_datetime(heart_rate["datetime"], errors="coerce")
        heart_rate = heart_rate.sort_values("datetime")
    else:
        heart_rate = pd.DataFrame(columns=["datetime", "heart_rate", "source_name"])

    if not workouts.empty:
        workouts["start"] = pd.to_datetime(workouts["start"], errors="coerce")
        workouts["end"] = pd.to_datetime(workouts["end"], errors="coerce")
        workouts = workouts.sort_values("start")
    else:
        workouts = pd.DataFrame(
            columns=["start", "end", "workout_type", "duration_minutes", "energy_burned_kcal", "distance_km", "source_name"]
        )

    metadata = {
        "imported_at": pd.Timestamp.now(tz="America/New_York").isoformat(),
        "import_method": "iphone_sync_api",
        "days_imported": int(len(daily)),
        "heart_rate_samples": int(len(heart_rate)),
        "workouts_imported": int(len(workouts)),
        "sources": sorted({str(source) for source in _collect_sources(daily, heart_rate, workouts)}),
        "phone_device_name": payload.get("device_name", "Unknown iPhone"),
        "app_version": payload.get("app_version", "unknown"),
        "date_range_start": payload.get("date_range_start"),
        "date_range_end": payload.get("date_range_end"),
    }

    _save_dataframes(daily, heart_rate, workouts, metadata)
    return metadata


def _save_dataframes(
    daily: pd.DataFrame,
    heart_rate: pd.DataFrame,
    workouts: pd.DataFrame,
    metadata: dict[str, Any],
) -> None:
    daily.to_csv(DAILY_DATA_PATH, index=False)
    heart_rate.to_csv(HEART_RATE_PATH, index=False)
    workouts.to_csv(WORKOUTS_PATH, index=False)
    IMPORT_META_PATH.write_text(json.dumps(metadata, indent=2))


def _collect_sources(daily: pd.DataFrame, heart_rate: pd.DataFrame, workouts: pd.DataFrame) -> set[str]:
    sources: set[str] = set()
    for frame in [daily, heart_rate, workouts]:
        if "source_name" in frame.columns:
            sources.update(frame["source_name"].dropna().astype(str).tolist())
    return sources


def _extract_export_xml(
    upload_bytes: bytes,
    filename: str,
    progress_callback: ProgressCallback | None = None,
) -> bytes:
    lower_name = filename.lower()
    if lower_name.endswith(".zip"):
        with zipfile.ZipFile(BytesIO(upload_bytes)) as archive:
            for member in archive.namelist():
                if member.lower().endswith("export.xml"):
                    _report_progress(progress_callback, 0.1, "Extracting export.xml from ZIP...")
                    return archive.read(member)
        raise ValueError("The ZIP file does not contain an export.xml file.")
    raise ValueError("Upload the Apple Health ZIP export file from your iPhone.")


def _parse_apple_health_export(
    xml_bytes: bytes,
    progress_callback: ProgressCallback | None = None,
    days_back: int | None = DEFAULT_IMPORT_DAYS,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, dict[str, Any]]:
    daily_rows: list[dict[str, Any]] = []
    heart_rate_rows: list[dict[str, Any]] = []
    workout_rows: list[dict[str, Any]] = []

    source_names: set[str] = set()
    tracked_stream = _ProgressBytesIO(xml_bytes, progress_callback)
    total_bytes = max(len(xml_bytes), 1)
    next_progress_mark = 0.0
    cutoff_date = None if days_back is None else pd.Timestamp.now().normalize() - pd.Timedelta(days=days_back - 1)

    for _, elem in iterparse(tracked_stream, events=("end",)):
        if elem.tag == "Record":
            record_type = elem.attrib.get("type")
            if record_type in SUPPORTED_TYPES:
                start = _parse_datetime(elem.attrib.get("startDate"))
                value = pd.to_numeric(elem.attrib.get("value"), errors="coerce")
                source_name = elem.attrib.get("sourceName", "Unknown source")

                if pd.notna(start) and pd.notna(value) and (cutoff_date is None or start.normalize() >= cutoff_date):
                    source_names.add(source_name)
                    metric_name = SUPPORTED_TYPES[record_type]

                    if metric_name == "heart_rate":
                        heart_rate_rows.append(
                            {
                                "datetime": start,
                                "heart_rate": float(value),
                                "source_name": source_name,
                            }
                        )
                    else:
                        daily_rows.append(
                            {
                                "date": start.normalize(),
                                "metric": metric_name,
                                "value": _normalize_metric_value(metric_name, value, elem.attrib.get("unit")),
                                "source_name": source_name,
                            }
                        )

        if elem.tag == "Workout":
            start = _parse_datetime(elem.attrib.get("startDate"))
            end = _parse_datetime(elem.attrib.get("endDate"))
            duration = pd.to_numeric(elem.attrib.get("duration"), errors="coerce")
            energy = pd.to_numeric(elem.attrib.get("totalEnergyBurned"), errors="coerce")
            distance = pd.to_numeric(elem.attrib.get("totalDistance"), errors="coerce")
            source_name = elem.attrib.get("sourceName", "Unknown source")

            if pd.notna(start) and (cutoff_date is None or start.normalize() >= cutoff_date):
                source_names.add(source_name)
                workout_rows.append(
                    {
                        "start": start,
                        "end": end,
                        "workout_type": elem.attrib.get("workoutActivityType", "Workout"),
                        "duration_minutes": float(duration) if pd.notna(duration) else 0.0,
                        "energy_burned_kcal": float(energy) if pd.notna(energy) else 0.0,
                        "distance_km": _normalize_distance(distance, elem.attrib.get("totalDistanceUnit")),
                        "source_name": source_name,
                    }
                        )

        elem.clear()

        current_fraction = tracked_stream.tell() / total_bytes
        if current_fraction >= next_progress_mark:
            progress = 0.18 + (current_fraction * 0.7)
            _report_progress(progress_callback, min(progress, 0.9), f"Parsing Apple Health data... {current_fraction * 100:.0f}%")
            next_progress_mark += 0.02

    daily = _build_daily_metrics_frame(pd.DataFrame(daily_rows))
    heart_rate = pd.DataFrame(heart_rate_rows).sort_values("datetime") if heart_rate_rows else pd.DataFrame(
        columns=["datetime", "heart_rate", "source_name"]
    )
    workouts = pd.DataFrame(workout_rows).sort_values("start") if workout_rows else pd.DataFrame(
        columns=["start", "end", "workout_type", "duration_minutes", "energy_burned_kcal", "distance_km", "source_name"]
    )

    metadata = {
        "imported_at": pd.Timestamp.now(tz="America/New_York").isoformat(),
        "import_window_days": days_back if days_back is not None else "all",
        "date_cutoff": cutoff_date.date().isoformat() if cutoff_date is not None else "all available history",
        "days_imported": int(len(daily)),
        "heart_rate_samples": int(len(heart_rate)),
        "workouts_imported": int(len(workouts)),
        "sources": sorted(source_names),
    }
    return daily, heart_rate, workouts, metadata


def _normalize_metric_value(metric_name: str, value: float, unit: str | None) -> float:
    if metric_name == "walking_running_distance_km":
        return _normalize_distance(value, unit)
    return float(value)


def _normalize_distance(value: float | int | None, unit: str | None) -> float:
    if value is None or pd.isna(value):
        return 0.0
    if unit == "m":
        return float(value) / 1000
    if unit == "mi":
        return float(value) * 1.60934
    return float(value)


def _parse_datetime(value: str | None) -> pd.Timestamp:
    timestamp = pd.to_datetime(value, errors="coerce")
    if pd.isna(timestamp):
        return timestamp
    if getattr(timestamp, "tzinfo", None) is not None:
        return timestamp.tz_localize(None)
    return timestamp


def _build_daily_metrics_frame(raw_daily: pd.DataFrame) -> pd.DataFrame:
    if raw_daily.empty:
        return pd.DataFrame(
            columns=[
                "date",
                "steps",
                "resting_heart_rate",
                "exercise_minutes",
                "active_energy_burned",
                "walking_running_distance_km",
            ]
        )

    grouped = (
        raw_daily.groupby(["date", "metric"])["value"]
        .agg(_aggregate_metric)
        .unstack(fill_value=0)
        .reset_index()
        .sort_values("date")
    )

    for column in [
        "steps",
        "resting_heart_rate",
        "exercise_minutes",
        "active_energy_burned",
        "walking_running_distance_km",
    ]:
        if column not in grouped:
            grouped[column] = 0.0

    grouped["steps"] = grouped["steps"].round(0).astype(int)
    grouped["exercise_minutes"] = grouped["exercise_minutes"].round(1)
    grouped["active_energy_burned"] = grouped["active_energy_burned"].round(1)
    grouped["walking_running_distance_km"] = grouped["walking_running_distance_km"].round(2)
    grouped["resting_heart_rate"] = grouped["resting_heart_rate"].round(1)
    return grouped


def _aggregate_metric(values: pd.Series) -> float:
    metric_name = values.name[1]
    if metric_name == "resting_heart_rate":
        return float(values.mean())
    return float(values.sum())


def _report_progress(
    progress_callback: ProgressCallback | None,
    value: float,
    message: str,
) -> None:
    if progress_callback is not None:
        progress_callback(max(0.0, min(1.0, value)), message)


class _ProgressBytesIO(BytesIO):
    def __init__(self, data: bytes, progress_callback: ProgressCallback | None) -> None:
        super().__init__(data)
        self.progress_callback = progress_callback
