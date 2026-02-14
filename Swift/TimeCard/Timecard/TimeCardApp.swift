// QuickBooks Time (TSheets) iPad App – SwiftUI Scaffold
// Swift 5.9+ / iOS 17+
// Notes:
// - Uses OAuth 2.0 + PKCE (no client secret in-app)
// - ASWebAuthenticationSession for the login flow
// - Keychain for secure token storage
// - Simple API client + models + offline cache (in-memory) + minimal views
// - Replace placeholders in OAuthConfig with your real values
//
// =============================
// FILE: TSTimeApp.swift
// =============================
import SwiftUI

@main
struct TSTimeApp: App {
    var body: some Scene {
        WindowGroup {
            ContentView()
        }
    }
}


