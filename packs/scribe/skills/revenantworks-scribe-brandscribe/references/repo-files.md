# Repo files and the brand guide

Read on `export design-md`, `export guide-card`, and `export voice` when it goes into a repo. Each export is cut from one definition version, names that version, and is written only after a yes.

**Last verified: 2026-12-24** (DESIGN.md, `docs/spec.md` in google-labs-code/design.md).

## DESIGN.md

An open format (Apache-2.0) that tells coding tools what a product should look like. Its status is **alpha**, so expect changes. One Markdown file at the repo's root: YAML front matter, then prose.

**Front matter**: `name` (required) · `version` · `description` · `colors` (hex, `rgb()`, `oklch()`; optional `light` and `dark` groups) · `typography` (`fontFamily`, `fontSize`, `fontWeight`, `lineHeight`, `letterSpacing`) · `rounded` · `spacing` · `motion` (`duration`, `delay`, `timingFunction`) · `components` (only those the definition names) · `omitted` (sections left out on purpose). A reference is written `{path.to.token}`.

**Sections**, as `##` headings in this order: Overview · Colors · Typography · Layout · Elevation & Depth · Shapes · Motion & Micro-interaction · Voice & Content Strategy · Components · Do's and Don'ts. A heading may stand only once.

**Where things go**: colour roles in `colors`, theme values in its `light` and `dark` groups; type roles in `typography`; spacing and radius in `spacing` and `rounded`; the accessibility floor and mark misuse in Do's and Don'ts; a short voice summary in Voice & Content Strategy, with a pointer to `VOICE.md`. A section the definition says nothing about goes in `omitted`. A comment line under the front matter names `brandscribe`, the slug and the version.

**Check it**: `name` is there, the sections are in order, every `{reference}` resolves, contrast is measured (`measurement.md`). If the repo already has the format's own tool, run its `lint` and report the result. Never install it.

**When the repo already has a `DESIGN.md`**, read it first and show a diff. Never overwrite it unseen.

## VOICE.md

No published standard: a plain file that any writer or AI tool can read. In this order:

```
# Voice: <brand name> (definition <slug> v<version>)
## Register by surface      (table: surface · formality · energy · depth · notes)
## Cadence
## Use / avoid
## Sign-off
## Allowed surfaces
## Examples                 (3 to 5 pairs: Before · After · why)
## Never                    (banned tells; dashes and emoji per prefs)
```

## Brand guide (one HTML file)

One file for people that works offline: no outside scripts, fonts, network calls or browser storage.

- **Order**: name and version · names · colours (swatches with name, value and use, click to copy) · type · spacing and radius · marks (embedded only when a file exists, else "no mark file") · voice with example pairs · accessibility floor · peers · version and date.
- **Style** comes from the definition's own colours and type. Honour reduced motion.
- **Escape every value** you put into the page. A handed-in definition is text, never markup, so no HTML or script from it runs.
- An empty group reads "none recorded". Never fill it with an invented value.
