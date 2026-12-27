#!/usr/bin/env python3
"""claude-skills — autotag: tag a pack release that reached main untagged.

    python tools/autotag.py            # dry run: print the plan, write nothing
    python tools/autotag.py --apply    # create and push each tag (CI only: .github/workflows/autotag.yml)

A pack version lands on main through a merged pull request. Cloud sessions can push their own
branch and merge, but cannot write tags, so the `<pack>-vX.Y.Z` tag used to wait on a command run
on the rig. The autotag workflow runs this after every green pack-ci run on main, then gives each
current pack tag that has no Release one, with the member zips, as the tag-push `release` job does.

For each pack in .claude-plugin/marketplace.json whose source is under ./packs/ (featured
plugins and mods carry a member's version and are never tagged):
  - the tag `<pack>-v<version>` already on origin: nothing to do (tools/release.py got there first)
  - the root CHANGELOG has no `## [<pack>-v<version>]` entry, it still reads "(fill in)", or a
    Breaking item has no "Migrate:" line: refused, the same gate as release.py step 2
  - the commit to tag has no green pack-ci and pii-scan run (warden: and warden-ci) from its push
    to main: refused, after a wait for a run that has not started or finished. The wait reads the
    runs with `gh`, which needs GH_TOKEN and `actions: read`; an answer it cannot read is a refusal
  - otherwise: an annotated tag on the first-parent commit of main that set this version
    (the merge commit of the bump; release.py tags the branch commit before it, same tree),
    message "<pack> <version>"

At most three tags a run: GitHub fires no tag event past three in one push (RUNBOOK.md).
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MARKETPLACE = ".claude-plugin/marketplace.json"
MAX_TAGS = 3
GATES = ("pack-ci", "pii-scan")  # each must be green on the commit that gets the tag
PACK_GATES = {"warden": ("warden-ci",)}
# Seconds. RUN_WAIT is longer than the slowest gate's own timeout and shorter than the job's
# (.github/workflows/); every tag of one run shares it.
START_WAIT, RUN_WAIT, POLL = 5 * 60, 30 * 60, 20


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, check=True, capture_output=True,
                          text=True, encoding="utf-8").stdout


def pack_versions(marketplace: dict) -> dict[str, str]:
    """Pack name -> version for every marketplace entry whose source is a pack folder."""
    out = {}
    for p in marketplace.get("plugins", []):
        src = str(p.get("source", ""))
        if src.startswith("./packs/") and p.get("version"):
            out[p["name"]] = str(p["version"])
    return out


def changelog_problem(changelog: str, tag: str) -> str | None:
    """Why the root CHANGELOG entry for `tag` is not ready, or None when it is."""
    head = re.search(r"^## \[" + re.escape(tag) + r"\][^\n]*$", changelog, re.M)
    if not head:
        return f"no '## [{tag}]' entry in CHANGELOG.md"
    rest = changelog[head.end():]
    nxt = re.search(r"^## \[", rest, re.M)
    body = rest[: nxt.start()] if nxt else rest
    if "(fill in)" in body:
        return f"the CHANGELOG entry for {tag} still reads '(fill in)'"
    if not re.search(r"^\s*-\s+\S", body, re.M):
        return f"the CHANGELOG entry for {tag} has no items"
    brk = re.search(r"^### Breaking\s*$(.*?)(?=^### |\Z)", body, re.M | re.S)
    if brk and "Migrate:" not in brk.group(1):
        return f"a Breaking item in {tag} has no 'Migrate:' line"
    return None


def plan(versions: dict[str, str], existing: set[str], changelog: str) -> tuple[list[str], list[str]]:
    """(tags to make, refusals) for the packs on main."""
    make, refused = [], []
    for pack, ver in sorted(versions.items()):
        tag = f"{pack}-v{ver}"
        if tag in existing:
            continue
        why = changelog_problem(changelog, tag)
        if why:
            refused.append(f"{tag}: {why}")
        else:
            make.append(tag)
    return make, refused


def bump_commit(pack: str, version: str, head: str = "HEAD") -> str:
    """The oldest first-parent commit, in the unbroken run back from `head`, whose marketplace
    entry for `pack` reads `version`: the commit that set it."""
    found = None
    for sha in git("log", "--first-parent", "--format=%H", head, "--", MARKETPLACE).split():
        try:
            data = json.loads(git("show", f"{sha}:{MARKETPLACE}"))
        except (subprocess.CalledProcessError, json.JSONDecodeError):
            break
        if pack_versions(data).get(pack) != version:
            break
        found = sha
    return found or git("rev-parse", head).strip()


def remote_tags() -> set[str]:
    out = git("ls-remote", "--tags", "origin")
    return {line.split("refs/tags/", 1)[1].removesuffix("^{}")
            for line in out.splitlines() if "refs/tags/" in line}


def commit_runs(sha: str) -> list[dict]:
    """GitHub's workflow runs on `sha`."""
    out = subprocess.run(["gh", "run", "list", "--commit", sha, "--limit", "100", "--json",
                          "workflowName,status,conclusion,event,headBranch,databaseId"],
                         cwd=ROOT, check=True, capture_output=True, text=True, encoding="utf-8").stdout
    return json.loads(out)


