# AppleHealthSync iPhone App

This folder contains a lightweight SwiftUI scaffold for a private iPhone app that:

- requests HealthKit permission
- reads Apple Health data on the phone
- sends the data to the local Python sync receiver in this repo

## What is included

- `HealthSyncApp.swift`
- `ContentView.swift`
- `AppViewModel.swift`
- `HealthKitManager.swift`
- `SyncService.swift`
- `Models.swift`

## How to use it

1. Open Xcode and create a new `iOS App` project.
2. Name it something like `AppleHealthSync`.
3. Replace the generated Swift files with the files in this folder.
4. In the target settings, add the `HealthKit` capability.
5. Add HealthKit usage descriptions to `Info.plist`.
6. Run the app on your iPhone.

## Info.plist keys to add

- `NSHealthShareUsageDescription`
- `NSHealthUpdateUsageDescription`

Example:

```xml
<key>NSHealthShareUsageDescription</key>
<string>This app reads your Apple Health data so it can sync to your private dashboard.</string>
<key>NSHealthUpdateUsageDescription</key>
<string>This app may write sync metadata in future versions.</string>
```

## Before tapping Sync

On your computer:

```bash
streamlit run app.py
python scripts/sync_server.py
```

Then enter your computer URL in the phone app, for example:

```text
http://192.168.1.25:8765/sync
```

## Notes

- This is a scaffold, not a full Xcode project bundle.
- You still need to create the Xcode project locally.
- For personal-only use, you can run it directly on your own iPhone from Xcode.
