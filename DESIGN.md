# DESIGN.md

How the SDK's built-in UI (`CourierInbox`, `CourierPreferences`) looks and behaves, and the
decisions the code doesn't make obvious. Check new UI and new theme options against it.
Where today's code falls short of a rule, section 11 lists the gap, so a fix knows what
it's aiming for.

The Android, React Native and Flutter SDKs ship the same components. Section 9 lists
where they differ today, so each SDK can keep its own copy of this file in the same shape.

## Principles

These hold for all Courier UI SDKs, web and mobile. Every rule below follows from them, and
where a rule is unclear, they decide.

1. **Good by default.** With no theme, every component looks finished in light and dark
   mode.
2. **Vanilla.** No brand voice of our own. On iOS that means the platform's default look:
   system fonts, semantic system colors and native components, because iOS ships its own
   UI kit.
3. **Out of the way.** The SDK's UI sits inside the app's screens and follows the app's
   appearance, and nothing it does changes the rest of the app.
4. **Customizable all the way.** The integrator's theme beats our defaults and the brand.
   When a theme isn't enough, the integrator can build their own UI on the SDK's inbox and
   preferences data.

A change that adds opinionated styling, or takes away a way to override, works against
these.

## 1. Themes

Every visual choice a customer can change goes through a theme object:
`CourierInboxTheme` for the inbox and `CourierPreferencesTheme` for preferences.

- A view takes two themes, `lightTheme` and `darkTheme`, and switches between them when
  the system appearance changes, while the view is on screen. Components draw from the
  theme they're given and never choose between light and dark themselves.
- A theme's styles are immutable (the SDK only caches the fetched brand on it). To change
  the look at runtime, build a new theme and pass it to the UIKit view's
  `update(darkTheme:lightTheme:)`.
- Every theme property has a default, and the defaults are the SDK's look. A view
  created with no theme must look finished in both light and dark mode.
- A new theme property must default to exactly what the SDK draws today, so existing
  apps don't change when they update.
- Theme properties are public API. React Native exposes them and Flutter mirrors them,
  so adding or renaming one is a change in every SDK (see section 10).

## 2. Color

Each brandable color resolves in one order:

1. The color set on the theme.
2. The brand's primary color, when the theme has a `brandId`.
3. The platform default (`.systemBlue`).

This applies to the unread indicator, the tab indicator, the selected tab's unread-count
badge, message action buttons, the info view's button and the loading indicators. Read
action buttons fall back to `.systemGray`, and the loading indicators fall back to the
system's default spinner color, not blue.

- Defaults use semantic system colors (`.label`, `.secondaryLabel`, `.tertiaryLabel`,
  `.placeholderText`, `.systemBackground`, `.secondarySystemBackground`) so they adapt to
  dark mode and increased contrast.
