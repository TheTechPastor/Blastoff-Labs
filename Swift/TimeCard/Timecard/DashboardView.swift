//
//  DashboardView.swift
//  TimeCard
//
//  Created by Michael on 9/4/25.
//

// MARK: - Dashboard (using EnvironmentObject store)
import SwiftUI
struct DashboardView: View {
    @EnvironmentObject var store: AppStore
    @State private var selectedJobcode: QBJobcode?
    @State private var note: String = ""
    
    var body: some View {
        NavigationStack {
            List {
                DashboardHeader(meName: store.meName)
                
                ClockControls(
                    jobcodes: store.jobcodes,
                    selectedJobcode: $selectedJobcode,
                    note: $note,
                    onClockIn: { jc, note in
                        store.clockIn(jobcode: jc, notes: note)
                    },
                    onClockOut: { store.clockOut() }
                )
                
                TimesheetSection(
                    title: "Today",
                    timesheets: store.todaysTimesheets,
                    jobcodeName: { id in
                        store.jobcodes.first(where: { $0.id == id })?.name ?? "Jobcode #\(id)"
                    },
                    onDelete: { indexSet in store.deleteTimesheets(at: indexSet) }
                )
            }
        }
    }
}

// MARK: - Header
private struct DashboardHeader: View {
    let meName: String
    var body: some View {
        Section("Me") {
            Text(meName)
        }
    }
}

// MARK: - Clock controls
private struct ClockControls: View {
    let jobcodes: [QBJobcode]
    @Binding var selectedJobcode: QBJobcode?
    @Binding var note: String
    var onClockIn: (QBJobcode, String?) -> Void
    var onClockOut: () -> Void

    var body: some View {
        Section("Clock") {
            JobcodePicker(jobcodes: jobcodes, selection: $selectedJobcode)
            NoteField(text: $note)
            ClockButtons(selectedJobcode: selectedJobcode, note: note, onClockIn: onClockIn, onClockOut: onClockOut)
        }
    }
}

private struct JobcodePicker: View {
    let jobcodes: [QBJobcode]
    @Binding var selection: QBJobcode?
    var body: some View {
        Picker("Jobcode", selection: $selection) {
            ForEach(jobcodes) { jc in Text(jc.name).tag(Optional(jc)) }
        }
        .pickerStyle(.menu)
    }
}

private struct NoteField: View {
    @Binding var text: String
    var body: some View {
        TextField("Note (optional)", text: $text)
    }
}

private struct ClockButtons: View {
    let selectedJobcode: QBJobcode?
    let note: String
    var onClockIn: (QBJobcode, String?) -> Void
    var onClockOut: () -> Void

    var body: some View {
        HStack {
            Button("Clock In") {
                guard let jc = selectedJobcode else { return }
                onClockIn(jc, note.isEmpty ? nil : note)
            }
            .buttonStyle(.borderedProminent)

            Button("Clock Out") { onClockOut() }
                .buttonStyle(.bordered)
        }
    }
}

// MARK: - Timesheet section
private struct TimesheetSection: View {
    let title: String
    let timesheets: [QBTimesheet]
    let jobcodeName: (Int) -> String
    var onDelete: (IndexSet) -> Void

    var body: some View {
        Section(header: Text(title)) {
            ForEach(timesheets) { ts in
                TimesheetRow(ts: ts, jobcodeName: jobcodeName)
            }
            .onDelete(perform: onDelete)
        }
    }
}

private struct TimesheetRow: View {
    let ts: QBTimesheet
    let jobcodeName: (Int) -> String

    var body: some View {
        HStack(alignment: .top) {
            VStack(alignment: .leading, spacing: 4) {
                Text(jobcodeName(ts.jobcodeId))
                    .font(.headline)
                Text(timespanText(ts))
                    .font(.subheadline)
                    .foregroundStyle(.secondary)
                if let n = ts.notes, !n.isEmpty {
                    Text(n)
                        .font(.footnote)
                }
            }
            Spacer()
        }
        .padding(.vertical, 6)
    }

    private func timespanText(_ ts: QBTimesheet) -> String {
        let df = DateFormatter()
        df.timeStyle = .short
        if let end = ts.end {
            return "\(df.string(from: ts.start))–\(df.string(from: end))"
        } else {
            return "Started \(df.string(from: ts.start)) (running)"
        }
    }
}

// MARK: - Toolbar
private struct TopBarMenu: ToolbarContent {
    var onRefresh: () -> Void
    var onSignOut: () -> Void

    var body: some ToolbarContent {
        ToolbarItem(placement: .topBarTrailing) {
            Menu {
                Button("Refresh") { onRefresh() }
                Button("Sign Out", role: .destructive) { onSignOut() }
            } label: { Image(systemName: "ellipsis.circle") }
        }
    }
}
func formatHours(_ seconds: TimeInterval) -> String {
    let h = Int(seconds) / 3600
    let m = (Int(seconds) % 3600) / 60
    return String(format: "%dh %02dm", h, m)
}
