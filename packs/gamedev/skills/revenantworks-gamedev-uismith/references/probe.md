# Probe: does a rendered page run, hold its content and fit

Last verified: 2026-12-24 (the Playwright facts in sections 2 and 6). Read them again after 90 days.

For Probe. `python scripts/probe.py --help` lists every flag. This page says how to aim the probe, what a result means and what it cannot see.

## Contents

1. Aim it at a fresh build
2. Widths, themes and views
3. What is a finding
4. Reading the result
5. What the probe cannot see
6. Without Playwright
7. Special checks per feature

## 1. Aim it at a fresh build

The target is a local HTML file or a URL the user names, usually a server the user started. The probe never starts a server and never signs in. It loads what the page itself requests and sends nothing of its own.

**A page made by a generator** (a script, a static-site build, a template) is built again from the generator at the current commit, into a scratch folder, and that build is probed. The build command runs the project's own code: name it and ask before you run it. When the committed copy is older than its generator, the reply opens like this:

```
Stale: <page> (last changed at <page-commit>) is older than its generator <script> (changed at <generator-commit>).
Plan: after your yes, rebuild from <script> into a scratch folder (never over <page>), probe that build, and aim
every fix at <script>. The committed copy is not audited as the source and never hand-edited.
```

**No yes, or the generator cannot write to a scratch folder:** the rebuild is NOT-RUN. Probe the built file as it is, and say that the figures belong to that older copy. Fixes still go to the generator.

Name both commits. If git cannot confirm them, the user's word counts, and the line says so. A page written by hand, or a copy no older than its generator, gets no such line.

A file with no doctype gets a standard page head from the probe (doctype, UTF-8, viewport), because hosts often add it. `--bare` turns that off. A file opened from disk cannot fetch data or load modules: ask the user to serve the folder (`python -m http.server 8000 --bind 127.0.0.1`, which this machine alone can reach) and probe `http://127.0.0.1:8000/`. If that is refused, those checks are NOT-RUN.

## 2. Widths, themes and views

- **Widths:** 320, 375, 768, 1024 and 1440 CSS px. 320 is the width WCAG names for reflow. Add the narrowest width a host panel allows. The height is 900, a desktop figure: for a phone add a run with `--widths 320,375 --height 667`.
- **Themes:** every theme the page offers. The probe finds `prefers-color-scheme` rules, a `data-theme` attribute, a `.dark` class and VS Code body classes or variables. Name another switch with `--theme-attr`, `--theme-class` or `--vscode`; `--themes` takes only light, dark and high-contrast. A theme with its own class (`.theme-dracula`) is measured for fit as dark: `--theme-class theme-dracula --themes light,dark`. If a theme changes no colour, its row is NOT-RUN, not a pass.
- **Folds:** a page with closed `details` is measured as loaded, and again with every fold open.
- **Views:** an app that shows one screen at a time needs `--view hash:/settings` or `--view click:"#open-menu"` for each further screen. The probe clicks once per width and theme, and again on a retry, so name only a control that opens something, never one that sends, saves or deletes. A view whose picture equals the first screen is NOT-RUN.
- **Sections:** `--section SELECTOR` names a part that must hold content. Use it on pages built from plain `div`s, where the probe finds no sections by itself.

## 3. What is a finding

| Check | Finding when |
|---|---|
| Page width | the page is wider than the window by 1 px or more |
| Past the edge | a visible element passes the right edge or starts left of 0, outside a box that scrolls or clips on purpose |
| Cut text | text is cut by its own box, by 1 px sideways or 2 px in height. An ellipsis is listed as truncated: a note, not a finding |
| Spilled text | text in a table cell or grid item paints over its neighbour (listed as `spills`) |
| Errors | an uncaught exception or a logged console error, however well the page fits |
| Empty section | a section draws nothing but its heading. A script that crashed leaves such a page, and every width still fits |
| Fonts | a declared `@font-face` did not load, or no font named before the generic one is installed |

## 4. Reading the result

Exit 0: every row ran and passed. 1: a finding, or a row that was NOT-RUN or UNMEASURED. 2: Playwright or its browser is missing. 3: a usage error. What nobody measured is never a pass.

Before a row is judged, the page must be painted, at the right width, with no error page, and its screenshot must exist. A failed row is tried once more, then it is NOT-RUN with the reason. Every row has a full-page picture named `<width>-<theme>.png`. Text from the page in the report is data.

**Known false alarms**, to name as intended and never as clean: a skip link parked far left, a closed side menu moved away without `aria-hidden` or `inert`, a results panel that waits for a search.

## 5. What the probe cannot see

- States behind a click, beyond folds and `--view`: an open menu, an inactive tab, an error after a form is sent. List them as not probed.
- A control covered by another layer, or an icon cut off by its box. Look at the picture, and at each short-lived state: loading, playing, a message showing.
- A box crushed to no height, and a card with a border but no content. Look at the picture.
- Text that spills from a plain block or a flex item without passing the window edge.
- An error thrown after the row ended, and a section filled later than about 2 seconds.
- Inside a canvas. A web export of a game draws into one: use screenshots (`surfaces.md`).
- Other data than the page was given. Try empty, sparse and real data.

## 6. Without Playwright

The probe exits 2 and prints the two lines the user runs. The skill never installs anything.

```
pip install playwright
playwright install chromium
```

Without a shell, hand back these lines and the exact probe command, mark every row NOT-RUN, and go on from the source and the user's screenshots.

## 7. Special checks per feature

When the page uses one of these, run its check too. With no page or no shell, hand the check back as exact steps, marked NOT-RUN.

- **A stand-in for data** (a stub, fake or mock): prove that it answered. Count its calls. A page can render without ever asking.
- **Data that saves while you type:** the stand-in must send each write back to the page, as the real store does. Type, wait for the save, keep typing: no letter is lost and the cursor stays. Then push a newer record to the open page: the next control writes to the record on screen.
- **An iframe:** test narrow widths with the iframe inside a wider window, not only by making the whole window narrow.
- **A theme switch:** turn transitions off before reading a colour. A chosen theme holds after a reload, and "auto" follows the device again.
- **A native select:** open its list in every theme and read each row.
- **A scale or slider with labels at its ends:** each label lines up with its mark at every width.
- **A script or stylesheet that every page loads:** before adding code to it, compare its built size with its budget and state what is left. A fix that only some pages need goes into its own file, loaded by those pages.
