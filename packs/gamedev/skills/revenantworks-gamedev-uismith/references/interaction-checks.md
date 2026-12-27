# Interaction checks: input paths, tap-through, the fit matrix and reliable reads

Load on Audit (the whole-game mode, `game-audit.md`) and on a Direct brief whose surface has
overlays, touch input or a UI-scale setting. The probe (`probe.md`) measures a page as it loads;
this file covers what a page does once someone touches it, and how a check proves itself.

## Contents

1. Each input method is its own code path (L4)
2. Tap through every overlay (L5)
3. Fit is a matrix with a text floor (L7)
4. Keep the play area, keep controls still (L8)
5. Every invariant check carries a positive control (L6)
6. A redesign keeps every bar (L12)
7. Layout reads are deterministic (L13)
8. Back is the real browser Back (L19)

## 1. Each input method is its own code path (L4)

A UI verified with a mouse is unverified on touch and on a gamepad. Each input the brief's "Users
and input" row names gets its own driven check.

- **[web] A scrim closes only on a pointerdown that started on it.** A touch tap that opens an
  overlay on `pointerup` is followed by the browser's synthesized `click`, which lands on the new
  scrim under the finger: the overlay opens and closes in one tap while every mouse test passes. A
  web strategy game's attack prompt, stack picker and warning dialog all had this bug on phones.
- **[web] Non-modal pop-ups set `aria-modal="false"`**, and the app's own "a modal is open" check
  matches `[role=dialog]:not([aria-modal="false"])`. A role picked for a screen reader is read by
  the app's logic too: a bottom-bar pop-up built as `role=dialog` once disabled keyboard shortcuts,
  auto-select and auto end turn while it was open.
- **[web] A key hint is shown, not read twice.** A visible hint such as "A" on a button goes in
  `<kbd aria-hidden="true">`, and the key itself goes in the control's `aria-keyshortcuts`. A hint
  left in the text makes a screen reader read the name with the letter stuck on, and a hint shown
  only by `aria-keyshortcuts` is invisible to sighted keyboard users (observation 0830).
- **[web] Drive real touch events** (Playwright `page.touchscreen.tap`, or CDP
  `Input.dispatchTouchEvent` touchStart and touchEnd) for every overlay opened from a touch handler.
  A mouse `click()` does not reproduce the synthesized click.
- **[godot] Drive `InputEventScreenTouch` and gamepad focus.** A touch event and a
  `ui_accept` press on the focused Control are separate paths from `InputEventMouseButton`; a menu
  that works with the mouse can trap the gamepad focus or ignore a tap. godotsmith proves the run;
  uismith names the path each control must pass.
- **Start from the player's input alone** (L20, observation 0784). Each check begins with the
  player's own input, before any click, `focus()` or `grab_focus()` call: a focus call in the test
  hides a control that never takes focus by itself. Prove a click or key landed before trusting
  "nothing happened". Use real drags in a full browser (`channel: 'chromium'`) with an empty page as
  the control. Tap a different answer and check that the value changed. Test text in any language
  with very short and very long words.

## 2. Tap through every overlay (L5)

Every overlay, sheet, pop-up and menu is opened and closed at every size in the fit matrix and in
every theme, by each input path from section 1. Per overlay, record:

| Check | Pass when |
|---|---|
| fit | its box sits inside the viewport (or safe area) with nothing clipped |
| not covered | no other box is painted over a control or its label |
| targets | every control in it is at least 44 × 44 px of hit area (24 px visual is fine inside a 44 px hit area) |
| one modal | at most one modal is open; a second request queues behind the first (L3) |
| first focus | focus lands on the overlay's first control or its heading |
| focus back | on close, focus returns to the control that opened it |
| in-card tap | a tap inside the card keeps it open |
| scrim tap | a tap on the scrim closes it (when the overlay is dismissible) |

The table is the overlay's row in the audit; a missing cell is NOT-RUN, never a pass.

