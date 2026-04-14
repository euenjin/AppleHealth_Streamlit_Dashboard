# Apple Health Personal Dashboard

This project is a personal health analytics dashboard built with Streamlit. It turns an Apple Health ZIP export into a clean interactive dashboard for reviewing recent activity, workouts, and heart-rate trends.

It started as a mock Fitbit-style dashboard and was redesigned into a personal Apple Health workflow centered on privacy, local file processing, and simple manual sync.

## Overview

This app is designed for a practical personal workflow:

- export your Apple Health data from iPhone
- upload the ZIP file into the app
- parse and normalize the data locally
- explore recent trends in a lightweight dashboard

The current import flow supports `30 days`, `90 days`, or `all available history`, with progress feedback during ZIP parsing.

## What the project includes

- A homepage with a personal activity snapshot
- A `Daily Trends` page for steps, exercise minutes, distance, and heart-rate trends
- A `Workouts` page for imported workout history
- A `Sync Apple Health` page for uploading fresh Apple Health ZIP exports
- A parser that converts Apple Health exports into normalized local datasets
- Import progress feedback for long ZIP parsing tasks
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

The app will parse the export and save normalized files in `data/` for the dashboard to use locally.

## Optional private iPhone sync

This repo also includes a small local sync receiver:

```bash
python scripts/sync_server.py
```

That receiver is designed for a private iPhone app that reads HealthKit and sends JSON over local Wi-Fi.
The iPhone-side contract is documented in [docs/iphone_sync_plan.md](docs/iphone_sync_plan.md).

## Project structure

- `app.py`: dashboard home page
- `pages/`: Streamlit pages for trends, workouts, and Apple Health sync
- `health_data.py`: Apple Health ZIP parsing and data normalization
- `data/`: generated local datasets created after import
- `scripts/sync_server.py`: optional local receiver for future phone-to-computer sync
- `ios/AppleHealthSync/`: SwiftUI scaffold for a private iPhone companion app

## Export from Apple Health

On your iPhone:

1. Open the `Health` app.
2. Tap your profile photo.
3. Choose `Export All Health Data`.
4. Upload the exported ZIP file into this app.

## Important note

This app uses a manual import workflow. It does not live-sync directly from Apple Watch or HealthKit, and it should not be used for medical decision-making.
