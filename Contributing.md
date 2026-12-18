# Courier iOS Contribution Guide

## Getting Started

1. Clone the repo
2. Run `sh env_setup.sh` from the root. It creates the gitignored `Example/Example/Env.swift` (from `Example/EnvSample.swift`) and `Tests/CourierTests/Env.swift` (from `EnvSample.swift`)
3. Fill in `Tests/CourierTests/Env.swift` with the Courier values you'd like to test with. The Example's `Env.swift` only needs a brand ID, and only for the styled screens
4. Open `Example/Example.xcodeproj` in Xcode

From here, you are all set to start working on the package! 🙌

## Developing

The Example app builds `Courier_iOS` from this checkout through a local Swift package reference (`..`), so changes under `Sources/Courier_iOS` show up the next time you run the Example. No branch or package update is needed.

### Signing in to the Example

The Example never holds a Courier API key. It gets a JWT from a backend, the way your app should. For local development, run the token server in this repo with your key in its environment:

```bash
COURIER_API_KEY=<your key> python3 Scripts/dev_token_server.py
```

Then enter a user ID on the Example's Auth tab and sign in. The default token URL, `http://localhost:8080/token`, reaches the server from the simulator. On a physical device, start the server with `HOST=0.0.0.0 ALLOWED_HOSTS=<your computer's address>` and set the Token URL to your Mac's address. The server mints a token for any user ID it's sent, so only run it on your own machine or a network you trust. For an EU workspace (or any environment other than US production), also set `COURIER_API_URL` to the REST URL the app uses, such as `https://api.eu.courier.com`. The app sends its REST URL with each token request, and the server refuses a mismatch with a message saying so. The server only answers JSON requests addressed to localhost, 127.0.0.1, 10.0.2.2 or `ALLOWED_HOSTS`. `python3 Scripts/dev_token_server_smoke.py` checks it against a mock, with no real key.

## CI secrets (GitHub Actions)

CI writes `Tests/CourierTests/Env.swift` during the test job from repository secrets. Add these in **Settings → Secrets and variables → Actions**:

| Secret | Purpose |
|--------|---------|
| `COURIER_USER_ID` | Test user id |
| `COURIER_AUTH_KEY` | Courier API key (the live tests mint their own tokens with it) |
| `COURIER_CLIENT_KEY` | Courier client key |
| `COURIER_BRAND_ID` | Brand id for brand/inbox tests |
| `COURIER_PREFERENCE_TOPIC_ID` | Preference topic id |
| `COURIER_MESSAGE_TEMPLATE_ID` | Message template id |

Locally, copy `EnvSample.swift` to `Tests/CourierTests/Env.swift` (or run `sh env_setup.sh`) and replace placeholders with your values. That file stays gitignored.

## Testing 

1. Always test the Example project on a physical device
  - Push notifications are hard to test and require a human to ensure quality. You are the person for that job, not a computer
2. Run the automated tests from Xcode's Test navigator (scheme `Courier_iOS`), or from the command line as the `run-tests` skill in `.agents/skills/run-tests/SKILL.md` describes. Unit tests live in `Tests/CourierTests/Unit/`; the rest of `Tests/CourierTests/` are live tests against the Courier API

## Releasing

Courier supports 2 package managers:
1. Swift Package Manager (Which is the style the project is based on)
2. CocoaPods, by git tag (Used for traditional iOS apps, Flutter and React Native)

Releases are automated via CI. To release a new version:
1. Run `sh Scripts/update_package_version.sh` to bump the version (requires `brew install gum`)
2. Commit the version changes and open a PR to `main`
3. Once tests pass and the PR is merged, CI will automatically:
   - Create a git tag and GitHub release (Swift Package Manager resolves versions from tags)
   - Open dependency bump PRs in `courier-flutter` and `courier-react-native`

CocoaPods trunk is read-only, and 6.0.10 is the last version published there. CocoaPods users on later versions point the pod at a git tag. See the `release` skill in `.agents/skills/release/SKILL.md`.
