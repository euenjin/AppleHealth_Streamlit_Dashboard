import Foundation

final class SyncService {
    func send(payload: SyncPayload, to serverURL: String) async throws -> SyncResponse {
        guard let url = URL(string: serverURL) else {
            throw SyncError.invalidURL
        }

        var request = URLRequest(url: url)
        request.httpMethod = "POST"
        request.setValue("application/json", forHTTPHeaderField: "Content-Type")
        request.timeoutInterval = 60
        request.httpBody = try JSONEncoder.syncEncoder.encode(payload)

        let (data, response) = try await URLSession.shared.data(for: request)
        guard let httpResponse = response as? HTTPURLResponse else {
            throw SyncError.invalidResponse
        }

        guard (200...299).contains(httpResponse.statusCode) else {
            let serverError = try? JSONDecoder().decode(ServerErrorResponse.self, from: data)
            throw SyncError.serverError(serverError?.error ?? "Server returned status \(httpResponse.statusCode)")
        }

        return try JSONDecoder().decode(SyncResponse.self, from: data)
    }
}

enum SyncError: LocalizedError {
    case invalidURL
    case invalidResponse
    case serverError(String)

    var errorDescription: String? {
        switch self {
        case .invalidURL:
            return "The sync URL is invalid."
        case .invalidResponse:
            return "The server response was invalid."
        case .serverError(let message):
            return message
        }
    }
}

private struct ServerErrorResponse: Decodable {
    let ok: Bool
    let error: String
}
