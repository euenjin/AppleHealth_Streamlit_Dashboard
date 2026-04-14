import Foundation
import HealthKit
import UIKit

final class HealthKitManager {
    private let store = HKHealthStore()
    private let calendar = Calendar.current

    private var readTypes: Set<HKObjectType> {
        var types = Set<HKObjectType>()

        let quantityTypes: [HKQuantityTypeIdentifier] = [
            .stepCount,
            .appleExerciseTime,
            .activeEnergyBurned,
            .distanceWalkingRunning,
            .restingHeartRate,
            .heartRate
        ]

        for identifier in quantityTypes {
            if let type = HKQuantityType.quantityType(forIdentifier: identifier) {
                types.insert(type)
            }
        }

        types.insert(HKObjectType.workoutType())
        return types
    }

    func requestAuthorization() async throws {
        guard HKHealthStore.isHealthDataAvailable() else {
            throw HealthSyncError.healthDataUnavailable
        }

        try await store.requestAuthorization(toShare: [], read: readTypes)
    }

    func buildSyncPayload(daysBack: Int) async throws -> SyncPayload {
        let endDate = Date()
        guard let startDate = calendar.date(byAdding: .day, value: -daysBack, to: endDate) else {
            throw HealthSyncError.invalidDateRange
        }

        async let dailyMetrics = fetchDailyMetrics(startDate: startDate, endDate: endDate)
        async let heartRateSamples = fetchHeartRateSamples(startDate: startDate, endDate: endDate)
        async let workouts = fetchWorkouts(startDate: startDate, endDate: endDate)

        let payload = SyncPayload(
            deviceName: UIDevice.current.name,
            appVersion: "0.1",
            dateRangeStart: ISO8601DateFormatter.shortDate.string(from: startDate),
            dateRangeEnd: ISO8601DateFormatter.shortDate.string(from: endDate),
            dailyMetrics: try await dailyMetrics,
            heartRateSamples: try await heartRateSamples,
            workouts: try await workouts
        )
        return payload
    }

    private func fetchDailyMetrics(startDate: Date, endDate: Date) async throws -> [DailyMetric] {
        let stepsByDay = try await fetchDailySum(type: .stepCount, unit: HKUnit.count(), startDate: startDate, endDate: endDate)
        let exerciseByDay = try await fetchDailySum(type: .appleExerciseTime, unit: HKUnit.minute(), startDate: startDate, endDate: endDate)
        let energyByDay = try await fetchDailySum(type: .activeEnergyBurned, unit: .kilocalorie(), startDate: startDate, endDate: endDate)
        let distanceByDay = try await fetchDailySum(type: .distanceWalkingRunning, unit: .meterUnit(with: .kilo), startDate: startDate, endDate: endDate)
        let restingByDay = try await fetchDailyAverage(type: .restingHeartRate, unit: HKUnit.count().unitDivided(by: .minute()), startDate: startDate, endDate: endDate)

        var allDates = Set<String>()
        [stepsByDay, exerciseByDay, energyByDay, distanceByDay, restingByDay].forEach { allDates.formUnion($0.keys) }

        return allDates.sorted().map { dateString in
            DailyMetric(
                date: dateString,
                steps: Int(stepsByDay[dateString] ?? 0),
                restingHeartRate: restingByDay[dateString] ?? 0,
                exerciseMinutes: exerciseByDay[dateString] ?? 0,
                activeEnergyBurned: energyByDay[dateString] ?? 0,
                walkingRunningDistanceKm: distanceByDay[dateString] ?? 0
            )
        }
    }

    private func fetchHeartRateSamples(startDate: Date, endDate: Date) async throws -> [HeartRateSample] {
        guard let heartRateType = HKQuantityType.quantityType(forIdentifier: .heartRate) else {
            return []
        }

        let predicate = HKQuery.predicateForSamples(withStart: startDate, end: endDate, options: .strictStartDate)
        let sort = NSSortDescriptor(key: HKSampleSortIdentifierStartDate, ascending: true)
        let samples = try await querySamples(sampleType: heartRateType, predicate: predicate, sortDescriptors: [sort])

        let unit = HKUnit.count().unitDivided(by: .minute())
        return samples.compactMap { sample in
            guard let quantitySample = sample as? HKQuantitySample else { return nil }
            return HeartRateSample(
                datetime: ISO8601DateFormatter.fullTimestamp.string(from: quantitySample.startDate),
                heartRate: quantitySample.quantity.doubleValue(for: unit),
                sourceName: quantitySample.sourceRevision.source.name
            )
        }
    }

