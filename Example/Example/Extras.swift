//
//  Extras.swift
//  Example
//
//  Created by https://github.com/mikemilla on 11/17/22.
//

import UIKit
import Courier_iOS

let appDelegate = UIApplication.shared.delegate as! AppDelegate

extension UIApplication {
    
    var currentWindow: UIWindow? {
        connectedScenes
            .compactMap { $0 as? UIWindowScene }
            .first?
            .windows
            .first
    }
    
    // Push handlers have no screen of their own, so they present over whatever is showing
    var topViewController: UIViewController? {
        var top = currentWindow?.rootViewController
        while let presented = top?.presentedViewController {
            top = presented
        }
        return top
    }
    
}

extension UIFont {
    
    // Monospaced for tokens, keys and URLs, scaled with Dynamic Type like the system text styles
    static func monospaced(_ style: UIFont.TextStyle) -> UIFont {
        let base = UIFont.preferredFont(forTextStyle: style, compatibleWith: UITraitCollection(preferredContentSizeCategory: .large))
        return UIFontMetrics(forTextStyle: style).scaledFont(for: .monospacedSystemFont(ofSize: base.pointSize, weight: .regular))
    }
    
}

extension AppDelegate {
    
    func showCode(title: String, code: String) {
        UIApplication.shared.topViewController?.showCode(title: title, code: code)
    }
    
}

extension UIViewController {
    
    func showActionSheet(message: InboxMessage) {
        
        let actionSheet = UIAlertController(title: message.title, message: message.messageId, preferredStyle: .actionSheet)
        
        actionSheet.addAction(UIAlertAction(title: message.isRead ? "Mark as Unread" : "Mark as Read", style: .default) { _ in
            Task {
                message.isRead ? try? await Courier.shared.unreadMessage(message.messageId) : try? await Courier.shared.readMessage(message.messageId)
            }
        })
        
        actionSheet.addAction(UIAlertAction(title: "Archive", style: .destructive) { _ in
            Task {
                try? await Courier.shared.archiveMessage(message.messageId)
            }
        })
        
        actionSheet.addAction(UIAlertAction(title: "View Details", style: .default) { _ in
            self.showCode(title: "Inbox Message", code: message.toJson() ?? "")
        })
        
        actionSheet.addAction(UIAlertAction(title: "Cancel", style: .cancel))
        
        // iPad shows action sheets as popovers, which need an anchor
        if let popover = actionSheet.popoverPresentationController {
            popover.sourceView = view
            popover.sourceRect = CGRect(x: view.bounds.midX, y: view.bounds.midY, width: 0, height: 0)
            popover.permittedArrowDirections = []
        }
        
        UIApplication.shared.topViewController?.present(actionSheet, animated: true)
        
    }
    
    func showCode(title: String, code: String) {
        let navigationController = UINavigationController(rootViewController: CodeViewController(title: title, code: code))
        if let sheet = navigationController.sheetPresentationController {
            sheet.detents = [.medium(), .large()]
            sheet.prefersGrabberVisible = true
        }
        present(navigationController, animated: true)
    }
    
    func showToast(_ text: String, systemImage: String = "checkmark.circle.fill") {
        
        guard let window = view.window else { return }
        
        // Liquid Glass on iOS 26, the closest material before it
        // The compiler check keeps the app building with Xcode 16, whose SDK has no UIGlassEffect
        var effect: UIVisualEffect = UIBlurEffect(style: .systemThickMaterial)
        #if compiler(>=6.2)
        if #available(iOS 26.0, *) {
            effect = UIGlassEffect()
        }
        #endif
        
        // Starts with no effect, because glass only appears when its effect is animated in, not its alpha
        let toast = UIVisualEffectView(effect: nil)
        toast.translatesAutoresizingMaskIntoConstraints = false
        toast.layer.cornerRadius = 22
        toast.layer.cornerCurve = .continuous
        toast.clipsToBounds = true
        
