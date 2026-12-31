# Release checks for a Godot addon

Read this for `addon`. It checks the files of a Godot 4 addon before anyone releases it. A check that cannot read its file says
`unread`, never pass. The merge, the tag and the draft release are landwright's. Publishing is the person's own step.

## What the download holds

The Godot asset stores install `addons/<addon>/` alone. So the licence and the notice must be **inside** that folder. A licence
only at the top of the repository does not reach the user.

## The checks

| # | Check | Pass when |
|---|---|---|
| A1 | Licence | `addons/<addon>/LICENSE` exists, matches the one of the repository, and the README names it |
| A2 | Notice | `addons/<addon>/NOTICE` exists and names the copyright holder and every part made by others. The holder is the brand when the project publishes under one |
| A3 | `plugin.cfg` | `name`, `description`, `author`, `version` and `script` are filled. `author` matches the notice. `version` is the newest one in the changelog |
| A4 | Changelog | a dated entry for this version |
| A5 | `SUPPORT.md` | names a support period with an end date that is not past, says where to ask, and promises **no** time for a reply or a fix. "Best effort" passes, "within 48 hours" fails |
| A6 | `SECURITY.md` | names the supported versions and a private way to report, such as the repository's security form. No email address, no promised time |
| A7 | Store details | the icon exists where the listing says. The README names the Godot version. The top level of the zip is `addons/<addon>/` and nothing else |
| A8 | Private data | no personal name, no path through a user's folder and no email address in any file of the zip |
| A9 | Proof | the addon's tests or a headless build pass on the release commit, read as in `check`. Each claim in the release notes names the check that shows it |
| A10 | Same files | the zip lists exactly the files of `git -c core.quotepath=off ls-tree -r --full-tree --name-only <sha> -- addons/<addon>`, apart from exclusions the repository records. Give both counts and name the extra files |
| A11 | One layout | the README's install steps, the release page and each store show the layout of the zip. Never change a zip by hand for one store |

**The tag name.** Look at the tags that exist (`git tag -l`). A repository with one addon uses `v<x.y.z>`. One with several puts
the folder name first: `<addon>-v<x.y.z>`. Name the tag in the report. Making it is landwright's, on the person's word.

A zip that is not built yet leaves A7, A8 and A10 `unread` for the zip. Build it after the release commit, then check it.

When the repository has a release check of its own, run it too, read-only, and quote each line that fails. Where it disagrees
with this table, report both. Its own rule wins for that repository. A pass means the files are there, not that a lawyer
read them.

## The report

One row per check: pass, fail or unread, with the file and the line that decided it. Then the fixes, the smallest first. Fix
nothing and release nothing unless the person asks.
