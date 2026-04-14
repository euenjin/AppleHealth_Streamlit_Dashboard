# Apple Health Personal Dashboard

This project is a Streamlit dashboard for exploring your own Apple Health and Apple Watch data after importing an Apple Health ZIP export.

## What the project includes

- A homepage with a personal activity snapshot
- A `Daily Trends` page for steps, exercise minutes, distance, and heart-rate trends
- A `Workouts` page for imported workout history
- A `Sync Apple Health` page for uploading fresh Apple Health ZIP exports
- A parser that converts Apple Health exports into local dashboard datasets
- A lightweight local sync receiver for a future private iPhone companion app

## Install requirements

```bash
pip install -r requirements.txt
```

## Sync your Apple Health data

```bash
streamlit run app.py
```

Then open the `Sync Apple Health` page in the sidebar and upload the Apple Health ZIP file exported from your iPhone.

The app will parse the export and save normalized files in `data/` for the dashboard to use.

## Optional private iPhone sync

This repo also includes a small local sync receiver:

```bash
python scripts/sync_server.py
```

That receiver is designed for a private iPhone app that reads HealthKit and sends JSON over local Wi-Fi.
The iPhone-side contract is documented in [docs/iphone_sync_plan.md](docs/iphone_sync_plan.md).

## Export from Apple Health

On your iPhone:

1. Open the `Health` app.
2. Tap your profile photo.
3. Choose `Export All Health Data`.
4. Upload the exported ZIP file into this app.

## Important note

This app uses a manual import workflow. It does not live-sync directly from Apple Watch or HealthKit, and it should not be used for medical decision-making.