        var configuration = UIButton.Configuration.plain()
        configuration.title = text
        configuration.image = UIImage(systemName: systemImage)
        configuration.imagePadding = 8
        configuration.baseForegroundColor = .label
        configuration.contentInsets = NSDirectionalEdgeInsets(top: 12, leading: 18, bottom: 12, trailing: 18)
        
        let label = UIButton(configuration: configuration)
        label.isUserInteractionEnabled = false
        label.alpha = 0
        label.translatesAutoresizingMaskIntoConstraints = false
        toast.contentView.addSubview(label)
        window.addSubview(toast)
        
        // Sit above the tab bar
        NSLayoutConstraint.activate([
            label.topAnchor.constraint(equalTo: toast.contentView.topAnchor),
            label.bottomAnchor.constraint(equalTo: toast.contentView.bottomAnchor),
            label.leadingAnchor.constraint(equalTo: toast.contentView.leadingAnchor),
            label.trailingAnchor.constraint(equalTo: toast.contentView.trailingAnchor),
            toast.centerXAnchor.constraint(equalTo: window.centerXAnchor),
            toast.bottomAnchor.constraint(equalTo: window.safeAreaLayoutGuide.bottomAnchor, constant: -72)
        ])
        
        UIAccessibility.post(notification: .announcement, argument: text)
        
        UIView.animate(withDuration: 0.25) {
            toast.effect = effect
            label.alpha = 1
        } completion: { _ in
            UIView.animate(withDuration: 0.3, delay: 1.4) {
                toast.effect = nil
                label.alpha = 0
            } completion: { _ in
                toast.removeFromSuperview()
            }
        }
        
    }
    
}

extension InboxAction {
    
    func toJson() -> String? {
        
        let dictionary: [String: Any] = [
            "content": self.content ?? "",
            "href": self.href ?? "",
            "data": self.data ?? [:]
        ]
        
        do {
            let jsonData = try JSONSerialization.data(withJSONObject: dictionary, options: [.prettyPrinted])
            if let jsonString = String(data: jsonData, encoding: .utf8) {
                return jsonString
            }
        } catch {
            print(error.localizedDescription)
        }
        
        return nil
        
    }
    
}

extension InboxMessage {
    
    func toJson() -> String? {
        
        let dictionary: [String: Any] = [
            "messageId": self.messageId,
            "title": self.title ?? "",
            "body": self.body ?? "",
            "preview": self.preview ?? "",
            "created": self.created ?? "",
            "read": self.isRead,
            "opened": self.isOpened,
            "archived": self.isArchived,
            "data": self.data ?? [:],
            "actions": actions?.map { action in
                return [
                    "content": action.content ?? "",
                    "href": action.href ?? "",
                    "data": action.data ?? [:]
                ]
            } ?? [],
        ]
        
        do {
            let jsonData = try JSONSerialization.data(withJSONObject: dictionary, options: [.prettyPrinted])
            if let jsonString = String(data: jsonData, encoding: .utf8) {
                return jsonString
            }
        } catch {
            print(error.localizedDescription)
        }
        
        return nil
        
    }
    
}

extension CourierUserPreferencesTopic {
    
    @objc func toJson() -> String? {
        let encoder = JSONEncoder()
        encoder.keyEncodingStrategy = .convertToSnakeCase
        encoder.outputFormatting = [.prettyPrinted]
        do {
            let jsonData = try encoder.encode(self)
            if let jsonString = String(data: jsonData, encoding: .utf8) {
                return jsonString
            }
        } catch {
            print("Error converting to JSON: \(error.localizedDescription)")
        }
        return nil
    }
    
}

extension Dictionary where Key == AnyHashable, Value == Any {
    
    func toJson() -> String? {
        do {
            let jsonData = try JSONSerialization.data(withJSONObject: self, options: .prettyPrinted)
            let jsonString = String(data: jsonData, encoding: .utf8)
            return jsonString
        } catch {
            print("Error converting dictionary to JSON: \(error.localizedDescription)")
            return nil
        }
    }
    
}

