//
//  UserManager.swift
//  Example
//
//  Created by Michael Miller on 3/3/25.
//

import Foundation
import Courier_iOS

class UserManager {
    
    private let credentialsKey = "example_credentials"
    private let defaults = UserDefaults.standard
    static let shared = UserManager()
    
    // The local development token server (Scripts/dev_token_server.py). The simulator shares the
    // Mac's network, so localhost reaches it. A physical device needs the Mac's address instead.
    static let defaultTokenUrl = "http://localhost:8080/token"
    
    private init() {
        // Builds before the token server saved a Courier API key here. Drop it.
        var credentials = getCredentials()
        if credentials.removeValue(forKey: "apiKey") != nil {
            defaults.set(credentials, forKey: credentialsKey)
        }
    }
    
    @discardableResult
    func setCredential(key: String, value: String) -> [String: String]? {
        var currentCredentials = getCredentials()
        currentCredentials[key] = value
        defaults.set(currentCredentials, forKey: credentialsKey)
        return currentCredentials
    }
    
    func getCredentials() -> [String: String] {
        let defaultUrls = CourierClient.ApiUrls()
        return defaults.object(forKey: credentialsKey) as? [String: String] ?? [
            "userId": "",
            "tenantId": "",
            "tokenUrl": UserManager.defaultTokenUrl,
            "environment": "Production",
            "restUrl": defaultUrls.rest,
            "graphqlUrl": defaultUrls.graphql,
            "inboxGraphqlUrl": defaultUrls.inboxGraphql,
            "inboxWebsocketUrl": defaultUrls.inboxWebSocket
        ]
    }
    
    func getCredential(forKey key: String) -> String? {
        return getCredentials()[key]
    }
    
    func removeCredentials() {
        defaults.removeObject(forKey: credentialsKey)
    }
}

