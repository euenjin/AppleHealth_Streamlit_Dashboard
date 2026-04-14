# iPhone Sync Plan

This project now supports two import methods:

- manual Apple Health export upload in Streamlit
- local iPhone-to-computer sync over Wi-Fi using JSON

## Computer side

Run the dashboard:

```bash
streamlit run app.py
```

Run the local sync receiver in a second terminal:

```bash
python scripts/sync_server.py
```

The receiver listens on:

```text
http://<your-computer-ip>:8765/sync
```

Example:

```text
http://192.168.1.25:8765/sync
```

Your iPhone and computer must be on the same Wi-Fi network.

## Expected JSON payload

The iPhone app should send a `POST` request to `/sync` with JSON shaped like this:

```json
{
  "device_name": "Eunji's iPhone",
  "app_version": "0.1",
  "date_range_start": "2026-03-01",
  "date_range_end": "2026-04-13",
  "daily_metrics": [
    {
      "date": "2026-04-10",
      "steps": 8234,
      "resting_heart_rate": 61.2,
      "exercise_minutes": 34,
      "active_energy_burned": 512.8,
      "walking_running_distance_km": 5.91
    }
  ],
  "heart_rate_samples": [
    {
      "datetime": "2026-04-10T08:15:00",
      "heart_rate": 78,
      "source_name": "Apple Watch"
    }
  ],
  "workouts": [
    {
      "start": "2026-04-10T18:10:00",
      "end": "2026-04-10T18:44:00",
      "workout_type": "walking",
      "duration_minutes": 34,
      "energy_burned_kcal": 210.5,
      "distance_km": 3.42,
      "source_name": "Apple Watch"
    }
  ]
}
```

## SwiftUI app shape

The lightest private iPhone app can be:

- one SwiftUI screen
- one `Connect` field for the computer URL
- one `Sync Now` button
- one small status area showing `Last synced` and `Result`

## HealthKit reads

Read these data types:

- step count
- resting heart rate
- heart rate samples
- Apple exercise time
- active energy burned
- walking/running distance
- workouts

## Suggested app flow

1. Request HealthKit authorization on first launch.
2. Let the user enter the computer URL once.
3. Query the last 30-90 days of HealthKit data.
4. Aggregate daily metrics on-device.
5. Send the JSON payload to the local sync server.
6. Show success or failure in the app.

## Minimal Swift files

Suggested iPhone app files:

- `HealthSyncApp.swift`
- `ContentView.swift`
- `AppViewModel.swift`
- `HealthKitManager.swift`
- `SyncService.swift`
- `Models.swift`

These are scaffolded in [ios/AppleHealthSync](c:/Users/eunji/OneDrive/java-2024-06/Documents/fitbit_dashboard_mock/ios/AppleHealthSync/README.md).

## Notes

- This is for personal use and does not need App Store distribution.
- You can run it directly on your iPhone from Xcode.
- The computer app cannot read HealthKit by itself; the phone app is the bridge.