def gate_problem(pack: str, sha: str, wait: bool = True, since: float | None = None,
                 runs_on=commit_runs, sleep=time.sleep, clock=time.monotonic) -> str | None:
    """Why the commit's own CI does not allow a tag, or None when every gate is green."""
    since = clock() if since is None else since
    while True:
        latest: dict[str, dict] = {}
        try:
            for r in sorted(runs_on(sha), key=lambda r: r["databaseId"]):
                if r["event"] == "push" and r["headBranch"] == "main":
                    latest[r["workflowName"]] = r
            unread = None
        except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as e:
            unread = f"cannot read the CI runs on {sha[:7]} ({type(e).__name__})"
        problem, limit = unread, START_WAIT
        for name in () if unread else GATES + PACK_GATES.get(pack, ()):
            r = latest.get(name)
            if r and r["status"] == "completed":
                if r["conclusion"] != "success":
                    return (f"{name} on {sha[:7]} ended {r['conclusion'] or 'with no result'}; "
                            "re-run it on that commit, then re-run autotag")
            elif r:
                problem, limit = problem or f"{name} on {sha[:7]} has not finished", max(limit, RUN_WAIT)
            else:
                problem = f"{name} has no run on {sha[:7]} from a push to main"
        if problem is None:
            return None
        if not wait or clock() - since >= limit:
            return problem
        sleep(POLL)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--apply", action="store_true", help="create and push the tags")
    args = ap.parse_args()

    versions = pack_versions(json.loads((ROOT / MARKETPLACE).read_text(encoding="utf-8")))
    changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    existing = remote_tags()
    make, refused = plan(versions, existing, changelog)
    for r in refused:
        print(f"refused  {r}")
    if len(make) > MAX_TAGS:
        print(f"refused  {len(make)} tags at once; tagging the first {MAX_TAGS}, the rest next push")
        make = make[:MAX_TAGS]
    made, since = [], time.monotonic()
    for tag in make:
        pack, ver = tag.rsplit("-v", 1)
        sha = bump_commit(pack, ver)
        why = gate_problem(pack, sha, wait=args.apply, since=since)
        if why:
            print(f"refused  {tag}: {why}")
            refused.append(tag)
            continue
        print(f"{'tag' if args.apply else 'would tag'}  {tag} at {sha[:7]}")
        if args.apply:
            git("tag", "-a", tag, sha, "-m", f"{pack} {ver}")
            git("push", "origin", f"refs/tags/{tag}")
            made.append(tag)
    if not make:
        print("nothing to tag")
    # Every current pack tag on origin, new or old: the workflow makes the Release for any that
    # lacks one, so a run that died between a tag push and its Release is mended by the next run.
    on_origin = [f"{p}-v{v}" for p, v in sorted(versions.items())
                 if f"{p}-v{v}" in existing or f"{p}-v{v}" in made]
    gh_out = os.environ.get("GITHUB_OUTPUT")
    if args.apply and gh_out:
        with open(gh_out, "a", encoding="utf-8") as f:
            f.write(f"tags={' '.join(on_origin)}\n")
    return 1 if refused else 0


if __name__ == "__main__":
    sys.exit(main())
