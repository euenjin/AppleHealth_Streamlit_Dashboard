import Foundation

struct SyncPayload: Codable {
    let deviceName: String
    let appVersion: String
    let dateRangeStart: String
    let dateRangeEnd: String
    let dailyMetrics: [DailyMetric]
    let heartRateSamples: [HeartRateSample]
    let workouts: [WorkoutItem]

    enum CodingKeys: String, CodingKey {
        case deviceName = "device_name"
        case appVersion = "app_version"
        case dateRangeStart = "date_range_start"
        case dateRangeEnd = "date_range_end"
        case dailyMetrics = "daily_metrics"
        case heartRateSamples = "heart_rate_samples"
        case workouts
    }
}

struct DailyMetric: Codable {
    let date: String
    let steps: Int
    let restingHeartRate: Double
    let exerciseMinutes: Double
    let activeEnergyBurned: Double
    let walkingRunningDistanceKm: Double

    enum CodingKeys: String, CodingKey {
        case date
        case steps
        case restingHeartRate = "resting_heart_rate"
        case exerciseMinutes = "exercise_minutes"
        case activeEnergyBurned = "active_energy_burned"
        case walkingRunningDistanceKm = "walking_running_distance_km"
    }
}

struct HeartRateSample: Codable {
    let datetime: String
    let heartRate: Double
    let sourceName: String

    enum CodingKeys: String, CodingKey {
        case datetime
        case heartRate = "heart_rate"
        case sourceName = "source_name"
    }
}

struct WorkoutItem: Codable {
    let start: String
    let end: String
    let workoutType: String
    let durationMinutes: Double
    let energyBurnedKcal: Double
    let distanceKm: Double
    let sourceName: String

    enum CodingKeys: String, CodingKey {
        case start
        case end
        case workoutType = "workout_type"
        case durationMinutes = "duration_minutes"
        case energyBurnedKcal = "energy_burned_kcal"
        case distanceKm = "distance_km"
        case sourceName = "source_name"
    }
}

struct SyncResponse: Decodable {
    let ok: Bool
    let metadata: SyncMetadata
}

struct SyncMetadata: Decodable {
    let importedAt: String?
    let daysImported: Int
    let heartRateSamples: Int
    let workoutsImported: Int

    enum CodingKeys: String, CodingKey {
        case importedAt = "imported_at"
        case daysImported = "days_imported"
        case heartRateSamples = "heart_rate_samples"
        case workoutsImported = "workouts_imported"
    }
}

extension JSONEncoder {
    static let syncEncoder: JSONEncoder = {
        let encoder = JSONEncoder()
        encoder.outputFormatting = [.sortedKeys]
        return encoder
    }()
}

extension ISO8601DateFormatter {
    static let shortDate: ISO8601DateFormatter = {
        let formatter = ISO8601DateFormatter()
        formatter.formatOptions = [.withFullDate]
        return formatter
    }()

    static let fullTimestamp: ISO8601DateFormatter = {
        let formatter = ISO8601DateFormatter()
        formatter.formatOptions = [.withInternetDateTime, .withFractionalSeconds]
        return formatter
    }()
}