    private func fetchWorkouts(startDate: Date, endDate: Date) async throws -> [WorkoutItem] {
        let workoutType = HKObjectType.workoutType()
        let predicate = HKQuery.predicateForSamples(withStart: startDate, end: endDate, options: .strictStartDate)
        let sort = NSSortDescriptor(key: HKSampleSortIdentifierStartDate, ascending: true)
        let samples = try await querySamples(sampleType: workoutType, predicate: predicate, sortDescriptors: [sort])

        return samples.compactMap { sample in
            guard let workout = sample as? HKWorkout else { return nil }
            let energy = workout.totalEnergyBurned?.doubleValue(for: .kilocalorie()) ?? 0
            let distance = workout.totalDistance?.doubleValue(for: .meterUnit(with: .kilo)) ?? 0

            return WorkoutItem(
                start: ISO8601DateFormatter.fullTimestamp.string(from: workout.startDate),
                end: ISO8601DateFormatter.fullTimestamp.string(from: workout.endDate),
                workoutType: workout.workoutActivityType.displayName,
                durationMinutes: workout.duration / 60,
                energyBurnedKcal: energy,
                distanceKm: distance,
                sourceName: workout.sourceRevision.source.name
            )
        }
    }

    private func fetchDailySum(
        type identifier: HKQuantityTypeIdentifier,
        unit: HKUnit,
        startDate: Date,
        endDate: Date
    ) async throws -> [String: Double] {
        try await fetchDailyStatistics(type: identifier, unit: unit, options: .cumulativeSum, startDate: startDate, endDate: endDate)
    }

    private func fetchDailyAverage(
        type identifier: HKQuantityTypeIdentifier,
        unit: HKUnit,
        startDate: Date,
        endDate: Date
    ) async throws -> [String: Double] {
        try await fetchDailyStatistics(type: identifier, unit: unit, options: .discreteAverage, startDate: startDate, endDate: endDate)
    }

    private func fetchDailyStatistics(
        type identifier: HKQuantityTypeIdentifier,
        unit: HKUnit,
        options: HKStatisticsOptions,
        startDate: Date,
        endDate: Date
    ) async throws -> [String: Double] {
        guard let quantityType = HKQuantityType.quantityType(forIdentifier: identifier) else {
            return [:]
        }

        let predicate = HKQuery.predicateForSamples(withStart: startDate, end: endDate, options: .strictStartDate)
        var interval = DateComponents()
        interval.day = 1

        return try await withCheckedThrowingContinuation { continuation in
            let query = HKStatisticsCollectionQuery(
                quantityType: quantityType,
                quantitySamplePredicate: predicate,
                options: options,
                anchorDate: startOfDay(for: startDate),
                intervalComponents: interval
            )

            query.initialResultsHandler = { _, results, error in
                if let error {
                    continuation.resume(throwing: error)
                    return
                }

                guard let results else {
                    continuation.resume(returning: [:])
                    return
                }

                var output: [String: Double] = [:]
                results.enumerateStatistics(from: startDate, to: endDate) { stats, _ in
                    let value: Double
                    if options.contains(.cumulativeSum) {
                        value = stats.sumQuantity()?.doubleValue(for: unit) ?? 0
                    } else {
                        value = stats.averageQuantity()?.doubleValue(for: unit) ?? 0
                    }

                    let dateKey = ISO8601DateFormatter.shortDate.string(from: stats.startDate)
                    output[dateKey] = value
                }

                continuation.resume(returning: output)
            }

            store.execute(query)
        }
    }

    private func querySamples(
        sampleType: HKSampleType,
        predicate: NSPredicate?,
        sortDescriptors: [NSSortDescriptor]
    ) async throws -> [HKSample] {
        try await withCheckedThrowingContinuation { continuation in
            let query = HKSampleQuery(
                sampleType: sampleType,
                predicate: predicate,
                limit: HKObjectQueryNoLimit,
                sortDescriptors: sortDescriptors
            ) { _, samples, error in
                if let error {
                    continuation.resume(throwing: error)
                } else {
                    continuation.resume(returning: samples ?? [])
                }
            }

            store.execute(query)
        }
    }

    private func startOfDay(for date: Date) -> Date {
        calendar.startOfDay(for: date)
    }
}

enum HealthSyncError: LocalizedError {
    case healthDataUnavailable
    case invalidDateRange

    var errorDescription: String? {
        switch self {
        case .healthDataUnavailable:
            return "Health data is not available on this device."
        case .invalidDateRange:
            return "The selected date range is invalid."
        }
    }
}

private extension HKWorkoutActivityType {
    var displayName: String {
        switch self {
        case .walking:
            return "walking"
        case .running:
            return "running"
        case .cycling:
            return "cycling"
        case .traditionalStrengthTraining:
            return "strength training"
        case .functionalStrengthTraining:
            return "functional strength"
        case .highIntensityIntervalTraining:
            return "HIIT"
        case .hiking:
            return "hiking"
        case .yoga:
            return "yoga"
        case .mixedCardio:
            return "mixed cardio"
        default:
            return String(describing: self)
                .replacingOccurrences(of: "HKWorkoutActivityType", with: "")
                .lowercased()
        }
    }
}