## 3. Fit is a matrix with a text floor (L7)

Fit is checked over size × UI-scale × theme, in the worst real state (the longest name, the
fullest list, the largest number, every badge lit), never on the default screen.

- **[web]** Widths 320, 375, 768, 1024 and 1440 px (the probe's set), each theme, each density or
  zoom setting the page offers.
- **[godot]** The project's stretch mode and aspect set, plus 16:10 and 21:9, times every step of
  the game's Interface-size (UI scale) setting. The default scale is the cell least likely to
  fail; the largest scale in the smallest window is the one to read first. The player's UI size
  multiplies the fit (factor = fit to window × chosen size), and one place writes the window factor:
  check that the slider still changes the drawn size after a resize.
- **The text floor.** The smallest rendered text holds a floor the brief names (12 px on the web is a
  common floor; games state theirs). In Godot the rendered size is font size × stretch factor × UI
  scale, so the floor is checked at the smallest scale step and the smallest window, where it fails
  first.

## 4. Keep the play area, keep controls still (L8)

A game screen states its play-area share: for example at least 70% of the viewport at rest and at
least 35% under any overlay. A HUD element or sheet that takes more is a finding with its measured
share. Controls the player reaches for repeatedly do not move: opening a panel, a long label or a
new badge never shifts a button the thumb was already on.

## 5. Every invariant check carries a positive control (L6)

A check that asserts "nothing overflows" or "no two modals are open" passes trivially when its
selector matches nothing, when the overlay never opened, or when the page never rendered. Each
invariant check therefore states its positive control: the count it matched (`12 overlays opened,
12 closed`), a known-bad fixture it fails on, or both. A check that matched zero elements is
NOT-RUN, never green.

## 6. A redesign keeps every bar (L12)

A redesign or consolidation removes old surfaces, and their checks go with them. Before the
redesign lands:

- **Derive the check list by grep, never from memory.** List every test or spec that names a
  removed or renamed surface (`grep -rn "<old selector or scene>" tests/ e2e/`). A brief that listed
  its e2e suites from memory named suites that did not exist, and the verify step passed on
  nothing.
- **Replace each check by its equivalent and name it**: `old check → new check` per row, or
  `retired: <reason>` when the job itself is gone.
- **Reject a suite name that does not resolve.** A verify list entry that matches no file is a P1
  in the brief, before the build.
- A bar (a hit size, a contrast ratio, a text floor) never loosens to make the redesign pass. Refuse
  a 44 → 24 px target change; keep the 24 px visual inside a 44 px hit area instead.

## 7. Layout reads are deterministic (L13)

A fit or position read is only evidence when it reads the same twice.

- Hold the clock (pause animation, fake timers, a fixed frame in a game) before reading layout.
- Settle with a bound: wait for layout quiet up to a cap (the probe uses 300 ms quiet, 2 s cap),
  then read.
- Read twice; a difference between the reads is a flaky check.
- **A flaky layout check is a P1.** It is fixed (hold the clock, wait on a condition) or marked
  NOT-RUN; it is never retried until green.

## 8. Back is the real browser Back (L19)

A scripted `history.back()` skips the page's own history guard, so it proves nothing about Back
(observation 0781).

- Test Back with the real browser Back: an extension calling `chrome.tabs.goBack`, or CDP with
  `userGesture: false`. Press it twice in a row without touching the page.
- Press Escape several times before looking.
- Seed a lost entry, not an untouched one. In WebKit, begin a fresh visit after a refused leave.
  Reload during the page's own history move.
- Unsaved input: type, change another control, then Back. Test every field once after its own
  save.
- Back to a page whose address has a `#fragment`: test it on Linux WebKit at a phone width, for
  several rounds, because the failure is a race. A probe run only in Chromium or only on Windows
  misses it (observation 0817).
- A site with soft navigation or a player that keeps running: reach every page by an in-site link,
  leave it and come back, then use its controls. Check what outlives the page: playing media, timers,
  listeners.
