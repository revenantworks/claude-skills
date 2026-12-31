# Whole game or app: the seven steps

For `uismith audit` on a game or an app, and for any check of touch, overlays, Back or UI scale. A page that is only loaded shows none of this. **[web]** and **[godot]** mark what holds for one of them.

## Contents

1. The seven steps
2. Inventory
3. Action budget
4. Fit at every size
5. Input paths and overlays
6. Alerts
7. Checks that can fail
8. Back
9. Playtest
10. What the audit hands over

## 1. The seven steps

1. **Inventory** every screen, overlay and command (section 2).
2. **Budget** the commonest actions (3).
3. **Fit** at size × UI scale × theme, in the worst real state (4).
4. **Tap through** every overlay with every kind of input (5), and Back where the product has it (8).
5. **Rank the alerts** (6).
6. **Prove the checks**: each one says what it matched and can fail (7).
7. **Playtest**: measure a real session (9).

Each step writes its table. All findings go into one list. A step that could not run is a NOT-RUN line that says what it needs.

## 2. Inventory

Nothing is merged, moved or removed before this table exists. In a redesign it comes before the new design.

| Surface | Opened by | Contents | Taps from idle | Overlaps with | Platforms |
|---|---|---|---|---|---|
| Unit pop-up (example) | tap a unit | stats, orders | 1 | Unit panel (stats) | phone, desktop |

Then list every command, input action and public setter the game takes, and the control that starts each. A command with no control is a finding, unless the design says why. First follow the callers of its function: another control may start it under another name. A control whose words do not say what it does is a finding too.

Close with the number of surfaces before and after. **One home per job:** two surfaces that do the same job are a finding.

## 3. Action budget

The ten commonest actions, with taps or presses from idle for each kind of input.

| Action | Touch | Mouse | Keys | Gamepad | Ceiling | Before → after |
|---|---|---|---|---|---|---|
| end turn | 1 | 1 | 1 | 1 | 1 | 2 → 1 |

Over the ceiling is a P2; one of the three commonest over it is a P1. Count "after" in the running game, never from a mockup.

## 4. Fit at every size

Fit is window size × UI scale × theme, with the longest name, the fullest list and the largest number. One size at one scale is not enough.

- **[web]** The probe's widths, each theme, each density or zoom setting.
- **[godot]** Every supported resolution times every step of the UI-scale setting. **Read the largest scale in the smallest window first:** it fails first. After a window resize, check that the scale setting still changes the drawn size.
- **Text floor.** The brief names the smallest text allowed. Check it at the smallest scale in the smallest window.
- **Play area.** State the share the board keeps, for example 70% at rest and 35% under an overlay. Buttons used again and again never move when a panel opens.

## 5. Input paths and overlays

A screen tested with a mouse is untested on touch and on a gamepad. `probe.py` sends no touch, gamepad or Back input: these checks run in the project's own tests or by hand, and are NOT-RUN otherwise.

- **[web] A touch is followed by a click the browser makes up.** An overlay that opens or closes on `pointerup` or `touchend` lets that click hit what is now under the finger: the overlay closes again at once, or the building behind it is pressed. Fix: close the backdrop on the click itself, and only if the press began on the backdrop, or stop the click in the touch handler. Test with real touch events (Playwright `touchscreen.tap`), because a mouse click never shows this.
- **[web] A pop-up that leaves the page usable is not modal:** `aria-modal="false"` or none, and focus is not trapped. The app's own test for "a modal is open" must skip it.
- **[web] A visible key hint** goes in `<kbd aria-hidden="true">`, and the key in `aria-keyshortcuts`.
- **[godot]** Send `InputEventScreenTouch` and gamepad input as well as mouse events.
- **Start from the player's own input.** A `focus()` or `grab_focus()` in the test hides a control that never takes focus by itself. Prove that a press landed before you trust "nothing happened".

Open and close every overlay at every size, in every theme, with every kind of input:

| Check | Pass when |
|---|---|
| fit | inside the window, nothing cut, nothing painted over a control |
| targets | the size in `direction.md` section 4: 44 px for touch |
| one modal | a second request waits behind the first |
| focus | first focus lands inside; on close it returns to the control that opened the overlay |
| tap inside | the overlay stays open |
| tap on the backdrop (scrim) | it closes, if it may be dismissed, and nothing behind it reacts |

A missing cell is NOT-RUN, never a pass.

## 6. Alerts

List every message, banner, badge and log line of a session. Ask of each: does the player need it now, can they act on it, is it still true when read? Only an alert that passes all three interrupts. Routine lines go to a log the player opens. Set a budget in lines per minute (for example 4 that interrupt, in normal play) and measure it. A routine or stale alert is a P2. One that hides an alert the player needed is a P1.

## 7. Checks that can fail

- **Positive control.** "Nothing overflows" also passes when the check found nothing to test. Each check states how many things it matched and fails on a known-bad case. No match is NOT-RUN.
- **A redesign keeps every bar.** Search the tests for each removed screen (`git grep -nF "<old selector or scene>" -- tests/`), never list them from memory. Each old check gets a named replacement, or the reason it is gone. A green suite proves nothing about checks that no longer run. Never lower a bar to pass: put a 24 px picture in a 44 px press area.
- **Same answer twice.** Hold the clock, wait for fonts and a quiet layout (with a limit), then read. A layout check that flips on one commit is a P1: fix it, or mark it NOT-RUN. Never rerun it until it is green.

## 8. Back

A scripted `history.back()` can skip the page's own guard against lost input, so it proves nothing about the Back button.

- Use the real Back: an extension that calls `chrome.tabs.goBack`, or the browser's debugging protocol with `userGesture: false`. Press it twice without touching the page.
- Type, change another control, then go Back. Test each field after its own save.
- Test in WebKit too, and test an address with a `#fragment` several times: that failure is a race.
- On a site that changes pages without a reload, leave by a link, come back, and look at what kept running: media, timers, listeners.

## 9. Playtest

Measure, do not sum up impressions. Give every note an id (`PT-07`), so that a finding can name it.

- **Friction log:** each moment the player hesitated, pressed the wrong thing, went back or asked, with time and screen.
- **Actions per minute**, and **idle gaps** over 10 s with what was on screen.
- **Alert lines per minute.** **Offered against used:** what the UI offers and what the player touched.

Without a recording, a log or notes, the step is NOT-RUN: ask for one, and hand over the empty log to fill in.

## 10. What the audit hands over

One list of findings (`direction.md` section 6). Size each fix to the check that proves it: one overlay row, one budget row, one size. When the user's tracker takes batches, add the list as an `rw-intake/1` batch (`schema`, `batch`, `from`, `to`, `report`, and `items` with `ref`, `title`, `severity`, `area`, `evidence`, `suggested_fix`); dispatchwright reads it. P3 rows stay out of it.
