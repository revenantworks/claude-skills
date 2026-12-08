# Probe hygiene: run a product without touching the owner's data

Loaded when a probe, test or review imports, runs or rehearses a product on the rig, or reviews a
tool that redacts or cleans. Added at the 2026-12-06 weekly review (observations 0787 and 0799).

## 1. Before a probe runs anything

- Clear the environment. Keep only PATH, SYSTEMROOT and a temporary home, or use the repo's own
  test helper that does this.
- Assert that every write target lies inside the probe's own temporary folder. Fail the probe if
  one does not.
- When the probe copies commands under new names, refuse to run while any real name is left in
  the copy.
- Stop the toolkit's native events too (timers, file watchers, tray hooks), and prove they stopped.
- Read each tool that an owner command calls, looking for a fixed path into the owner's real
  folders. (0787)

## 2. Reviewing a tool that redacts or cleans

Put these seven cases in the review brief (0799):

1. Plant a value in every part of the file format and search the finished copy, not only the
   visible text.
2. Name the programs that open a forbidden file by default, and the setting that stops them.
3. A script that renames gets a resume table (state after each step, what a second run does)
   before review.
4. Time tests use many ordinary findings, not only long hostile lines.
5. A "nothing found" branch asks for the number of findings; ask what is returned when the
   writer refuses.
6. A repair that adds a separator before matching is tested with every pattern that allows that
   separator inside a value.
7. A probe plants two of everything, and covers the case where the only occurrence is the hard
   one.

Plant the test data through a path the guard does not watch. Going past a hook to plant it
switches the guard off for the rehearsal, and the rehearsal then proves nothing.
