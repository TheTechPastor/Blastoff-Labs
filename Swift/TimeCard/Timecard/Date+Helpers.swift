//
//  Date+Helpers.swift
//  TimeCard
//
//  Created by Michael on 9/4/25.
//

// =============================
// FILE: Date+Helpers.swift
// =============================
import Foundation

extension Date {
    static func todayBounds() -> (Date, Date) {
        let cal = Calendar.current
        let start = cal.startOfDay(for: Date())
        let end = cal.date(byAdding: .day, value: 1, to: start)!
        return (start, end)
    }
}