/**
 Gets a Courier JWT for the example's sign in.

 The app never holds a Courier API key. It asks a backend for a token, the way a production app
 would. For local development, run `Scripts/dev_token_server.py` with your key in its environment;
 the default token URL points at it. In your own app, point this at your backend, which should
 authenticate the request and only mint a token for the user who is signed in.
 */
class ExampleServer {
    
    private struct Response: Codable {
        let token: String
    }
    
    struct TokenError: LocalizedError {
        let errorDescription: String?
    }
    
    /// `restUrl` is the REST URL the app signs in with. The token server refuses it when it
    /// mints for a different environment, such as US tokens for an EU sign in.
    internal func fetchJwt(tokenUrl: String, userId: String, restUrl: String) async throws -> String {
        
        guard let url = URL(string: tokenUrl) else {
            throw TokenError(errorDescription: "Token URL isn't a valid URL: \(tokenUrl)")
        }
        
        var request = URLRequest(url: url)
        request.httpMethod = "POST"
        request.addValue("application/json", forHTTPHeaderField: "Content-Type")
        request.httpBody = try JSONEncoder().encode(["user_id": userId, "rest_url": restUrl])
        
        let data: Data
        let response: URLResponse
        do {
            (data, response) = try await URLSession.shared.data(for: request)
        } catch {
            throw TokenError(errorDescription: "Couldn't reach the token server at \(tokenUrl). Is Scripts/dev_token_server.py running? \(error.localizedDescription)")
        }
        
        if let status = (response as? HTTPURLResponse)?.statusCode, !(200..<300).contains(status) {
            let body = String(data: data, encoding: .utf8) ?? ""
            throw TokenError(errorDescription: "The token server returned \(status): \(body)")
        }
        
        return try JSONDecoder().decode(Response.self, from: data).token
        
    }
    
}

// MARK: Styled examples

// One palette for the Styled examples, so the inbox and preferences read as the same brand.
struct StyledPalette {

    let surface: UIColor
    let text: UIColor
    let secondaryText: UIColor
    let accent: UIColor
    let onAccent: UIColor
    let accentSoft: UIColor
    let archive: UIColor
    let separator: UIColor

    static let light = StyledPalette(
        surface: .white,
        text: UIColor(rgb: 0x1D1B2E),
        secondaryText: UIColor(rgb: 0x6E6A85),
        accent: UIColor(rgb: 0x5B4FD6),
        onAccent: .white,
        accentSoft: UIColor(rgb: 0xECEAFC),
        archive: UIColor(rgb: 0xE38B3D),
        separator: UIColor(rgb: 0xE6E4F0)
    )

    static let dark = StyledPalette(
        surface: .black,
        text: UIColor(rgb: 0xF3F2FA),
        secondaryText: UIColor(rgb: 0x9D99B5),
        accent: UIColor(rgb: 0x8C83F4),
        onAccent: UIColor(rgb: 0x121120),
        accentSoft: UIColor(rgb: 0x2A2748),
        archive: UIColor(rgb: 0xF0A45F),
        separator: UIColor(rgb: 0x2A2940)
    )

}

enum StyledFont {
    static func black(_ size: CGFloat) -> UIFont { UIFont(name: "Avenir Black", size: size)! }
    static func heavy(_ size: CGFloat) -> UIFont { UIFont(name: "Avenir Heavy", size: size)! }
    static func medium(_ size: CGFloat) -> UIFont { UIFont(name: "Avenir Medium", size: size)! }
}

extension UIColor {
    convenience init(rgb: UInt32) {
        self.init(
            red: CGFloat((rgb >> 16) & 0xFF) / 255,
            green: CGFloat((rgb >> 8) & 0xFF) / 255,
            blue: CGFloat(rgb & 0xFF) / 255,
            alpha: 1
        )
    }
}
