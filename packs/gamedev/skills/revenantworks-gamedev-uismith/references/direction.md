# Direction: the brief, the figures and the finding row

For Direct, and for the shape of any finding. A builder works from the brief. The same list reviews a mockup before the build and a page after it.

## Contents

1. Class of screen
2. The brief
3. Accessibility figures (WCAG 2.2)
4. The size of a tap target
5. Taste questions
6. The finding row

## 1. Class of screen

Name one class first. It sets how dense the screen is and what comes first.

| Class | People come to | Density | Example |
|---|---|---|---|
| task | get something done | high, quick to scan | a dashboard, a settings screen, an inventory |
| persuade | decide | low, one path | a store page, a landing page |
| read | read and come back | text first, bounded line length | docs, a report, a codex screen |
| showcase | look | the look is the point | a title screen, a portfolio |

## 2. The brief

One document, one section per field. A field with nothing to say is written `none`, with the reason.

| Field | What it holds |
|---|---|
| Purpose | One sentence: what the screen is for, and one main action per view |
| Users and input | Device, distance, input (touch, mouse, keyboard, gamepad) |
| Content | Real or realistic content, with the longest value, the empty case and the largest number |
| Inventory | Only when screens are merged or redesigned: the tables of `game-audit.md` sections 2 and 3, with the count before and after. One home per job, one modal at a time |
| Danger | Each destructive or rare action: away from common ones and further from the thumb, behind a second input that states its cost ("Abandon run: lose 3 turns") |
| Layout | Regions, reading order, grid, and the widths or resolutions it must hold. A full row wraps first, then loses its least useful element for good, then gets shorter words. An element that exists at one size and not at another is a last resort, shown to the user first |
| Hierarchy | What is seen first, second and third, and what carries that rank |
| Spacing | One base unit and its steps. Every gap is a step |
| Type | Roles (display, heading, body, label, caption) as steps of one scale; the line length of body text |
| States | One table, one row per state under its own name: default, hover, focus, active, disabled, loading, empty, error, long content |
| Feedback | Every input gets a visible response. What waits shows that it waits. Errors say where |
| Motion | What each motion shows, where it starts and rests in each state, and what happens under reduced motion |
| Accessibility | The figures of section 3 that apply, and the focus path: order, first focus, where focus returns |
| Tokens | Each role and its source (brand, project, host theme). Open roles are listed, never filled with invented values |
| Word slots | Each label, message and empty line as a slot with a length limit, handed to commscribe. State its input: no key or click hint on touch, a gamepad symbol only with a gamepad connected. A number shows its meaning without hover |
| Open questions | What the brief could not settle |

## 3. Accessibility figures (WCAG 2.2)

From WCAG 2.2, W3C Recommendation of 12 December 2024.

| What | Criterion | Figure |
|---|---|---|
| Text contrast | 1.4.3, AA | 4.5:1; large text (18 pt, or 14 pt bold) 3:1 |
| Controls and graphics | 1.4.11, AA | 3:1 against what is next to them |
| Colour alone | 1.4.1, A | colour is never the only way a state is shown |
| Reflow | 1.4.10, AA | no sideways scrolling at 320 CSS px |
| Larger text | 1.4.4, AA | text grows to 200 percent with nothing lost |
| Focus visible | 2.4.7, AA | the keyboard focus can be seen |
| Focus not hidden | 2.4.11, AA | the focused element is not fully covered by a sticky header, a toast or a panel |

**Contrast is computed** from the two colour values, with a script or your tool's code runner, never read off a picture. If you cannot compute it, state the figure to reach and write "unmeasured".

**A theme made for a need** has its own bar. High contrast: 7:1 for text (4.5:1 when large), 3:1 for controls. Colour-blind safe: states stay apart under simulated red-, green- and blue-blind vision, and by more than colour. Greyscale: each state has its own lightness and a word.

**Games.** WCAG is written for the web. A game's menus take these figures where a pointer applies, and add the gamepad path: every control can be reached, every screen has a first focus, and focus is never lost when a panel opens or closes (`surfaces.md`).

## 4. The size of a tap target

One rule for every page of this skill:

- **24 by 24 CSS px is the floor** for anything pressed with a pointer (WCAG 2.5.8, AA, with its exceptions for spacing and inline links). Below it is a P1. The checker measures this.
- **44 by 44 px is the size for touch** (WCAG 2.5.5, AAA): any screen people use with a finger, phones included. A control between 24 and 44 there is a P2.
- What counts is the area that takes the press, not the picture. A 24 px icon inside a 44 px button is right. Never lower a project's own bar to make a design pass.

## 5. Taste questions

Answer these before anything is built. A common pattern is not wrong. A pattern nobody chose is the finding. P3, never blocks.

1. **Point of view.** One sentence on the feel this product and these users need. "Clean and modern" is none.
2. **One thing to remember.** A layout move, a type choice, a transition. With none, the screen reads as a template.
3. **Real content.** The longest name, the empty list, the five-digit number, the longer translation.
4. **Density** fits the class. A HUD shows only what the moment needs.
5. **Defaults questioned.** A centred headline over three equal cards, a gradient everywhere, one radius and shadow on everything, emoji as icons, a purple-to-blue accent: fine when the brief says why.
6. **Rank by more than size:** weight, space, position and contrast too.
7. **Motion with a job.** It shows a change of state or place. People judge a move by the first thing that moves. A mark goes back to its start unseen, never by playing the move backwards.

When a request changes direction or order, look at the delivered version from its first frame first. If two readings are left, say the chosen one in one line before you build it.

## 6. The finding row

`ID · P0-P3 · where · finding · exact change · Apply / Optional / Skip`. "Where" is a file and line, a selector, a width and theme (`375, dark`), or a screen and resolution. The levels are defined once, in `ui-review.md` section 3.

Order: measured breaks, missing states, hierarchy and spacing, taste. If the evidence is a store picture or a trailer frame, change the screen first; a different picture is the second option.

A row about words is tagged **copy** and goes to commscribe with the slot and its length limit, never with new words.
