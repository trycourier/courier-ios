# Agent instructions (courier-ios)

**This repository is public.** Everything committed here — code, comments, docs, skills,
commit messages — is world-readable. Keep internal-only material (credentials, workspace
object IDs, dashboards, ticket numbers, customer names, other Courier repos' layout) out
of it. `Env.swift` is gitignored for exactly this reason; never commit real credentials.

## Layout

| Path | What |
| --- | --- |
| `Sources/Courier_iOS/` | The SDK. `Modules/` (stateful facades), `Client/` (REST), `UI/` (UIKit components), `Actor/` (the `@CourierActor` global actor) |
| `Tests/CourierTests/Unit/` | Deterministic unit tests — what CI requires |
| `Tests/CourierTests/` | Live integration tests against the real Courier API |
| `Example/` | Demo app; builds `Courier_iOS` from this checkout (a local Swift package reference to `..`) |
| `Scripts/` | Version bump, manual pod release, demo archive |
| `.agents/skills/` | Task-specific instructions (`.claude/skills` is a symlink to it) |

The package is iOS-only, so `swift build` cannot work — it resolves for macOS and fails
on UIKit. Everything builds and tests through `xcodebuild` against a simulator.

## Versioning

`Sources/Courier_iOS/Courier_iOS.swift` and `Courier_iOS.podspec` both carry the version
and **must agree**. A release is the version's git tag, which can't be reused: shipping
source changes without a bump makes Deploy skip releasing *successfully*, so the changes
never reach Swift Package Manager or the wrappers. CI's `Version guard` job blocks that —
see the `release` skill. 6.0.10 is the latest version on CocoaPods trunk (read-only from
Dec 2, 2026); the podspec stays in step so CocoaPods users can install later versions by tag.

## Swift 6

The package builds in the Swift 6 language mode and requires Xcode 16 or newer; CocoaPods
consumers can still build the sources in Swift 5 mode (`swift_versions` in the podspec).
Internal state is isolated
to `@CourierActor`; public callbacks are `@MainActor` so consumers can touch UIKit
directly. Keep that split — putting `@CourierActor` on public API would force consumer
code onto the SDK's private executor.

## Commands

```bash
sh env_setup.sh                          # generate the gitignored Env.swift files
./Scripts/update_package_version.sh      # bump the version in both files (needs `gum`)

# unit tests (what CI requires): every suite except the live ones, as in ci.yml.
# Use any iPhone simulator you have: `xcrun simctl list devices available`
xcodebuild -scheme Courier_iOS \
  -destination "platform=iOS Simulator,name=<an available iPhone>" \
  -skip-testing:CourierTests/AuthTests \
  -skip-testing:CourierTests/BrandClientTests \
  -skip-testing:CourierTests/CoreClientTests \
  -skip-testing:CourierTests/InboxClientTests \
  -skip-testing:CourierTests/InboxTests \
  -skip-testing:CourierTests/PreferenceClientTests \
  -skip-testing:CourierTests/ThreadingTests \
  -skip-testing:CourierTests/TokenClientTests \
  -skip-testing:CourierTests/TokenTests \
  -skip-testing:CourierTests/TrackingClientTests \
  test
```

The Example signs in through a local token server (`Scripts/dev_token_server.py`, see
`Contributing.md`). Never give the Example app a Courier API key.

## Skills

Read the matching skill in `.agents/skills/` before starting; each one documents the
places a change of that kind has to touch.

| Skill | Use for |
| --- | --- |
| `run-tests` | Running either suite, or a live test failing on workspace fixtures |
| `release` | Version bumps, `Version guard` failures, a merge that published nothing |

## Conventions

- Match the surrounding code's style, naming, and comment density. Comments explain
  *why*, not *what*.
- Public API changes ripple into **courier-flutter** and **courier-react-native**, which
  pin `Courier_iOS` exactly. Making a class `final` or changing actor isolation on public
  API is a minor bump, not a patch.
