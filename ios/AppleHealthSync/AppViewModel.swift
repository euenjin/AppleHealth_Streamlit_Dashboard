import Foundation

@MainActor
final class AppViewModel: ObservableObject {
    @Published var serverURL: String
    @Published var daysToSync: Int
    @Published var isSyncing = false
    @Published var statusMessage = "Authorize HealthKit, then tap Sync Now."
    @Published var lastSyncText: String?

    private let healthKitManager = HealthKitManager()
    private let syncService = SyncService()

    init() {
        self.serverURL = UserDefaults.standard.string(forKey: UserDefaultsKeys.serverURL) ?? "http://192.168.1.25:8765/sync"
        self.daysToSync = UserDefaults.standard.integer(forKey: UserDefaultsKeys.daysToSync)
        if self.daysToSync == 0 {
            self.daysToSync = 30
        }
        self.lastSyncText = UserDefaults.standard.string(forKey: UserDefaultsKeys.lastSyncText)
    }

    func requestPermissions() async {
        do {
            try await healthKitManager.requestAuthorization()
            statusMessage = "HealthKit access granted. You can sync now."
        } catch {
            statusMessage = "HealthKit authorization failed: \(error.localizedDescription)"
        }
    }

    func syncNow() async {
        isSyncing = true
        defer { isSyncing = false }

        savePreferences()

        do {
            let payload = try await healthKitManager.buildSyncPayload(daysBack: daysToSync)
            let response = try await syncService.send(payload: payload, to: serverURL)

            let formatter = DateFormatter()
            formatter.dateStyle = .medium
            formatter.timeStyle = .short
            let syncText = formatter.string(from: Date())

            lastSyncText = syncText
            UserDefaults.standard.set(syncText, forKey: UserDefaultsKeys.lastSyncText)
            statusMessage = "Sync complete. Imported \(response.metadata.daysImported) days and \(response.metadata.workoutsImported) workouts."
        } catch {
            statusMessage = "Sync failed: \(error.localizedDescription)"
        }
    }

    private func savePreferences() {
        UserDefaults.standard.set(serverURL, forKey: UserDefaultsKeys.serverURL)
        UserDefaults.standard.set(daysToSync, forKey: UserDefaultsKeys.daysToSync)
    }
}

enum UserDefaultsKeys {
    static let serverURL = "server_url"
    static let daysToSync = "days_to_sync"
    static let lastSyncText = "last_sync_text"
}