- The one fixed default is `.white` text on a filled control (action buttons, the info
  view's button, the selected badge), because the fill is an accent or brand color in
  both appearances.
- Any other fixed color must be a dynamic `UIColor { traits in … }` with a value for each
  appearance. A single fixed gray once left the unselected badge at about 2.3:1 contrast
  in dark mode.
- Check text contrast against its fill in both appearances, not only light mode, and
  don't go below 3:1. The default filled buttons are about 3.3:1 (read) to 4:1 (unread).
  The usual failure is white text on a light brand color.
- The brand is fetched when the view loads, on pull to refresh, on Retry and after
  sign-in. If the
  fetch fails, the view falls back to the theme and platform colors and never shows an
  error for it.

## 3. Typography

Fonts are a `CourierStyles.Font` pair of `UIFont` and color.

- The default is the system font at `UIFont.labelFontSize`. Titles are bold. The
  preferences section title is bold at 20pt, and the unread-count badge is bold at
  `UIFont.systemFontSize`.
- Message text has a read and an unread style (`titleStyle`, `bodyStyle`, `timeStyle`).
  Read text steps down in color (`.label` to `.secondaryLabel`, `.placeholderText` to
  `.tertiaryLabel` for the time) rather than changing size or weight, so rows don't jump
  when they're marked read. Action buttons (`buttonStyle`) keep their text and change
  fill, `.systemBlue` to `.systemGray`.
- Message titles and bodies, section titles and topic subtitles wrap without a line
  limit. The time stays on one line.

**Open question:** the default fonts are fixed sizes and don't follow Dynamic Type. Ask
before changing that: it changes every row's height in existing apps.

## 4. Spacing and shape

Layout constants belong in `Theme`, not inline in views. Use them, and add new ones
there.

| Token | Value |
| --- | --- |
| Margin | 16pt |
| Tab bar height | 48pt |
| Unread line | 3pt wide |
| Unread dot | 12pt |
| Inbox action button height | 34.33pt |
| Preferences section header / topic row (estimated; they size to content) | 56 / 74pt |
| Preferences setting row (fixed) | 64pt |
| Preferences button corner radius | 16pt |
| Preferences sheet corner radius | 16pt (system default on iOS 26) |

- A button's corner radius is clamped so a large value gives the fullest rounding rather
  than a pill with a dent in it. Today the clamp is half the inbox button's height for
  every button (section 11).
- Default action button radius is 8pt.

## 5. Inbox components

- **Tabs.** "Notifications" and "Archived", with an indicator line under the selected tab.
  Swiping between pages is off by default (`canSwipePages`).
- **Unread-count badge.** Shows on the "Notifications" tab while the count is above
  zero, and shows "99+" from 99 up. Zero shows no badge, never "0".
- **Unread indicator.** A line on the leading edge (default) or a dot. Read rows show
  neither. Choosing the dot indents the row so text never moves under it.
- **Swipe actions.** A swipe from the leading edge toggles read/unread, and a swipe from
  the trailing edge archives. A full swipe performs the action. Archived messages and
  inboxes with page swiping on have no row swipes, because the gesture would fight the
  page swipe.
- **Action buttons.** One button per message action, in a row under the body, using the
  read or unread button style.
- **Row animation.** New messages are inserted with `messageAnimationStyle` (default
  `.left`).

## 6. Preferences components

- Topics are grouped by section, in the order their sections first appear.
- Each topic row shows its name, a status subtitle and an "Edit" button. In channels mode
  the subtitle is "Off" or "On: " followed by the channels.
- "Edit" opens a sheet of toggles: one "Receive Notifications" toggle in topic mode, or
  one per channel in channels mode.
- A required topic's toggles are shown but disabled, so the user can see the setting and
  that they can't change it.
- Changes are saved when the sheet closes, and only if something changed.

## 7. States

Each screen is in exactly one state: loading, content, empty or error.

- **Loading.** A centered activity indicator on first load, on Retry and after sign-in.
  Pull to refresh uses the refresh control. The inbox loads later pages on scroll, with a
  spinner row at the end of the list. Preferences loads every page before it shows
  anything, so no topic is dropped.
- **Empty.** The info view with "No messages found" or "No preferences found", and no
  button.
- **Error.** The info view with the error message and a "Retry" button, when the screen
  can't load.
- A failed action on loaded content (a swipe, a save, a refresh, the next page) must not
  replace the content with the error state. It must still be visible to the user, and the app gets it
  through the error callback where there is one.
- The user can always get out of the empty and error states, by Retry or pull to refresh.

## 8. Platform look

- Prefer system components and their native behaviour (swipe actions, refresh control,
  sheets) over custom drawing.
- On iOS 26 the preferences sheet uses Liquid Glass with the system's corner radius. The
  SDK leaves the background to the system while the theme's `backgroundColor` is
  `.systemBackground`, and the radius while `sheetCornerRadius` is 16, each decided on
  its own. Any other value is kept. The sheet shares `backgroundColor` with the list, so a
  custom list background also replaces the glass.
- Views carry accessibility identifiers for UI tests. Keep them when you change a view.

## 9. Across the SDKs

Android draws its own native views. React Native passes its theme to the iOS and Android
views, so it inherits their look. Flutter draws its UI in Dart with its own theme types.
Where Android differs from iOS today:

| Area | iOS | Android |
| --- | --- | --- |
| Fallback brand color | `.systemBlue` | the app's `colorPrimary` |
| Default text colors | semantic label colors | black or white; read text `darker_gray` |
| Fonts | `UIFont` + color | typeface, size in sp, color |
| Unread badge | caps at "99+" | no cap; text switches to black below 3:1 contrast |
| Button corner radius | default 8pt (16pt for the preferences button), clamped to 17.17pt | default 6dp, no clamp |
| Toggle color | `toggleColor` | separate thumb and track colors |
| Separators | `cellStyle`, `topicCellStyles`, `sheetCellStyles` | `DividerItemDecoration` (the sheet divider is unused) |
| Sheet corner radius, topic button, row animation | themeable | not themeable |
| Swipe actions | system actions; colors from the theme | custom, 25% / 50% thresholds with haptics; archive uses `colorError` |
| First load | centered indicator | pull-to-refresh spinner |
| Preferences empty state | no button and no pull to refresh (section 11) | shows "Retry" |
| Appearance change while on screen | switches theme | not picked up until re-created |

React Native (`theme={{ light, dark }}`, mapped onto the native themes):

- Colors are `#RRGGBB` strings. On iOS, alpha is dropped.
- Fonts are `{ family, size, color }`, with no weight. On iOS an unknown family falls
  back to the system font at that size. On Android the family is a font asset path.
- Options that exist on only one platform sit under `iOS:` and `android:` keys (cell and
  sheet styles, row animation, dividers, toggle colors).
- There's no custom row renderer. A fully custom inbox uses the inbox listener with the
  app's own list.

Flutter (its own `CourierInboxTheme` and `CourierPreferencesTheme` in Dart):

- Colors are `Color`, fonts are `TextStyle` (weight and all), buttons are `ButtonStyle`,
  icons are `IconData`.
- Separators, the topic row's trailing control and the sheet shape are widget or shape
  slots instead of style objects.
- It has no `tabBackgroundColor`, `listItemBackgroundColor` or `messageAnimationStyle`.
- The fallback brand color is the Material accent color.
- It picks the theme from the platform brightness, and the one fetched brand applies to
  both themes (iOS sets it only on the active theme, see section 11).

When you change a behaviour or default listed here, change it in every SDK or add the
difference to this table.

## 10. Adding a theme option

- Add it to the theme's initializer with a default that matches today's look (section 1).
- Resolve brandable colors through the order in section 2.
- Check it in light and dark mode, on the oldest supported iOS and the newest.
- It's public API, so it needs a minor version bump, not a patch.
- React Native maps each option by hand, so its customers can't use a new option until
  the wrapper adds it. Add the matching option to Android, and to Flutter's own theme, or
  record the gap in section 9.

## 11. Known gaps

Places where the iOS code doesn't meet the rules above yet. Fix them toward the rule, and
remove the line when it's fixed.

- **Brand on one theme.** The brand is stored on the theme that was active when it was
  fetched. After an appearance change, or `update(...)`, brandable colors fall back to
  `.systemBlue` until the next refresh.
- **Brand fetch holds the load.** The brand request finishes before messages or topics are
  requested, so a slow brand request keeps the loading state up.
- **Failures only logged.** Failed read/unread and archive swipes and a failed next page
  are only logged. A failed preference save reverts the row without telling the user.
- **Failed refresh hides content.** A failed pull to refresh replaces the loaded list with
  the error state, on both screens.
- **Preferences empty state is a dead end.** It hides the list, so there is no pull to
  refresh, and it has no Retry button.
- **Corner-radius clamp.** Every `CourierStyles.Button` is clamped to half of 34.33pt, so
  the 40pt preferences "Edit" button can't be a full pill.
- **Inline layout values.** Many sizes are literals in the views rather than `Theme`
  constants, for example the unread line width, the action row height, the tab indicator
  and border heights, the badge size and padding, and the "Edit" minimum width.
- **SwiftUI.** `CourierInboxView` and `CourierPreferencesView` ignore new themes after
  they're created, and they don't expose `update(...)`.
- **Topic titles.** A long preferences topic title truncates on one line instead of
  wrapping.

## Adding rules

Write each rule as a requirement, with a short reason. Describe behaviour, not files or
function names, except for the public API customers see.
