// =============================
// FILE: AppStore.swift (fake data + on-disk persistence)
// =============================
import Foundation
import SwiftUI

// Minimal models (local-only for now)
struct QBJobcode: Identifiable, Hashable, Codable { let id: Int; let name: String; let active: Bool }
struct QBTimesheet: Identifiable, Hashable, Codable { let id: Int; let jobcodeId: Int; var start: Date; var end: Date?; var notes: String? }
// Put this below your QBTimesheet struct in AppStore.swift (or in a new Swift file)
extension QBTimesheet {
    var durationSeconds: TimeInterval {
        let endOrNow = end ?? Date()
        return max(0, endOrNow.timeIntervalSince(start))
    }
}
final class AppStore: ObservableObject {
    @Published var meName: String = "Michael"
    @Published var jobcodes: [QBJobcode] = [
        .init(id: 101, name: "General", active: true),
        .init(id: 102, name: "Admin", active: true),
        .init(id: 103, name: "Project X", active: true)
    ]
    @Published var todaysTimesheets: [QBTimesheet] = [] {
        didSet { saveTimesheets() }
    }

    private var nextId: Int = 1
    private var runningTimesheetId: Int?

    // MARK: - Init / Load persisted data
    init() {
        loadTimesheets()
    }

    // MARK: - Auth (fake for now)
    func signIn() async { meName = "Michael" }
    func signOut() { meName = "Guest"; todaysTimesheets.removeAll(); runningTimesheetId = nil }

    // MARK: - Actions
    func refreshToday() {
        // In real mode this would query the API with today's bounds; here it's a no-op.
        // Ensure running id points to an existing item (defensive in case of external edits)
        if let rid = runningTimesheetId, todaysTimesheets.first(where: { $0.id == rid }) == nil {
            runningTimesheetId = nil
        }
    }

    func clockIn(jobcode: QBJobcode, notes: String?) {
        // Close any running timesheet first
        if runningTimesheetId != nil { clockOut() }
        let ts = QBTimesheet(id: nextId, jobcodeId: jobcode.id, start: Date(), end: nil, notes: notes)
        nextId += 1
        todaysTimesheets.insert(ts, at: 0)
        runningTimesheetId = ts.id
    }

    func clockOut() {
        guard let runningId = runningTimesheetId, let idx = todaysTimesheets.firstIndex(where: { $0.id == runningId }) else { return }
        todaysTimesheets[idx].end = Date()
        runningTimesheetId = nil
    }

    func deleteTimesheets(at offsets: IndexSet) {
        todaysTimesheets.remove(atOffsets: offsets)
    }

    // MARK: - Totals
    var totalSecondsToday: TimeInterval {
        todaysTimesheets.reduce(0.0) { acc, ts in
            let endOrNow = ts.end ?? Date()
            return acc + max(0, endOrNow.timeIntervalSince(ts.start))
        }
    }

    // MARK: - Persistence
    private let storageKey = "timesheets.today.v1"

    private func saveTimesheets() {
        do {
            let data = try JSONEncoder().encode(todaysTimesheets)
            UserDefaults.standard.set(data, forKey: storageKey)
        } catch {
            print("Failed to save timesheets: \(error)")
        }
    }

    private func loadTimesheets() {
        guard let data = UserDefaults.standard.data(forKey: storageKey) else { return }
        do {
            let items = try JSONDecoder().decode([QBTimesheet].self, from: data)
            todaysTimesheets = items
            nextId = (items.map { $0.id }.max() ?? 0) + 1
            runningTimesheetId = items.first(where: { $0.end == nil })?.id
        } catch {
            print("Failed to load timesheets: \(error)")
        }
    }
}


