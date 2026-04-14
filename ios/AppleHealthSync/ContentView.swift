import SwiftUI

struct ContentView: View {
    @ObservedObject var viewModel: AppViewModel

    var body: some View {
        NavigationStack {
            ScrollView {
                VStack(alignment: .leading, spacing: 20) {
                    VStack(alignment: .leading, spacing: 8) {
                        Text("Apple Health Sync")
                            .font(.largeTitle.weight(.bold))
                        Text("Read HealthKit data on your iPhone and send it to your laptop dashboard over local Wi-Fi.")
                            .foregroundStyle(.secondary)
                    }

                    VStack(alignment: .leading, spacing: 12) {
                        Text("Computer Sync URL")
                            .font(.headline)

                        TextField("http://192.168.1.25:8765/sync", text: $viewModel.serverURL)
                            .textInputAutocapitalization(.never)
                            .keyboardType(.URL)
                            .textContentType(.URL)
                            .disableAutocorrection(true)
                            .padding(12)
                            .background(Color(.secondarySystemBackground))
                            .clipShape(RoundedRectangle(cornerRadius: 12))

                        Text("Use your computer's local network IP address. Your phone and laptop should be on the same Wi-Fi network.")
                            .font(.footnote)
                            .foregroundStyle(.secondary)
                    }

                    VStack(alignment: .leading, spacing: 12) {
                        Text("Sync Range")
                            .font(.headline)

                        Picker("Days", selection: $viewModel.daysToSync) {
                            Text("30 days").tag(30)
                            Text("60 days").tag(60)
                            Text("90 days").tag(90)
                        }
                        .pickerStyle(.segmented)
                    }

                    VStack(alignment: .leading, spacing: 12) {
                        Button {
                            Task {
                                await viewModel.requestPermissions()
                            }
                        } label: {
                            Label("Authorize HealthKit", systemImage: "heart.text.square")
                                .frame(maxWidth: .infinity)
                        }
                        .buttonStyle(.bordered)

                        Button {
                            Task {
                                await viewModel.syncNow()
                            }
                        } label: {
                            if viewModel.isSyncing {
                                ProgressView()
                                    .frame(maxWidth: .infinity)
                            } else {
                                Label("Sync Now", systemImage: "arrow.triangle.2.circlepath")
                                    .frame(maxWidth: .infinity)
                            }
                        }
                        .buttonStyle(.borderedProminent)
                        .disabled(viewModel.isSyncing)
                    }

                    VStack(alignment: .leading, spacing: 8) {
                        Text("Status")
                            .font(.headline)
                        Text(viewModel.statusMessage)
                            .foregroundStyle(.secondary)

                        if let lastSyncText = viewModel.lastSyncText {
                            Text("Last synced: \(lastSyncText)")
                                .font(.footnote)
                                .foregroundStyle(.secondary)
                        }
                    }

                    VStack(alignment: .leading, spacing: 8) {
                        Text("What this app sends")
                            .font(.headline)
                        Text("Daily steps, exercise minutes, active energy, walking or running distance, resting heart rate, heart-rate samples, and workouts.")
                            .foregroundStyle(.secondary)
                    }
                }
                .padding(20)
            }
            .navigationTitle("Sync")
        }
    }
}

#Preview {
    ContentView(viewModel: AppViewModel())
}
