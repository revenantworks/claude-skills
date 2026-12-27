#!/usr/bin/env python3
"""push_gate.py: PreToolUse hook (matcher Bash|PowerShell) that gates `git push`.

For every `git push` in a command (compound lines, `git -C <dir>`, a full path to
git, the PowerShell tool) it:
  1. refuses force, delete, mirror, --all and --tags pushes outright, abbreviations included
     (`--forc`, `--delet`, `--mir`: git accepts any unique prefix);
  2. works out the commit range each pushed ref would send, measured against the
     remote's real branch tip (`git ls-remote`; it never fetches). A branch the remote
     lacks counts every commit the remote does not hold; when the remote cannot be
     reached it falls back to the local remote-tracking ref and says so (0356);
  2b. refuses a branch carrying commits not on the remote's main when the repository is public
     (`push_gate.public_branch`, observation 0441): visibility from a cached `gh api` answer
     (`push_gate.py visibility`); unknown visibility checks the push as before and says so; a
     fast-forward of the remote's main with no merge commit passes and says it goes public
     (P-2026-11-04-01; the PR then lands it), once the leak checks pass on its range: the gate's own
     secret shapes, then the repo's armed pre-push hook through `git hook run` (pii_guard on the rig).
     A hit or a check that did not run refuses in every mode (`push_gate.public_leak`, hard). A push
     to main or the default branch of a public repo is refused (`push_gate.public_main`): there the
     PR is the merge path;
  3. refuses unless a push intent is recorded for this repo and the range fits it
     (`max_commits`, and `head` when the intent names one);
  4. refuses unless a local-CI stamp exists for the exact commit being pushed;
  5. otherwise allows, and shows the range to Claude and to the person watching.

Wired on PostToolUse as well (same matcher), it checks after the call that the remote holds what was
pushed: a remote that did not move is reported to Claude as a failed push (`decision: block` with the
reason) and to the owner in one line, whatever git printed (observation 0399: "Everything up-to-date"
with two commits ahead). That pass only reads; it asks for no intent or stamp.

Record an intent (the range the request named) before pushing:
  python push_gate.py intend --repo <dir> --max <N> [--head <sha>] [--ttl 900]
Write a CI stamp by running the repo's own CI steps through ci_stamp.py.

Files, per worktree, under `<git dir>/gatewarden/`: push-intent.json, ci-pass.json. Both are signed
with hooklib.sign_stamp (HMAC-SHA-256 under hooks.key); an unsigned or altered one counts as absent.
GATEWARDEN_PUSH_NO_INTENT=1 turns the intent check off (range and CI still apply).

Fail mode: closed for anything that names a push. If the event cannot be read, the range cannot be
worked out, or the check runs past its time budget (hooklib.start_budget), a command containing the
word `push` is blocked with the reason; anything else passes. Pushes are found after hooklib.expand
unwraps the command (line continuations, splices, `sh -c`, `pwsh -Command`, `eval`, `iex`,
substitutions, -EncodedCommand, script files, piped scripts, a `cd` earlier on the line). The body of
a heredoc that only feeds text to git or gh (a commit message, a PR body) is prose, not a command, and
is not read for a push (observation 0355; per segment for `git commit -F -` after a `cd`, observation
0381); nor is a quoted string that a prose command (echo, grep,
rg, git commit -m, gh, Set-Content, Out-File) only prints, searches or writes to a file no shell or
interpreter runs (`.md`, `.txt`, `.json`; V-K8w FP1, V-K8w2 FP-B); nor is a heredoc that cat or tee
only writes to a file the line never runs (V-K8w2 FP-A). A program name built at run time counts in
the pipeline that names push, not in an earlier `&&` or `;` step (`$PYTHON x.py && git push`, V-K8w2
FP-D). Remote ref writes through gh are hard refusals too: `gh api` DELETE on `git/refs/…`, `gh api`
PATCH there with `force=true`, `gh repo sync --force` (V-K8w2). Refused as hard shapes (guard in every
mode, since any of them can carry a force push; warden audit K7-4-01, V-K8w): an inline alias, a
pushing alias or one nested past five levels, a run-time subcommand or program name (`git $x`,
`$G push`), Start-Process or xargs feeding git, a redirected git dir or config (GIT_DIR, --git-dir,
GIT_CONFIG_*, HOME, --exec-path), a push in inline code, a git config change to an alias, remote or
url setting on a push line, a script written and run on the same push line, a push argument filled in
at run time (`git push $F origin main`, `"$@"`, `$1`; V-K8w2 B3, B4), a glob in the command word that
may name git on a push segment (`gi[t] push`; B9), a config include (`-c include.path`, `includeIf`,
`--config-env`, a GIT_CONFIG_* include) on a line whose git subcommand is not a builtin and so may be
an alias the gate cannot read (B5; on a push it counts as a redirected config), an alias set through
the environment (GIT_CONFIG_KEY_n=alias.<name>, GIT_CONFIG_VALUE_n) that pushes or whose value cannot be
read, a config redirect (GIT_CONFIG_GLOBAL, GIT_CONFIG_SYSTEM, GIT_CONFIG_NOSYSTEM, HOME,
XDG_CONFIG_HOME) on a line whose git subcommand is not a builtin (M14e), a non-builtin subcommand
that is a pushing alias in any folder or git dir the line names, or where one of those is set at run
time (FIX-GW2: an order-independent candidate set, read lexically and through junctions; inline code
that runs such an alias or builds a program name at run time), and a push the gate
sees but cannot parse. So is a
shell script on disk too large or locked to read, a shell script over 256 KB that names push, and a mirror or `+`/`:` push refspec set in git config (K7-4-03, K7-4-07).
A git command that moves HEAD (commit, merge, cherry-pick, am, rebase, pull, revert, reset, checkout,
switch, update-ref, stash branch) before a push on the same line is refused under `push_gate.range`:
the range is read before the line runs, so a clear on "commits 0" would send a commit no one checked
(observation 0407). Split the commit and the push into separate calls. Hard refusals still apply.
Limits: it binds the commands Claude runs, not the owner's own terminal; it does not read an
interpreter's source file (release tooling pushes by design); a stamp file written by hand defeats
step 4.
"""
from __future__ import annotations

import argparse
import fnmatch
import json
import os
import re
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hooklib as hl  # noqa: E402

# Global options that take the next word as their value (`--exec-path` alone prints a path).
GIT_OPTS_WITH_VALUE = {"-C", "-c", "--git-dir", "--work-tree", "--namespace", "--config-env", "--attr-source"}
REFUSED_LONG = {"--force": "force", "--force-with-lease": "force", "--force-if-includes": "force",
                "--delete": "delete", "--mirror": "mirror", "--all": "all branches",
                "--tags": "all tags", "--prune": "prune"}
PUSH_VALUE_OPTS = {"-o", "--push-option", "--repo", "--receive-pack", "--exec"}
# Git's own commands. Any other subcommand may be an alias, so it is resolved before it passes. The
# command sections of `git help -a` (git 2.56: porcelain, ancillary, interacting, low-level and internal
# helpers), plus a few older or platform-only names; git runs its own command before any alias of that
# name, so none of these can be an alias (FIX-GW2: `prune`, `rerere`, `verify-tag` read as aliases).
BUILTINS = set("""add am archive backfill bisect branch bundle checkout cherry-pick citool clean clone commit
describe diff fetch format-patch gc gitk grep gui history init log maintenance merge mv notes pull push
range-diff rebase reset restore revert rm scalar shortlog show sparse-checkout stash status submodule survey
switch tag worktree config fast-export fast-import filter-branch mergetool pack-refs prune reflog refs remote
repack replace annotate blame bugreport count-objects diagnose difftool fsck gitweb help instaweb merge-tree
rerere show-branch verify-commit verify-tag version whatchanged archimport cvsexportcommit cvsimport
cvsserver imap-send p4 quiltimport request-pull send-email svn apply checkout-index commit-graph commit-tree
hash-object index-pack merge-file merge-index mktag mktree multi-pack-index pack-objects prune-packed
read-tree replay symbolic-ref unpack-objects update-index update-ref write-tree cat-file cherry diff-files
diff-index diff-pairs diff-tree for-each-ref for-each-repo format-rev get-tar-commit-id last-modified
ls-files ls-remote ls-tree merge-base name-rev pack-redundant repo rev-list rev-parse show-index show-ref
unpack-file var verify-pack daemon fetch-pack http-backend send-pack update-server-info check-attr
check-ignore check-mailmap check-ref-format column credential credential-cache credential-store
fmt-merge-msg hook interpret-trailers mailinfo mailsplit merge-one-file patch-id sh-i18n sh-setup
stripspace url-parse lfs http-push http-fetch receive-pack upload-pack upload-archive shell init-db
fsck-objects merge-recursive merge-ours merge-octopus merge-resolve merge-subtree stage subtree
credential-manager mergetool--lib web--browse""".split())
ALIAS_DEPTH = 5
ENV_REDIRECT = re.compile(r"(?i)(?<![\w])(?:GIT_(?:DIR|WORK_TREE|COMMON_DIR|CONFIG_PARAMETERS|CONFIG_COUNT|CONFIG_KEY_\d+"
                          r"|CONFIG_GLOBAL|CONFIG_SYSTEM|CONFIG|EXEC_PATH)|HOME|XDG_CONFIG_HOME)\s*=")
# A loose reading of `git [options [value]] push`, counted to catch a push the parser missed. Any
# option may take the next word as its value (an unknown one too: `git --attr-source X push`); a match
# whose word follows an option known to take none is a subcommand (`git --no-pager stash push`).
DETECT = re.compile(r"(?<![\w-])git(?:\.exe)?(?:\s+-\S+(?:\s+[^\s-]\S*)?)*?\s+push(?![\w-])")
VALUELESS = {"-p", "--paginate", "-P", "--no-pager", "--bare", "--no-replace-objects", "--literal-pathspecs",
             "--glob-pathspecs", "--noglob-pathspecs", "--icase-pathspecs", "--no-optional-locks", "--no-advice",
             "--no-lazy-fetch", "--exec-path", "--html-path", "--man-path", "--info-path", "-v", "--version",
             "-h", "--help"}
CODE_PUSH = re.compile(r"""(?i)(?<![\w-])git(?:\.exe)?['"]?(?:[\s,\[(]+['"]?[^\s,'"()\[\]]+['"]?){0,4}?"""
                       r"""[\s,\[(]+['"]?push(?![\w-])""")
PUSH_HINT = re.compile(r"(?i)(?<![a-z])push(?![a-z])")
# Inline code that can start a process, load code by name or evaluate a string (B1): with a push named in
# it, the push may run. Code with none of these only computes and writes text, so a push in it is data.
# Broad on purpose: a false hit keeps the old refusal.
CODE_RUNS = re.compile(r"(?i)(?<![\w])(?:os\s*\.\s*(?:system|popen|exec\w*|spawn\w*|posix_spawn\w*|startfile|fork\w*)"
                       r"|subprocess|pty|popen\w*|__import__|importlib|runpy|ctypes|getattr|setattr|__builtins__"
                       r"|builtins|__dict__|globals|vars|locals|eval|exec\w*|compile|system|spawn\w*|fork"
                       r"|child_process|shell_exec|passthru|proc_open|qx|open3|require|import\s*\(|process\s*\."
                       r"\s*binding|deno|bun|%x|invoke|start-process|iex)(?![\w])|`[^`]*push[^`]*`"
                       r"|open\s*\([^)]*\|")
HEREDOC = re.compile(r"(?<!<)<<-?\s*(['\"]?)([A-Za-z_]\w*)\1")
REMOTE_SETTING = re.compile(r"(?i)\s*remote\..+\.(?:mirror|push)(?:=|$)")
PUSH_CONFIG_KEY = re.compile(r"(?i)^(?:alias\.|remotes?\.|url\.|include)")
CONFIG_READS = {"--get", "--get-all", "--get-regexp", "--get-urlmatch", "--list", "-l", "get", "list"}
FALSE = {"false", "no", "off", "0"}
MESSAGE_PROGS = {"git", "gh"}
WRITERS = {"cat", "tee", "git", "gh"}  # a heredoc these read is text, not a script
MOST_MARKS = 16  # past so many heredoc marks on one line, each body is read as the script of a shell
START = {"start-process", "saps"}
FEEDERS = {"xargs", "parallel"}
LAUNCH = {"&", "!", "time", "nohup", "command", "exec", "builtin", "env", "sudo", "doas", "nice", "ionice",
          "stdbuf", "xargs", "parallel", "timeout", "if", "then", "else", "elif", "while", "until", "do",
          "{", "(", "call"}
# FP1 (V-K8w): programs that only print or search their quoted words, and the pipes they may feed.
PROSE_PROGS = {"echo", "printf", "write-host", "write-output", "write-error", "write-warning", "write-verbose",
               "write-debug", "write-information", "grep", "egrep", "fgrep", "rg", "ag", "ack", "findstr",
               "select-string", "sls", "gh"}
SINKS = {"head", "tail", "wc", "sort", "uniq", "cat", "less", "more", "cut", "tr", "column", "nl",
         "select-object", "out-null", "out-string", "out-host", "measure-object", "format-table", "format-list"}
GIT_PROSE = {"commit", "log", "tag", "notes", "grep", "show", "stash", "merge", "revert", "shortlog",
             "rev-list", "cherry-pick", "status", "diff", "describe"}
QUOTES = re.compile(r"'[^']*'|\"(?:\\.|[^\"\\])*\"")
CONFIG_CHANGES: list[str] = []


def without_message_heredocs(cmd: str) -> str:
    """Blank the body of a heredoc whose line runs only git or gh, with no pipe or redirect:
    `git commit -F - <<'EOF'` reads a message, and a message that names `git push` is not a push
    (observation 0355). Any other heredoc keeps its body, since a shell may run it. Line count kept."""
    lines, out, i = cmd.split("\n"), [], 0
    ends = hl.LineIndex(lines)
    while i < len(lines):
        line = lines[i]
        out.append(line)
        i += 1
        marks = list(HEREDOC.finditer(line))
        if len(marks) != 1:
            continue
        head = line[:marks[0].start()] + line[marks[0].end():]
        segs = hl.segments(head.replace("&&", ";").replace("||", ";"))
        if ("|" in head.replace("||", "") or ">" in head or not segs or
                any(hl.prog((hl.tokens(s) or [""])[0]) not in MESSAGE_PROGS for s in segs)) and \
                not commit_stdin_segment(line):
            continue
        j = ends.find(marks[0].group(2), i)
        if j >= len(lines):
            continue  # no end line: leave it for the parser to judge
        out += [""] * (j - i)
        i = j
    return "\n".join(out)


COMMIT_STDIN = {"-F-", "--file=-", "--file=/dev/stdin", "-F/dev/stdin"}
GIT_HEAD_OPTS = {"-C"}  # a git option before the subcommand that takes a value (`git -C dir commit`)


def commit_stdin_segment(line: str) -> bool:
    """The heredoc on this line feeds `git commit -F -` (or `-F /dev/stdin`, `--file=-`, `--file -`) in its
    own segment, with no pipe into or out of that segment and no redirect in it (observation 0381). The
    other segments of the line (a `cd`, a `git add`) do not read the body, so they do not keep it."""
    ops = hl.split_ops(line)
    at = next((k for k, (s, _) in enumerate(ops) if HEREDOC.search(s)), None)
    if at is None or ops[at][1] == "|" or (at and ops[at - 1][1] == "|"):
        return False
    seg = HEREDOC.sub(" ", ops[at][0], count=1)
    if ">" in seg or "<" in seg or HEREDOC.search(seg):
        return False
    toks = [arg(t) for t in hl.tokens(seg)]
    if not toks or hl.prog(toks[0]) != "git":
        return False
    n = 1
    while n < len(toks) and toks[n] in GIT_HEAD_OPTS:
        n += 2
    if n >= len(toks) or toks[n] != "commit":
        return False
    rest = toks[n + 1:]
    return any(t in COMMIT_STDIN or (t in ("-F", "--file") and k + 1 < len(rest) and
                                     rest[k + 1] in ("-", "/dev/stdin"))
               for k, t in enumerate(rest))


# A file named on another segment of the line by one of these is read or staged, not run (FP-A).
NOT_RUN = {"git", "cat", "head", "tail", "wc", "ls", "dir", "less", "more", "grep", "egrep", "rg", "findstr",
           "select-string", "sls", "type", "get-content", "gc", "diff", "stat", "code", "echo", "printf", "sort"}


def inert_writer_bodies(text: str) -> str:
    """Blank the body of a heredoc that cat or tee only writes to a file this line never runs (V-K8w2
    FP-A): `cat <<'EOF' > README.md` holding "run git push when done" is notes, not a push. The body
    stays when the head pipes on, writes nowhere, or the written file's name shows on another segment
    whose program may run it (`bash t.sh`, `./t`, `F=t; sh $F`). A script written and run on one line is
    still refused through ex.pending, which is read from the full text. Line count kept."""
    lines, out, i = text.split("\n"), [], 0
    ends, spare = hl.LineIndex(lines), 8 * len(text) + 50_000  # spent: a body too much to judge stays
    while i < len(lines):
        line = lines[i]
        out.append(line)
        i += 1
        marks = list(HEREDOC.finditer(line))
        if len(marks) != 1:
            continue
        j = ends.find(marks[0].group(2), i)
        if j >= len(lines) or spare < 0:
            continue
        ops = hl.split_ops(line)
        at = next((k for k, (s, _) in enumerate(ops) if HEREDOC.search(s)), None)
        if at is None or ops[at][1] == "|" or (at and ops[at - 1][1] == "|"):
            continue
        seg = ops[at][0]
        toks = hl.tokens(seg)
        progs = [hl.prog(t) for t in toks]
        if not progs or progs[0] not in ("cat", "tee"):
            continue
        names = {os.path.basename(p.replace("\\", "/")).lower() for p, _ in hl._writes(seg, toks, progs, True, True)}
        names.discard("")
        if not names:
            continue
        spare -= len(text)
        others = [s for k, (s, _) in enumerate(ops) if k != at] + [s for s, _ in hl.split_ops("\n".join(lines[j + 1:]))]
        others += [s for s, _ in hl.split_ops("\n".join(out[:-1]))]
        if any(re.search(r"(?i)(?<![\w.-])" + re.escape(n) + r"(?![\w.-])", s) and not _not_run(s)
               for n in names for s in others):
            continue
        out += [""] * (j - i)
        i = j
    return "\n".join(out)


def _not_run(seg: str) -> bool:
    toks = hl.tokens(seg)
    k = command_index(toks)
    return k is not None and hl.prog(toks[k]) in NOT_RUN and k == 0


# Interpreter flags that only check or tune a file run; any other flag (-e, -c, -p, -m, -r ...) may carry code.
FILE_RUN_FLAGS = {"--check", "-B", "-u", "-I", "-E", "-s", "-S", "-q", "-w", "--no-warnings"}


def _file_read_by_interpreter(seg: str) -> bool:
    """`node --check app.js`, `python tool.py`: a non-shell interpreter reads the file as its own source.
    No inline-code flag, no substitution; a shell would expand a glob, these never do."""
    toks = hl.tokens(seg)
    if not toks or hl.prog(toks[0]) not in hl.INTERPRETERS or re.search(r"[`$<>|]", seg):
        return False
    return all(not t.startswith("-") or t in FILE_RUN_FLAGS for t in toks[1:])


def glob_free_bodies(text: str) -> set[int]:
    """Line numbers of heredoc marks whose body is data to every program that reads it (push gate FP,
    2026-12): cat or tee writes it to files that the line only reads (NOT_RUN) or hands to a non-shell
    interpreter as source (`node --check app.js`), or cat pipes it only into SINKS. A `/**` comment there
    is not a command word, so the glob rule skips it; the literal push read stays. A shell that runs the
    file is still caught through ex.pending, read from the full text."""
    lines, free = text.split("\n"), set()
    ends, spare = hl.LineIndex(lines), 8 * len(text) + 50_000  # spent: the glob rule reads the bodies that are left
    for i, line in enumerate(lines):
        marks = list(HEREDOC.finditer(line))
        if len(marks) != 1:
            continue
        j = ends.find(marks[0].group(2), i + 1)
        if j >= len(lines) or spare < 0:
            continue
        ops = hl.split_ops(line)
        at = next((k for k, (s, _) in enumerate(ops) if HEREDOC.search(s)), None)
        if at is None or (at and ops[at - 1][1] == "|"):
            continue
        seg = ops[at][0]
        toks = hl.tokens(seg)
        progs = [hl.prog(t) for t in toks]
        if not progs or progs[0] not in ("cat", "tee"):
            continue
        if ops[at][1] == "|":
            # `cat <<EOF | sort | head`: every later stage of this pipeline only sorts or counts, writes no
            # file and runs nothing.
            k, sinks = at, True
            while k < len(ops) and ops[k][1] == "|":
                k += 1
                nxt = ops[k][0] if k < len(ops) else ""
                ntoks = hl.tokens(nxt)
                if (not ntoks or hl.prog(ntoks[0]) not in SINKS - {"cat", "less", "more"}
                        or re.search(r"[<>`$]", nxt)):
                    sinks = False
                    break
            if sinks and progs[0] == "cat" and not hl._writes(seg, toks, progs, True, True):
                free.add(i)
            continue
        names = {os.path.basename(p.replace("\\", "/")).lower() for p, _ in hl._writes(seg, toks, progs, True, True)}
        names.discard("")
        if not names:
            continue
        spare -= len(text)
        others = [s for k, (s, _) in enumerate(ops) if k != at]
        others += [s for s, _ in hl.split_ops("\n".join(lines[:i] + lines[j + 1:]))]
        if all(_not_run(s) or _file_read_by_interpreter(s) for n in names for s in others
               if re.search(r"(?i)(?<![\w.-])" + re.escape(n) + r"(?![\w.-])", s)):
            free.add(i)
    return free


def split_heredocs(text: str, free: set[int] | None = None) -> tuple[str, list[tuple[str, str]]]:
    """(the text with heredoc bodies blanked, [(program that reads the body, body)]). A body a writer
    (cat, tee, git, gh) reads is parsed for a literal push, never alias-resolved (V-K8w F5). A cat or tee
    body whose mark line is in `free` (glob_free_bodies) gets the reader `data`: a writer that also skips
    the glob rule."""
    lines, head, bodies, i = text.split("\n"), [], [], 0
    ends = hl.LineIndex(lines)
    while i < len(lines):
        line = lines[i]
        head.append(line)
        at_line = i
        i += 1
        for n, m in enumerate(HEREDOC.finditer(line)):
            j = ends.find(m.group(2), i)
            if j >= len(lines):
                break  # no end line: the rest stays in the head and is parsed as commands
            segs = hl.segments(line[:m.start()]) if n < MOST_MARKS else ["bash"]
            reader = hl.prog((hl.tokens(segs[-1]) or [""])[0]) if segs else ""
            if free and at_line in free and reader in ("cat", "tee"):
                reader = "data"
            bodies.append((reader, "\n".join(lines[i:j])))
            head += [""] * (j - i + 1)
            i = j + 1
    return "\n".join(head), bodies


class PushBlock(Exception):
    rule = "push_gate.shape"


class RefBlock(PushBlock):
    rule = "push_gate.irreversible"


class HeadMoveBlock(PushBlock):
    """A command that moves HEAD runs before a push on the same line (observation 0407). The range is
    read before the line runs, so it misses what the line adds. A soft rule: it follows the range mode."""
    rule = "push_gate.range"
    hard = False


# Git commands that can move HEAD or the branch a push sends (observation 0407). `checkout` and `reset`
# with a `--` path list only touch files, so they do not count; of `stash`, only `stash branch` does.
HEAD_MOVERS = {"commit", "merge", "cherry-pick", "am", "rebase", "pull", "revert", "reset", "checkout", "switch",
               "update-ref", "stash"}
PATH_FORM = {"checkout", "reset"}


def moves_head(sub: str, rest: list[str]) -> bool:
    if sub not in HEAD_MOVERS:
        return False
    if sub in PATH_FORM and "--" in rest:
        return False
    if sub == "stash":
        return rest[:1] == ["branch"]
    return True


GH_API_VALUE_OPTS = {"-X", "--method", "-H", "--header", "-f", "--raw-field", "-F", "--field", "--input", "-q",
                     "--jq", "-t", "--template", "--cache", "-p", "--preview", "--hostname"}


def gh_ref_check(toks: list[str]) -> None:
    """Remote ref writes through gh that skip git push (V-K8w2 scope row), refused as hard rules: `gh api`
    DELETE on a `git/refs/…` endpoint, `gh api` PATCH on one with a `force=true` field, and
    `gh repo sync --force` (it hard-resets the remote branch). Literal words only."""
    k = command_index(toks)
    if k is None or hl.prog(toks[k]) != "gh":
        return
    words = [arg(t) for t in toks[k + 1:]]
    if words[:2] == ["repo", "sync"] and any(w == "--force" or w.lower().startswith("--force=") and
                                             w.split("=", 1)[1].lower() not in FALSE for w in words[2:]):
        raise RefBlock("push gate: `gh repo sync --force` resets a remote branch and drops its commits. "
                       "Refused; if the owner wants it, the owner runs it.")
    if words[:1] != ["api"]:
        return
    method, endpoint, fields, n = "", "", [], 1
    while n < len(words):
        w = words[n]
        name, eq, val = w.partition("=")
        if w.startswith("-X") and len(w) > 2 and not w.startswith("--"):
            method = w[2:]
        elif name in GH_API_VALUE_OPTS:
            if not eq:
                val = words[n + 1] if n + 1 < len(words) else ""
                n += 1
            if name in ("-X", "--method"):
                method = val
            elif name in ("-f", "--raw-field", "-F", "--field"):
                fields.append(val)
        elif not w.startswith("-") and not endpoint:
            endpoint = w
        n += 1
    method = method.upper()
    if "git/refs" not in endpoint.lower():
        return
    forced = any(f.split("=", 1)[0].strip().lower() == "force" and f.partition("=")[2].strip().lower()
                 not in FALSE for f in fields)
    if method == "DELETE" or (method == "PATCH" and forced):
        raise RefBlock(f"push gate: `gh api {method} {endpoint}` {'deletes' if method == 'DELETE' else 'force-moves'} "
                       "a remote ref without git push. Refused; if the owner wants it, the owner runs it.")


def arg(tok: str) -> str:
    return hl.despliced(hl.unquote(tok))


_ALIASES: dict[str, dict[str, str]] = {}
_ALIAS_UNREAD: dict[str, str] = {}  # repo key -> why the alias table could not be read


def aliases(repo: str) -> dict[str, str]:
    """Every alias the repo sees, read once per run (V-K8w F5: one git call per word ran past the
    hook timeout on a long heredoc). A table that cannot be read is recorded in _ALIAS_UNREAD, and
    alias_of() then refuses any non-builtin subcommand: a timeout must not let an alias through."""
    key = os.path.normcase(os.path.abspath(repo or "."))
    if key not in _ALIASES:
        table: dict[str, str] = {}
        if repo and not os.path.isdir(repo):
            # No such folder. A line can create it first (`git worktree add ../w && cd ../w && git pp`;
            # the new worktree shares the repo's aliases), so the table is unreadable and a non-builtin
            # subcommand is refused. So is a path set at run time (`d=x; cd $d && git pp`): the literal
            # text names no folder, but the real one may exist and carry aliases (owner ruling 2026-11-13).
            _ALIAS_UNREAD[key] = "folder set at run time" if re.search(r"[$`%]", repo) else "no such folder"
            _ALIASES[key] = table
            return table
        try:
            p = subprocess.run(["git", "config", "--get-regexp", r"^alias\."], cwd=repo or None,
                               capture_output=True, text=True, timeout=hl.budget_timeout(15),
                               creationflags=hl.NO_WINDOW)
            # Exit 1 with no output is git's "no key matches": an empty table, not a failure.
            if p.returncode == 0:
                for line in p.stdout.splitlines():
                    name, _, value = line.partition(" ")
                    table[name[len("alias."):].lower()] = value
            elif not (p.returncode == 1 and not p.stdout.strip() and not p.stderr.strip()):
                _ALIAS_UNREAD[key] = f"git exited {p.returncode}"
        except subprocess.TimeoutExpired:
            _ALIAS_UNREAD[key] = "timeout"
        except (OSError, subprocess.SubprocessError) as exc:
            _ALIAS_UNREAD[key] = type(exc).__name__
        _ALIASES[key] = table
    return _ALIASES[key]


def unreadable(cause: str, sub: str) -> PushBlock:
    return PushBlock(f"push gate: could not read git aliases ({cause}); a non-builtin subcommand "
                     f"(`{sub[:40]}`) cannot be checked, so it may be a pushing alias. Blocked; "
                     "run the command the alias stands for, or retry.")


def alias_of(repo: str, sub: str) -> str | None:
    table = aliases(repo)
    cause = _ALIAS_UNREAD.get(os.path.normcase(os.path.abspath(repo or ".")))
    if cause and sub.lower() not in BUILTINS:
        raise unreadable(cause, sub)
    return table.get(sub.lower())


# FIX-GW2: which config a git call reads its aliases from. Stepping through the line's folder changes
# cannot be made exact (subshells, pipes, `&`, a cd that fails, eval, nested shells, find -execdir,
# Start-Process -WorkingDirectory), so the alias check is order-independent: every folder or git dir the
# line names anywhere, plus the hook's own folder, is a candidate, read lexically and through junctions
# and symlinks. A non-builtin subcommand that is a pushing alias in ANY candidate is refused; a candidate
# set at run time is refused as unreadable. The step-by-step folder (cd_step, scope_parens) still names
# the repo a plain `git push` is range-checked in.
CD_WORDS = {"cd", "chdir", "pushd", "popd", "set-location", "sl", "push-location", "pop-location"}
CD_LEADS = {"if", "then", "else", "elif", "do", "while", "until", "!", "{", "(", "builtin", "command"}
CD_OPTS = re.compile(r"(?i)^(?:-(?:[PLe@]+|path|literalpath)|/d)$")
DIR_OPT_JOINED = re.compile(r"^(?:--chdir|--git-dir|--work-tree)=(.+)$")
DIR_OPT_ALONE = {"--chdir", "--git-dir", "--work-tree"}
DIR_ENV = re.compile(r"(?i)^(?:\$env:)?GIT_(?:DIR|WORK_TREE|COMMON_DIR)=(.*)$")
CODE_DIR = re.compile(r"""(?i)(?:\bcwd\s*[=:]\s*|chdir\s*\(\s*|-workingdirectory\s+)(['"])([^'"\n]{1,300})\1""")
RUN_TIME_DIR = re.compile(r"[$`]|%[A-Za-z_]\w*%|\{\}")
# Inline code that builds a program name at run time: a split literal (`'g'+'it'`), an empty-separator
# join, getattr, a decode. With a process call it may run any git subcommand (FIX-GW2).
CODE_DYNAMIC = re.compile(r"""(?i)\bgetattr\b|(['"])\1\s*\.\s*join\b|b64decode|frombase64|fromcharcode|\bchr\s*\("""
                          r"""|\[::-1\]|codecs\s*\.\s*decode|bytes\s*\.\s*fromhex""")
SPLIT_LITERAL = re.compile(r"""(['"])\s*\+\s*(['"])""")


MISSING = "\x00missing"  # a cd-like word with no folder after it (bare cd, popd)
SEPARATOR = re.compile(r"^[;&|()<>{}\n]+$")
# A line that changes how a folder name resolves (FIX-GW2 round 3): CDPATH, OLDPWD, a PowerShell drive,
# subst, net use, a junction or symlink made on the line. A non-builtin subcommand there is refused.
NAME_REMAP = re.compile(r"(?i)(?<![\w-])(?:CDPATH|OLDPWD)\s*=|(?<![\w-])(?:new-psdrive|ndr|subst|mklink"
                        r"|net\s+use)(?![\w-])|(?<![\w-])ln\s+(?:-\w*s|--symbolic)")


def dir_words(words: list[str]) -> list[str]:
    """The folder and git-dir words (raw, quotes kept) a list of shell words names, in any position.
    A cd-like word with no folder after it gives MISSING."""
    out = []
    for k, w in enumerate(words):
        nxt = words[k + 1] if k + 1 < len(words) else ""
        lw = hl.unquote(w).lower().strip("({")
        if lw in CD_WORDS:
            got = MISSING
            for a in words[k + 1:k + 8]:
                if not a or SEPARATOR.match(a) or a in ("}", ")"):
                    break
                if not CD_OPTS.match(a) and not REDIR_WITH_TARGET.match(a) and not REDIR.match(a):
                    got = a
                    break
            out.append(got)
        elif (w == "-C" or w in ("-D", "--chdir") and "sudo" in (x.lower() for x in words[:k])) and nxt:
            out.append(nxt)
        elif w.startswith("-C") and len(w) > 2:
            out.append(w[2:])
        elif w in DIR_OPT_ALONE and nxt:
            out.append(nxt)
        elif DIR_OPT_JOINED.match(w):
            out.append(DIR_OPT_JOINED.match(w).group(1))
        elif DIR_ENV.match(w):
            val = DIR_ENV.match(w).group(1)
            out.append(val or (words[k + 2] if nxt == "=" and k + 2 < len(words) else nxt))
        elif re.fullmatch(r"(?i)-wo\w*", w) and nxt:  # Start-Process -WorkingDirectory
            out.append(nxt)
        elif lw == "find":
            for a in words[k + 1:k + 8]:
                if not a or a[0] in "-!(\\;":
                    break
                out += [a, a + "/.."]  # -execdir runs in each match's own folder
    return [x for x in out if x.strip()]


def word_cause(raw: str, ps: bool) -> str:
    """Why a folder word is not a plain literal path, or "" (FIX-GW2 round 3)."""
    if raw == MISSING:
        return "a cd with no folder (bare cd, popd)"
    u = hl.unquote(raw).strip()
    if RUN_TIME_DIR.search(u):
        return "folder set at run time"
    if u == "-" or re.fullmatch(r"[+-]\d+", u):
        return "a cd to the previous or a stacked folder (cd -, pushd +N)"
    if re.search(r"['\"]", u) or "`" in raw:
        return "a quote splice or escape in a folder word"
    if "\\" in u and not ps:
        return "a backslash escape in a folder word"
    if re.search(r"[*?\[]|\{[^}]*,", u):
        return "a glob or brace pattern in a folder word"
    if u.startswith("~"):
        return "a home-folder path (~)"
    if re.match(r"^[A-Za-z][\w.-]+:", u):
        return "a drive or provider path that is not a drive letter"
    return ""


def physical(base: str, rel: str) -> str:
    """`rel` from `base` the way the file system walks it: a junction or symlink is followed before a
    `..` after it (`cd -P L/..`), where os.path.normpath drops the pair."""
    drive, tail = os.path.splitdrive(rel)
    if drive or tail[:1] in ("/", "\\"):
        cur, rel = os.path.realpath(drive + os.sep), tail
    else:
        cur = os.path.realpath(base)
    for part in re.split(r"[\\/]+", rel):
        if part in ("", "."):
            continue
        cur = os.path.dirname(cur) if part == ".." else os.path.realpath(os.path.join(cur, part))
    return cur


def line_dirs(texts: list[str], bases: list[str]) -> tuple[list[str], str]:
    """(every folder the line names that exists, resolved lexically and physically against the hook's
    folder and each other, plus the bases; the cause when a named folder is set at run time or is one
    the line may create first, else "")."""
    words: list[str] = []
    for text in texts:
        for seg in hl.segments(text):
            words += dir_words(hl.tokens(seg))
        words += dir_words(re.findall(r"[;&|()<>{}\n]+|[^\s;&|()<>{}\n]+", re.sub(r"['\"]", " ", text)))
        words += [m.group(2) for m in CODE_DIR.finditer(text)]
    ps = hl.is_powershell()
    cause = next(("the line changes how folder names resolve (CDPATH, OLDPWD, New-PSDrive, subst, net use, "
                  "mklink, ln -s)" for t in texts if NAME_REMAP.search(t)), "")
    raw = []
    for w in dict.fromkeys(words):
        why = word_cause(w, ps)
        if why:
            cause = cause or why
            continue
        u = hl.unquote(w).strip()
        raw.append(re.sub(r"^/([a-zA-Z])(?=/|$)", r"\1:", u) if os.name == "nt" else u)
    found = {os.path.normcase(os.path.abspath(b)): os.path.abspath(b) for b in bases if os.path.isdir(b)}
    for b in list(found.values()):
        found.setdefault(os.path.normcase(os.path.realpath(b)), os.path.realpath(b))
    for _ in range(2):  # a folder named relative to another named folder (`cd ../other; cd sub`)
        for base in list(found.values())[:40]:
            for r in raw:
                for p in (os.path.normpath(os.path.join(base, r)), physical(base, r)):
                    if os.path.isfile(p):
                        p = os.path.dirname(p)
                    if os.path.isdir(p):
                        found.setdefault(os.path.normcase(p), p)
    if not cause:  # round 4: whatever the line runs, a folder not there now may be made before git runs
        for r in raw:
            if not any(os.path.exists(os.path.join(b, r)) for b in list(found.values()) + list(bases)):
                cause = "a folder that does not exist yet"
                break
    return list(found.values())[:60], cause or config_write_cause(texts)


GIT_CONFIG_FILE = re.compile(r"(?i)(?:^|[\\/\s'\"=])(?:\.git[\\/]+(?:[\w.-]+[\\/]+)*config(?:\.worktree)?"
                             r"|\.gitconfig|\.config[\\/]+git[\\/]+config)(?![\w.-])")
FILE_WRITE = re.compile(r"(?i)>|(?<![\w-])(?:tee|cp|copy|copy-item|cpi|mv|move|move-item|mi|install|ln|sed|perl"
                        r"|set-content|sc|add-content|ac|out-file|python\w*|py|node|ruby|dd|rsync|robocopy|xcopy)"
                        r"(?![\w-])")
CONFIG_WRITE_FLAGS = {"--add", "--unset", "--unset-all", "--replace-all", "--rename-section", "--remove-section",
                      "--edit", "-e", "--file", "-f", "--blob", "set", "unset", "rename-section", "remove-section",
                      "edit"}


def config_write_cause(texts: list[str]) -> str:
    """Why the line may change a git config before a later git call reads its aliases, or "" (FIX-GW2
    round 4): a write to a git config file (redirection, copy, tee, sed -i, Set-Content, a script), or a
    `git config` write in any form (two values, --add, --file, set, an include key)."""
    for text in texts:
        if GIT_CONFIG_FILE.search(text) and FILE_WRITE.search(text):
            return "a git config file written on the same line"
        for seg in hl.segments(text):
            toks = [hl.unquote(t) for t in hl.tokens(seg)]
            for i, t in enumerate(toks):
                if hl.prog(t) != "git":
                    continue
                j = i + 1
                while j < len(toks) and toks[j].startswith("-"):
                    j += 2 if toks[j] in GIT_OPTS_WITH_VALUE else 1
                if j >= len(toks) or toks[j].lower() != "config":
                    continue
                rest = toks[j + 1:]
                if any(a.lower() in CONFIG_READS for a in rest) and not any(a in CONFIG_WRITE_FLAGS for a in rest):
                    continue
                pos = [a for a in rest if not a.startswith("-")]
                if any(a in CONFIG_WRITE_FLAGS for a in rest) or len(pos) >= 2 or \
                        any(INCLUDE_KEY.match(a) for a in pos):
                    return "a git config write on the same line"
    return ""


# FIX-GW3 (warden 1.1.5): path text loses to a split string (`'.gi'+'t/config'`), a folder change
# (`cd .git && … >> config`) or a .NET call, so the same-line config write is now a class. Before a
# non-builtin subcommand the line is refused when it runs inline code that can write a file or start a
# process, a .NET or COM write, a PowerShell file writer (any target), a nested shell body that writes,
# or any write whose target is named like a config or sits in a .git folder. Code that only prints passes.
CODE_WRITES = re.compile(r"(?i)\bopen\s*\(|\bfopen\b|\b(?:write|append)\w*\s*\(|\.write\b|\bfile_put_contents\b"
                         r"|\bfs\s*\.|\bfs/promises\b|\bshutil\b|\bos\s*\.\s*(?:rename|replace|link|symlink"
                         r"|makedirs|mkdir|remove|unlink|truncate|open|write)\b|\bFile\s*\.\s*\w+|\bIO\s*\.\s*\w+"
                         r"|\bsyswrite\b|\bcopy\w*\s*\(|\brename\s*\(|\bsymlink\s*\(|\btouch\s*\(|\bPath\s*\(|\bpathlib\b"
                         r"|\bcreateWriteStream\b")
# A process the code starts, beyond CODE_RUNS: a backtick or qx run (perl, ruby, php).
CODE_STARTS = re.compile(r"`|\bqx\b|\bsystem\s*\(|\bspawn\w*\s*\(|\bexec\w*\s*\(")
# A started process whose text writes a file or a git config (`'echo … >> conf'+'ig'`, `'config'`).
CODE_SHELL_WRITE = re.compile(r"(?i)>|(?<![\w-])config(?![\w-])|(?<![\w-])(?:tee|cp|mv|install|ln|dd|sed|copy"
                              r"|move|set-content|add-content|out-file)(?=\s|['\"],)")
# Code whose written path may be a git config even though no literal names it: `.git`, a folder change,
# or a path built at run time (a concatenation, replace, format, template or decode).
CODE_PATH_RISK = re.compile(r"""(?i)\.git(?![\w-])|\bconfig\b|\bchdir\b|\bcwd\b|['"`]\s*\+|\+\s*['"`]"""
                            r"""|\w\s*\+\s*\w|\.\s*(?:replace|format|join|concat)\s*\(|\$\{|\bf['"]|%\s*[(\w]"""
                            r"""|\bsprintf\b|\bjoin\b|\bpath\b""")
DOTNET_WRITE = re.compile(r"(?i)\[\s*(?:System\s*\.\s*)?IO\s*\.|New-Object\s+(?:-\w+\s+\S+\s+)*-Com(?:Object)?\b"
                          r"|(?<![\w-])(?:Set-Content|Add-Content|Out-File|Tee-Object)(?![\w-])")
WRITE_TO = {"tee", "cp", "mv", "install", "ln", "copy", "move", "copy-item", "cpi", "move-item", "mi", "rsync",
            "xcopy", "robocopy", "rename-item", "ren", "new-item", "ni", "truncate", "touch", "scp"}
SHELL_REDIR = re.compile(r"""(?<![<>&\d-])(?:\d*|&)>>?\|?\s*("[^"]*"|'[^']*'|[^\s;|&<>()]+)""")
NULL_TARGET = re.compile(r"(?i)^(?:/dev/null|\$null|nul|&\d+|&-|/dev/std(?:out|err))$")
GIT_FOLDER_PART = re.compile(r"(?i)(?:^|[\\/])\.git(?:[\\/]|$)")


def _shell_targets(seg: str) -> tuple[list[str], bool]:
    """(the files a shell segment writes, whether it writes at all): redirections, tee, cp/mv/install/ln
    and their PowerShell twins (every operand), `dd of=`, `sed -i`/`perl -i` files."""
    out = [m.group(1) for m in SHELL_REDIR.finditer(seg)]
    toks = hl.tokens(seg)
    progs = [hl.prog(t) for t in toks]
    for k, p in enumerate(progs):
        rest = toks[k + 1:]
        if p in WRITE_TO:
            out += [t for t in rest if not t.startswith("-") and not SEPARATOR.match(t)]
        elif p == "dd":
            out += [t[3:] for t in rest if t.startswith("of=")]
        elif p in ("sed", "perl") and any(re.match(r"^-\w*i|^--in-place", t) for t in rest):
            out += [t for t in rest[1:] if not t.startswith("-")]
    out = [t for t in out if t and not NULL_TARGET.match(hl.unquote(t).strip())]
    return out, bool(out)


def _config_target(raw: str, dirs: list[str]) -> str:
    """Why a written file may be a git config, or "": named config or .gitconfig, inside a .git folder
    as written or from any folder the line changes into, inside a bare git dir, or named at run time."""
    u = hl.unquote(raw).strip()
    if RUN_TIME_ARG.search(u) or RUN_TIME_DIR.search(u) or re.search(r"[*?\[\]'\"]|\{[^}]*,", u):
        return "a file written on the line whose name is set at run time"
    name = re.split(r"[\\/]", u.rstrip("\\/"))[-1].lower()
    if name.endswith("config") or GIT_FOLDER_PART.search(u):
        return "a git config file written on the same line"
    for d in dirs:
        p = os.path.normpath(os.path.join(d, u))
        folder = os.path.dirname(p)
        if GIT_FOLDER_PART.search(p) or (os.path.isfile(os.path.join(folder, "HEAD"))
                                         and os.path.isdir(os.path.join(folder, "objects"))):
            return "a file inside a .git folder written on the same line"
    return ""


# Fix round 2 (review of dd6af23): an archive, decoder or editor writes through an argument or option
# value (`tar -C .git`, `unzip -d .git`, `7z -o.git`, `certutil … .git/config`, `ed .git/config`,
# `Expand-Archive -DestinationPath .git`). So any word on the line that resolves inside a .git folder or
# to a git config file counts as a write, unless its program is on this short read-only list.
READ_ONLY = {"cat", "type", "head", "tail", "less", "more", "grep", "egrep", "fgrep", "rg", "findstr",
             "get-content", "gc", "test", "[", "[[", "ls", "dir", "stat", "wc", "diff", "cmp", "file",
             "echo", "printf", "write-host", "write-output", "test-path", "get-item", "get-childitem", "gci",
             "select-string", "sls"} | CD_WORDS
GIT_READ_VERBS = {"status", "log", "show", "diff", "rev-parse", "ls-files", "ls-tree", "cat-file", "describe",
                  "grep", "blame", "shortlog", "for-each-ref", "show-ref", "rev-list", "name-rev", "check-ignore",
                  "check-attr", "merge-base", "version", "help", "var"}
ASSIGN = re.compile(r"^(?:\$env:)?[A-Za-z_]\w*=")


def _word_paths(tok: str) -> list[str]:
    """The path a shell word may name: itself, an option's value after `=` or `:`, or a short option's
    joined value (`-o.git`, `-C.git`)."""
    u = hl.unquote(tok).strip()
    if not u.startswith("-"):
        return [u]
    out = [m.group(1) for m in [re.match(r"^-[^=:]+[=:](.+)$", u)] if m]
    if re.match(r"^-[A-Za-z]", u) and len(u) > 2 and not u.startswith("--"):
        out.append(u[2:])
    return out


def _is_git_path(u: str, dirs: list[str]) -> bool:
    """Whether `u`, resolved from any folder the line names (lexically and by realpath), is inside a .git
    folder, is a .git folder, or is a git config file (`.gitconfig`, `.config/git/config`, a bare git
    dir's config)."""
    if not u or RUN_TIME_ARG.search(u) or RUN_TIME_DIR.search(u):
        return False  # a run-time word is not resolvable; the write-target rule covers redirections
    low = u.replace("\\", "/").lower().rstrip("/")
    if low.endswith(".gitconfig") or low.endswith(".config/git/config"):
        return True
    return any(_in_git_folder(os.path.normpath(os.path.join(d, u))) for d in dirs)


GIT_FOLDERS: dict[str, bool] = {}  # what the disk said of a path in this run: a word said twice asks once


def _in_git_folder(path: str) -> bool:
    """Whether the path, as written or by realpath, is inside a .git folder, a .git folder or a bare git dir."""
    if path in GIT_FOLDERS:
        return GIT_FOLDERS[path]
    found = False
    for q in (path, os.path.realpath(path)):
        folder = q if os.path.isdir(q) else os.path.dirname(q)
        found = found or bool(GIT_FOLDER_PART.search(q)) or os.path.isfile(os.path.join(folder, "HEAD")) \
            and os.path.isdir(os.path.join(folder, "objects")) and os.path.isfile(os.path.join(folder, "config"))
    GIT_FOLDERS[path] = found
    return found


def git_path_word_cause(seg: str, dirs: list[str]) -> str:
    """Why a segment may write into a .git folder or a git config through any word, or ""."""
    toks = hl.tokens(seg)
    k = 0
    while k < len(toks) and ASSIGN.match(toks[k]):
        k += 1
    if k >= len(toks):
        return ""
    p = hl.prog(toks[k])
    rest = toks[k + 1:]
    if p in READ_ONLY:
        return ""
    if p == "git":
        j = 0
        while j < len(rest) and rest[j].startswith("-"):
            j += 2 if rest[j] in GIT_OPTS_WITH_VALUE or rest[j] in DIR_OPT_ALONE else 1
        if j < len(rest) and hl.unquote(rest[j]).lower() in GIT_READ_VERBS:
            return ""
        # A git dir the line names (`GIT_DIR=.git`, `--git-dir=.git`) is a candidate folder too, but git's
        # own words are not paths inside it.
        dirs = [d for d in dirs if not GIT_FOLDER_PART.search(d)]
    elif any(GIT_FOLDER_PART.search(d) for d in dirs):
        return f"`{p[:30]}` run on a line that may be inside a .git folder (`cd .git`)"
    for t in rest:
        if SEPARATOR.match(t) or ASSIGN.match(t) and p in ("export", "set", "declare", "local"):
            continue
        if any(_is_git_path(w, dirs) for w in _word_paths(t)):
            return f"`{p[:30]}` given a path inside a .git folder or a git config file on the same line"
    return ""


# Fix round 3 (review of b535a60): config injected through the environment. GIT_CONFIG_PARAMETERS
# (`"'alias.x=push'"` or `"'alias.x'='push'"`), GIT_CONFIG, GIT_CONFIG_SYSTEM and GIT_CONFIG_GLOBAL named
# anywhere on the line, in any form (prefix, export, env, declare, set, $env:, Set-Item env:,
# [Environment]::SetEnvironmentVariable, read), refuse a non-builtin. The COUNT/KEY_<n>/VALUE_<n> trio
# keeps its literal reading (`NAME=value`, M14e: an alias to a builtin passes); any other form of it
# (SetEnvironmentVariable, Set-Item env:, read) cannot be read and refuses.
CONFIG_ENV_NAME = re.compile(r"(?i)(?<![A-Za-z0-9_])GIT_CONFIG(?:_PARAMETERS|_SYSTEM|_GLOBAL)?(?![A-Za-z0-9_])")
CONFIG_ENV_TRIO = re.compile(r"(?i)(?<![A-Za-z0-9_])GIT_CONFIG_(?:COUNT|KEY_\d+|VALUE_\d+)(?![A-Za-z0-9_])(?!\s*=)")


def config_env_cause(texts: list[str]) -> str:
    """Why the line may inject git config through the environment, or "" (FIX-GW3 round 3)."""
    for text in texts:
        m = CONFIG_ENV_NAME.search(text) or CONFIG_ENV_TRIO.search(text)
        if m:
            return f"git config injected through the environment ({m.group(0)[:30]})"
    return ""


def class_write_cause(shells: list[str], codes: list[str], dirs: list[str], runs: bool = True) -> str:
    """Why the line may change any git config before a non-builtin subcommand runs (FIX-GW3), or "".
    `runs=False` is the check for a git call inside the inline code itself: a process the code starts
    counts only when its text writes or names config, so `exec('git with care')` prose still passes."""
    for body in codes:
        starts = bool(CODE_RUNS.search(body) or CODE_STARTS.search(body))
        if runs and (starts or CODE_WRITES.search(body)) or not runs and (
                starts and CODE_SHELL_WRITE.search(body) or CODE_WRITES.search(body) and
                (CODE_PATH_RISK.search(body) or CODE_DYNAMIC.search(body))):
            return "inline code on the line that can write files or start processes"
    for k, text in enumerate(shells):
        if DOTNET_WRITE.search(text):
            return "a .NET, COM or PowerShell file write on the line"
        for seg in hl.segments(text):
            why = git_path_word_cause(seg, dirs)
            if why:
                return why
            targets, writes = _shell_targets(seg)
            if writes and k > 0:
                return "a nested shell (bash -c, sh -c, cmd /c, pwsh -Command) whose body writes a file"
            for t in targets:
                why = _config_target(t, dirs)
                if why:
                    return why
    return ""


SUBTREE_VALUES = {"-P", "--prefix", "-m", "--message", "-b", "--branch", "--annotate", "--onto"}


def subtree_push(sub: str, rest: list[str]) -> bool:
    """`git subtree push`: its first word that is no flag and no flag's value is the verb."""
    if sub != "subtree":
        return False
    words = iter(rest)
    for w in words:
        if w in SUBTREE_VALUES:
            next(words, None)
        elif not w.startswith("-"):
            return w == "push"
    return False


def alias_pushes(repo: str, name: str) -> bool:
    """Whether `name` resolves, in `repo`'s config, to a push, a shell command naming push, git options
    on a push, or a chain deeper than ALIAS_DEPTH."""
    exp, depth = alias_of(repo, name), 0
    while exp is not None:
        depth += 1
        if depth > ALIAS_DEPTH:
            return True
        if exp.lstrip().startswith("!"):
            return bool(PUSH_HINT.search(hl.despliced(exp)))
        words = exp.split()
        while words and words[0].startswith("-"):
            if PUSH_HINT.search(exp):
                return True
            words.pop(0)
        if not words:
            return False
        sub = arg(words[0])
        if sub in ("push", "send-pack", "http-push") or subtree_push(sub, [arg(w) for w in words[1:]]):
            return True
        if sub in BUILTINS:
            return False
        exp = alias_of(repo, sub)
    return False


_LINE: dict = {}  # the line's candidate folders, their unread cause and quoted search globs (all_pushes)


def check_candidates(name: str, dirs: list[str], cause: str) -> None:
    """Refuse a non-builtin `name` that may be a pushing alias in any candidate folder."""
    if cause:
        raise unreadable(cause, name)
    if len({os.path.normcase(os.path.realpath(d)) for d in dirs}) < 2:
        return  # one folder: the caller resolves the alias there and range-checks a push
    for d in dirs:
        if alias_pushes(d, name):
            raise PushBlock(f"push gate: `{name[:40]}` is a git alias that pushes in `{os.path.basename(d)[:40]}`, "
                            "one of the folders this line names, and the gate cannot tell which folder git "
                            "runs in. Blocked; run the push as a plain `git push` line.")


def scope_parens(seg: str) -> tuple[int, int, str]:
    """(subshells the segment opens, subshells it closes, the segment without the leading `(` and the
    trailing `)` that do so). A `(`…`)` pair inside the segment, or inside quotes, is its own."""
    blank = re.sub(r"'[^']*'|\"(?:\\.|[^\"\\])*\"", lambda m: "_" * len(m.group(0)), seg)
    depth = closes = 0
    for ch in blank:
        if ch == "(":
            depth += 1
        elif ch == ")":
            if depth:
                depth -= 1
            else:
                closes += 1
    body = seg
    lead = len(body) - len(body.lstrip("( "))
    if body[:lead].count("(") and depth:
        body = body[lead:].lstrip()
    if closes:
        stripped = body.rstrip()
        n = len(stripped) - len(stripped.rstrip(") "))
        if stripped[len(stripped) - n:].count(")") >= closes:
            body = stripped[:len(stripped) - n].rstrip()
    return depth, closes, body


def cd_step(seg: str) -> str | None:
    """None when the segment changes no folder; "" for one the gate cannot follow (`popd`, `cd -`, a
    bare `cd`, two targets); else the target word. `cd -P`, `cd -L`, `builtin cd`, `command cd`, a
    leading control word and redirections after the target are read through."""
    toks = hl.tokens(seg)
    k = 0
    while k < len(toks) and toks[k].lower().strip() in CD_LEADS:
        k += 1
    if k >= len(toks) or hl.prog(toks[k]) not in CD_WORDS:
        return None
    if hl.prog(toks[k]) in ("popd", "pop-location"):
        return ""
    args = [a for a in strip_redirections(toks[k + 1:]) if a not in ("}", ")") and not CD_OPTS.match(a)]
    return args[0] if len(args) == 1 and args[0] != "-" else ""


def env_chdir(toks: list[str], i: int) -> str | None:
    """The folder `env -C dir`, `env -Cdir`, `env --chdir=dir` or `env --chdir dir` sets for toks[i]."""
    k = next((k for k in range(i - 1, -1, -1) if hl.prog(toks[k]) == "env"), None)
    if k is None:
        return None
    found, m = None, k + 1
    while m < i:
        t = hl.unquote(toks[m])
        if t == "--chdir" or re.fullmatch(r"-[A-Za-z]*C", t):
            found = toks[m + 1] if m + 1 < i else "$__unnamed"
            m += 2
            continue
        if t.startswith("--chdir="):
            found = toks[m].split("=", 1)[1]
        elif re.match(r"-[A-Za-z]*C.", t) and not t.startswith("--"):
            found = t[t.index("C") + 1:]
        m += 1
    return found


def code_git_subs(body: str) -> list[str]:
    """The subcommand of each git call inline code names (`os.system('git pp')`, `['git', 'pp']`)."""
    subs = []
    for m in re.finditer(r"(?i)(?<![\w.-])git(?:\.exe)?['\"]?(?=[\s,])", body):
        words = re.findall(r"[^\s,'\"()\[\]{};]+", body[m.end():m.end() + 300])[:8]
        k = 0
        while k < len(words) and words[k].startswith("-"):
            k += 2 if words[k] in GIT_OPTS_WITH_VALUE else 1
        if k < len(words):
            subs.append(words[k])
    return subs


SETS = re.compile(r"\$[\w:{}]+[-+*/%?]*=")
VALUE = ("$", "'", '"', "@", "[")  # a word that begins so is a value in PowerShell, no command


def command_index(toks: list[str]) -> int | None:
    """The index of the word a simple command runs, past assignments, launchers and their options."""
    k = 0
    while k < len(toks):
        t = toks[k]
        if t.lower() in LAUNCH or hl.prog(t) in LAUNCH:
            past = hl.behind_launcher(toks, k)  # also past the values of its options (`sudo -u me`)
            k = past if past < len(toks) else k + 1
            continue
        if not t.strip("({!") or hl.ASSIGNS.match(t) or re.match(r"^\$[\w:{}]+\s*=", t) or t.startswith("-") \
                or re.fullmatch(r"\d+(?:\.\d+)?[smhd]?", t):
            k += 1
            continue
        if re.fullmatch(r"\$[\w:]+", t) and k + 1 < len(toks) and toks[k + 1].startswith("="):
            k += 2  # PowerShell `$r = git rev-parse HEAD`: the value is the command
            continue
        return k
    return None


def shape_checks(toks: list[str], carries_push: bool = True, names: str = "", ps: bool = False) -> None:
    """Hard shapes on a text that names push (V-K8w F3, F4). A program built at run time counts only in
    the pipeline that itself names push (V-K8w2 FP-D): `$PYTHON x.py && git push` runs the push plainly."""
    ran = [tail[k] for tail in [toks] + [toks[s:] for s in hl.after_values(toks)]
           for k in [command_index(tail)] if k is not None]
    # Behind a redirection too (`2>/dev/null $G`). `$r = …` sets a variable; it is no program. PowerShell runs
    # what a variable or a string names only behind `&` or `.`: `? { ($_ -match 'x') }` reads its value.
    ran += [toks[k] for k in sorted(hl.command_words(toks)) if not SETS.match("".join(toks[k:k + 2]))
            and not (ps and toks[k].lstrip("({")[:1] in VALUE and toks[k - 1:k] not in (["&"], ["."]))]
    for t in ran:
        if carries_push and hl.word(t) == "\x00":
            raise PushBlock(f"push gate: a program name built at run time (`{t[:40]}`) on a line that "
                            "names push cannot be checked. Blocked; write the program name out."
                            + (f" The word push is in: `{names[:80]}`." if names else ""))
    progs = [hl.prog(t) for t in toks]
    for i, p in enumerate(progs):
        later = progs[i + 1:]
        if p in START and any(q in ("git", "git-push") for q in later):
            raise PushBlock("push gate: Start-Process hands git its arguments as data the gate cannot read "
                            "on a line that names push. Blocked; run the push as a plain `git push` line."
                            + (f" The word push is in: `{names[:80]}`." if names else ""))
        if p in FEEDERS and any(q in ("git", "git-push") for q in later):
            raise PushBlock(f"push gate: {p} adds git's arguments at run time on a line that names push. "
                            "Blocked; run the push as a plain `git push` line."
                            + (f" The word push is in: `{names[:80]}`." if names else ""))
        if p in FEEDERS and carries_push and feeder_fills(toks, i):
            raise PushBlock(f"push gate: {p} fills the program name, or a word before the verb, from its input "
                            "on a line that names push, so the program it runs cannot be checked. Blocked; run "
                            "the push as a plain `git push` line."
                            + (f" The word push is in: `{names[:80]}`." if names else ""))


# Permission review 2026-12-17 (W2 follow-up): xargs and GNU parallel put each input line where a replace
# string stands (`-I R`, `-IR`, `-i`, `-iR`, `--replace[=R]`, BSD `-J R`; parallel's `{}`, `{.}` and the
# like). A replace string in the command word, or in any word before the verb, is a program the gate cannot
# read, as a run-time program name is. Options that take the next word as their value, for finding the
# command word when the verb is not in the feeder's own segment.
FEEDER_VALUED = {"-a", "-d", "-E", "-L", "-n", "-N", "-P", "-s", "-R", "-S", "-j", "--arg-file", "--delimiter",
                 "--eof", "--max-lines", "--max-args", "--max-procs", "--max-chars", "--jobs", "--process-slot-var"}


def feeder_fills(toks: list[str], i: int) -> bool:
    """Whether xargs or parallel at toks[i] takes its command word, or a word before the verb, from its
    input. GNU parallel with no command word runs its input lines as commands."""
    reps = {"{"} if hl.prog(toks[i]) == "parallel" else set()
    words, j = [], i + 1
    while j < len(toks):
        w = hl.despliced(toks[j])
        m = re.fullmatch(r"-[0rtpxo]*([IJi])(.*)", w)
        if m or w == "--replace" or w.startswith("--replace="):
            if not m:
                reps.add(w[len("--replace="):] or "{}")
            elif m.group(2) or m.group(1) == "i":
                reps.add(m.group(2) or "{}")
            elif j + 1 < len(toks):
                j += 1
                reps.add(hl.despliced(toks[j]))
        else:
            words.append(j)
        j += 1
    cmd, skip = None, False
    for n in words:  # the command word: past options, their values, numbers and launchers
        w = hl.despliced(toks[n])
        if skip or w in FEEDER_VALUED:
            skip = not skip
            continue
        if w.startswith("-") or re.fullmatch(r"\d+", w) or hl.prog(toks[n]) in LAUNCH:
            continue
        cmd = None if w.startswith(":::") else n
        break
    if cmd is None:
        return hl.prog(toks[i]) == "parallel"
    # Every word up to the verb, or up to the command word when the verb is not in this segment.
    cut = next((n for n in words if n >= cmd and PUSH_HINT.search(hl.despliced(toks[n]))), cmd)
    return any(r and r in hl.despliced(toks[n]) for n in words if n <= cut for r in reps)


def pre_program(toks: list[str]) -> str | None:
    """The program `rg --pre X` (or `--pre=X`) runs on every file it searches, as written; None if none."""
    k = command_index(toks)
    if k is None or hl.prog(toks[k]) != "rg":
        return None
    for j in range(k + 1, len(toks)):
        w = hl.despliced(toks[j])
        if w == "--":
            return None
        if w == "--pre" and j + 1 < len(toks):
            return hl.despliced(toks[j + 1])
        if w.startswith("--pre="):
            return w[len("--pre="):]
    return None


def pre_check(toks: list[str], cwd: str, carries_push: bool, names: str) -> None:
    """W2 follow-up (permission review 2026-12-17): rg --pre runs a program the way a command word does, so
    it is refused where that program run directly would be: a run-time name on a line that names push, a
    shell (every searched file runs as a script the gate does not read), or a file on disk whose code names
    push. A program on PATH and a missing file pass, as they do when run directly."""
    pre = pre_program(toks)
    if not pre:
        return
    if hl.word(pre) == "\x00":
        if carries_push:
            raise PushBlock(f"push gate: a program name built at run time (`{pre[:40]}`) on a line that "
                            "names push cannot be checked. Blocked; write the program name out."
                            + (f" The word push is in: `{names[:80]}`." if names else ""))
        return
    if hl.prog(pre) in hl.SHELLS:
        raise PushBlock(f"push gate: rg --pre runs `{pre[:40]}` on every file it searches, so each file runs as "
                        "a script the gate does not read. Blocked; run the script as its own line.")
    path = hl.resolve(pre, cwd)
    if os.path.isfile(path) and script_names_push(path):
        raise PushBlock(f"push gate: rg --pre runs the script `{os.path.basename(path)}` on every file it "
                        "searches, and its code names push. Blocked; run the push as a plain `git push` line.")


def _plain_git(seg: str) -> bool:
    """A segment whose program is git, written out, with no variable or substitution anywhere in it."""
    toks = hl.tokens(seg)
    k = command_index(toks)
    return k is not None and hl.prog(toks[k]) == "git" and not re.search(r"\$|`", seg)


# A push argument the shell fills in at run time (V-K8w2 B3, B4): `$x`, `${x}`, `$(…)` (flattened to
# `$__SUB` before this runs, backticks too), `"$@"`, `$*`, `$1`..`$9`, and cmd's `%x%`. Read raw, before
# hooklib.despliced drops `$@` and `$*` as empty splices.
RUN_TIME_ARG = re.compile(r"\$[A-Za-z_{(@*#?!0-9]|%[A-Za-z_]\w*%")
# A git program a glob in the command word may name (V-K8w2 B9: `/usr/bin/gi[t] push`).
GIT_NAMES = ("git", "git.exe", "git-push", "git-push.exe")
# A config include loads a file the gate never reads (V-K8w2 B5), so an alias defined there cannot be
# resolved: `-c include.path=…`, `-c includeIf.<cond>.path=…`, `--config-env include.path=ENV`, and
# a GIT_CONFIG_KEY_n or GIT_CONFIG_PARAMETERS assignment that sets one. A key filled in at run time
# (`-c "$CFG"`, `GIT_CONFIG_KEY_0=$K`) may be an include, so it counts as one.
INCLUDE_KEY = re.compile(r"(?i)^\s*include(?:if)?\.")
INCLUDE_ENV = re.compile(r"""(?i)(?<![\w])GIT_CONFIG_(?:KEY_\d+\s*=\s*['"]?\s*(?:include(?:if)?\.|\$|%[A-Za-z_])"""
                         r"""|PARAMETERS\s*=[^\n]*?(?:include(?:if)?\.|\$))""")
# An alias set through the environment (M14e): GIT_CONFIG_KEY_<n>=alias.<name> with GIT_CONFIG_VALUE_<n>,
# the env twin of `-c alias.<name>=…`. Read line-wide, like INCLUDE_ENV.
ENV_CONFIG_PAIR = re.compile(r"""(?i)(?<![\w])GIT_CONFIG_(KEY|VALUE|COUNT)(?:_(\d+))?\s*=\s*"""
                             r"""((?:'[^']*'|"(?:\\.|[^"\\])*"|[^\s;&|)'"])*)""")
# FIX-GW3 round 4: a trio word the gate reads literally is a bare word with no quote, backslash, `$` or
# backtick, or one whole '…' or "…" span with none of those inside. A splice (`'pu''sh'`), an ANSI-C
# string (`$'\x70ush'`) or an escape cannot be read the way the shell reads it.
PLAIN_ENV_WORD = re.compile(r"""^(?:[^'"\\$`\s]*|'[^'\\$`]*'|"[^"\\$`]*")$""")
# A config redirect that swaps the files git reads aliases from (M14e): the gate reads its own.
CONFIG_HOME_ENV = re.compile(r"(?i)(?<![\w-])(?:GIT_CONFIG_(?:GLOBAL|SYSTEM|NOSYSTEM)|XDG_CONFIG_HOME|HOME)"
                             r"\s*=(?!=)")


def env_aliases(text: str) -> tuple[dict[str, str], set[str]]:
    """({alias name: literal value}, {alias names whose value cannot be read}) for the aliases the line
    sets through GIT_CONFIG_KEY_<n>/GIT_CONFIG_VALUE_<n>. A value set at run time (`$V`, `"$V"`, a
    substitution) or missing cannot be read; a single-quoted value is literal."""
    keys: dict[str, str] = {}
    vals: dict[str, str] = {}
    table: dict[str, str] = {}
    unread: set[str] = set()
    for m in ENV_CONFIG_PAIR.finditer(text):
        kind = m.group(1).upper()
        if kind == "COUNT" or m.group(2) is None:
            if not PLAIN_ENV_WORD.match(m.group(3)):
                unread.add("*")  # any alias may be in play: every non-builtin is unread
            continue
        (keys if kind == "KEY" else vals)[m.group(2)] = m.group(3)
    for n, raw in keys.items():
        if not PLAIN_ENV_WORD.match(raw):
            unread.add("*")
            continue
        key = hl.unquote(raw).strip()
        if not key.lower().startswith("alias."):
            continue
        name, val = key[len("alias."):].lower(), vals.get(n)
        if val is None or not PLAIN_ENV_WORD.match(val):
            unread.add(name)
        else:
            table[name] = hl.unquote(val)
    return table, unread


def run_time_args(raw: list[str]) -> None:
    """Refuse a push whose arguments are filled in at run time: the gate would range-check the literal
    text (`$F` as a remote, `"$@"` as nothing) while the shell pushes what the value holds."""
    for t in strip_redirections(raw):
        if RUN_TIME_ARG.search(t):
            raise PushBlock(f"push gate: push arguments resolved at run time (`{t[:40]}`) cannot be checked. "
                            "Blocked; write the remote and the branch out.")


# `*` or `<folder>/*`, relative, no folder that names git: `/*`, `./*`, `../*` and `$D/*` do not match
QUOTED_SEARCH = re.compile(r"(?i)(?!.*git)(?:(?!\.{1,2}/)[\w.*-]+/)*\*")
# Programs that hand a quoted word to a shell, which expands it after all.
RUNS_TEXT = hl.SHELLS | {"eval", "iex", "invoke-expression", "ssh", "su", "watch", "parallel", "script"}


def quoted_searches(cmd: str) -> set[str]:
    """The search globs an xargs line only ever writes in quotes (`find -path '*/x/*' | xargs cat`). No shell
    expands a quoted word, so read on its own it names no program. None on a line that also runs a shell."""
    if "\\" in cmd or "`" in cmd or "$(" in cmd:
        return set()
    inner = re.findall(r"'([^']*)'|\"([^\"]*)\"", cmd)
    bare = re.split(r"[\s;|&()<>{}]+", re.sub(r"'[^']*'|\"[^\"]*\"", "\0", cmd))
    words = {re.sub(r"\.exe$", "", re.split(r"[\\/]", w)[-1].lower()) for w in re.split(r"[\s;|&()<>{}'\"]+", cmd)}
    if "xargs" not in words or words & RUNS_TEXT:
        return set()
    return {w for w in (a or b for a, b in inner) if QUOTED_SEARCH.fullmatch(w)} - set(bare)


def glob_git(toks: list[str], seg: str) -> None:
    """Refuse a glob (`*`, `?`, `[`) in the command word when the pattern may name git and the segment
    reads as a push: the shell, not the word, picks the program (`gi[t] push`, `g*t push`, `git-p?sh`).
    A glob in an argument (`grep push *`, `ls *.md`) is not the program and passes, and so does a quoted
    search glob of an xargs line, read on its own (quoted_searches)."""
    k = command_index(toks)
    if k is None:
        return
    # Observation 0392: in a `case` body the word after a pattern's `)` is a command word too
    # (`case $x in a) gi? push …`, `*) /usr/bin/gi[t] push …` after a `;;` split). Only adds checks.
    if hl.unquote(toks[k]) == "case" or toks[k].endswith(")"):
        for j in range(k, len(toks) - 1):
            if toks[j].endswith(")"):
                glob_git(toks[j + 1:], seg)
    tok = toks[k]
    name = re.split(r"[\\/]", hl.unquote(tok))[-1].lower()
    if not re.search(r"[*?\[]", name):
        return
    if k == len(toks) - 1 and hl.unquote(tok) in _LINE.get("searches", ()):
        return
    if any(fnmatch.fnmatchcase(g, name) for g in GIT_NAMES[2:]):
        raise PushBlock(f"push gate: a glob in the command word (`{tok[:40]}`) can match the program "
                        "git-push, so the shell, not the line, picks what runs. Blocked; write the program "
                        "name out.")
    if PUSH_HINT.search(seg) and any(fnmatch.fnmatchcase(g, name) for g in GIT_NAMES[:2]):
        raise PushBlock(f"push gate: a glob in the command word (`{tok[:40]}`) lets the shell pick the "
                        "program on a line that names push. Blocked; write `git` out." + push_quote(seg))


def config_write(rest: list[str]) -> bool:
    if any(a.lower() in CONFIG_READS for a in rest):
        return False
    return any(PUSH_CONFIG_KEY.match(a) for a in rest if not a.startswith("-"))


PLAIN_CALL = re.compile(r"\$\(([\w ./:=$\"&|;,@%+*-]*)\)")
ARM_WORD = r"[\w./*?:\[\]~^!-]+"


def no_open_paren(text: str) -> bool:
    """True when no `(` is left once each `()` and each plain one-line `$(...)` is gone: a `)` that then ends
    a line can only close a `case` pattern (`/*)`), for the shell stops with an error at any other."""
    def plain(m: re.Match) -> str:
        body = m.group(1)
        return m.group(0) if body.count('"') % 2 or re.search(r"\bcase\b", body) else "x"
    before = None
    while text != before:
        before, text = text, PLAIN_CALL.sub(plain, text.replace("()", ""))
    return "(" not in text


def case_arms(ops: list[tuple[str, str]], command: str) -> set[int]:
    """The segments that are nothing but a `case` pattern: `/*)`, or the `/*` of `/*|[A-Z]:*) echo x`."""
    arms, chained = set(), False
    for idx in range(len(ops) - 1, -1, -1):
        seg, sep = ops[idx]
        if re.fullmatch(r"\s*" + ARM_WORD + r"[ \t]*\)\s*", seg) or (
                chained and sep == "|" and re.fullmatch(r"\s*" + ARM_WORD + r"[ \t]*", seg)
                and not re.search(re.escape(seg) + r"[ \t]*\|\s*\n", command)):
            arms.add(idx)
        chained = idx in arms or bool(re.match(r"[ \t]*" + ARM_WORD + r"[ \t]*\)", seg))
    return arms


def find_pushes(command: str, cwd: str, resolve: bool = True, head_moves: bool = True,
                ps: bool | None = None, globs: bool = True, arms: bool = False) -> list[dict]:
    pushes = []
    flat_cmd = hl.despliced(command)
    # Observation 0392: push in text the line only prints, searches, sends as a message, returns or lists
    # (hooklib.prose_view) does not make it name push. A literal push is still parsed from the full text.
    view = hl.prose_view(command, hl.is_powershell() if ps is None else ps)
    named = bool(PUSH_HINT.search(hl.despliced(view)))
    redirected_line = bool(ENV_REDIRECT.search(flat_cmd))
    include_line = bool(INCLUDE_ENV.search(command))
    home_line = bool(CONFIG_HOME_ENV.search(command))
    env_table, env_unread = env_aliases(command)
    ops = hl.split_ops(command, ps=ps)
    patterns = case_arms(ops, command) if arms else set()
    # Which pipeline each segment sits in, and which pipelines name push themselves (FP-D).
    line_of, n = [], 0
    for idx, (_, sep) in enumerate(ops):
        line_of.append(n)
        n += sep != "|"
    vops = hl.split_ops(view, ps=ps) if view != command else ops
    if len(vops) != len(ops):
        vops = ops
    naming = [idx for idx, (s, _) in enumerate(vops) if PUSH_HINT.search(hl.despliced(s))]
    pushing = {line_of[idx] for idx in naming}
    # The exemption holds only when every segment naming push is a plain `git …` command: a push word in
    # an assignment (`Y=push; $X $Y`) or any other place keeps the line-wide rule.
    plain = all(_plain_git(ops[idx][0]) for idx in naming)
    moved: list[str] = []  # segments before this point that move HEAD (observation 0407)
    # FIX-GW2: the line's candidate folders for the alias check (order-independent), set by all_pushes;
    # computed here when find_pushes runs on its own.
    line_dirs_, line_cause = _LINE.get("dirs"), _LINE.get("cause", "")
    if line_dirs_ is None:
        line_dirs_, line_cause = line_dirs([command], [cwd])
    # The repo a plain push is range-checked in: a subshell is its own scope; a cd is followed.
    stack: list[str] = []
    pending = 0
    for idx, (seg, sep) in enumerate(ops):
        hl.check_budget()
        for _ in range(pending):
            if stack:
                cwd = stack.pop()
        opens, pending, seg = scope_parens(seg)
        stack.extend(cwd for _ in range(opens))
        target = cd_step(seg)
        if target is None and hl.cd_target(seg):
            target = hl.cd_target(seg)
        if target:
            cwd = hl.resolve(target, cwd)
            continue
        # A cd the gate cannot follow (`cd ../w & git pp`, `popd`) keeps the folder; the segment is still
        # read for git calls, and the alias check covers every folder the line names.
        # A substitution in a word makes that word run-time text (git $(echo push), git `echo push`).
        flat = re.sub(r"`[^`]*`|\$\([^()]*\)", "$__SUB", seg)
        toks = hl.tokens(hl.IFS.sub(" ", flat))
        names = hl.despliced(ops[naming[0]][0]).strip() if naming else ""
        carries = line_of[idx] in pushing or not plain
        if named and resolve:
            shape_checks(toks, carries, names, hl.is_powershell() if ps is None else ps)
        if resolve:
            pre_check(toks, cwd, named and carries, names)
        # A heredoc body that only node or sort reads is not a command word (glob_free_bodies).
        if globs and idx not in patterns:
            for tail in [toks] + [toks[s:] for s in hl.after_values(toks)]:
                glob_git(tail, seg)
        for i, tok in enumerate(toks):
            p = hl.prog(tok)
            if p == "git-push":
                run_time_args(toks[i + 1:])
                if moved and head_moves:
                    raise HeadMoveBlock(f"push gate: `{moved[0]}` runs before the push on the same line. "
                                        "Blocked; split the commit and the push into separate calls.")
                pushes.append({"repo": cwd, "args": [arg(t) for t in toks[i + 1:]], "segment": seg.strip()[:160]})
                continue
            if p != "git":
                continue
            repo, j, redirected, include = cwd, i + 1, redirected_line, include_line

            def move(path: str) -> None:
                nonlocal repo
                repo = hl.resolve(path, repo)

            chdir = env_chdir(toks, i)
            if chdir is not None:
                move(chdir)
            while j < len(toks) and hl.despliced(toks[j]).startswith("-"):
                o = hl.despliced(toks[j])
                opt = o.split("=", 1)[0]
                val = o.split("=", 1)[1] if "=" in o else (arg(toks[j + 1]) if j + 1 < len(toks) else "")
                if opt in ("-c", "--config-env"):
                    raw = toks[j].split("=", 1)[1] if "=" in toks[j] else (toks[j + 1] if j + 1 < len(toks) else "")
                    if INCLUDE_KEY.match(val) or RUN_TIME_ARG.search(raw.split("=", 1)[0]):
                        include = redirected = True  # B5: an included file may set anything, push too
                if opt in ("-c", "--config-env") and val.lower().lstrip().startswith("alias."):
                    raise PushBlock("push gate: an inline git alias (`-c alias.…`) can hide a push. Blocked; "
                                    "run the git command it stands for as a plain line.")
                if opt in ("-c", "--config-env") and REMOTE_SETTING.match(val):
                    raise PushBlock("push gate: an inline remote setting (`-c remote.<name>.mirror` or "
                                    "`.push`) can turn a plain push into a mirror or force push. Blocked; "
                                    "run the push as a plain `git push` line.")
                if opt in ("--git-dir", "--work-tree") or (opt == "--exec-path" and "=" in o):
                    redirected = True
                if opt == "-C" and j + 1 < len(toks):
                    move(toks[j + 1])
                    j += 2
                elif o.startswith("-C") and len(o) > 2:  # `-C<dir>`: git reads the rest of the word
                    move(toks[j][2:])
                    j += 1
                elif opt in GIT_OPTS_WITH_VALUE and "=" not in o and j + 1 < len(toks):
                    j += 2
                else:
                    j += 1
            if j >= len(toks):
                continue
            w = hl.word(toks[j])
            # A PowerShell splat (`git @a`) or subexpression (`git (F)`) hands git words from a variable or a
            # call (observation 0392: an array of strings is data only until it is splatted).
            if w == "\x00" or re.match(r"^(?:@[A-Za-z_(]|\()", toks[j]):
                raise PushBlock("push gate: a git subcommand built at run time cannot be checked. Blocked; "
                                "write the subcommand out.")
            parts = [x for x in re.split(r"[,\s]+", w) if x]
            sub = parts[0] if parts else ""
            if resolve and include and sub and sub not in BUILTINS:
                raise PushBlock(f"push gate: an alias from an included config file cannot be read. `{sub}` is "
                                "not a git builtin, so it may be an alias, and this line loads a config "
                                "include (`-c include.path`, `includeIf`, `--config-env`, GIT_CONFIG_*) or a "
                                "config key set at run time. Blocked; run the command the alias stands for, "
                                "or drop the include.")
            if resolve and home_line and sub and sub not in BUILTINS:
                raise PushBlock(f"push gate: a redirected git dir or config (GIT_CONFIG_GLOBAL, GIT_CONFIG_SYSTEM, "
                                f"GIT_CONFIG_NOSYSTEM, HOME, XDG_CONFIG_HOME) swaps the config git reads "
                                f"aliases from. `{sub[:40]}` is not a git builtin, so it may be an alias the "
                                "gate cannot read. Blocked; run the command the alias stands for, or drop "
                                "the redirect.")

            def lookup(name: str, repo: str = repo) -> str | None:
                """An alias the line sets in the environment first (M14e), then the line's candidate
                folders (FIX-GW2: a pushing alias in any of them is refused), then the repo's own."""
                if name.lower() in env_unread or "*" in env_unread:
                    raise PushBlock(f"push gate: a git alias set in the environment cannot be read: "
                                    f"`GIT_CONFIG_KEY_<n>=alias.{name[:40]}` has a value set at run time or "
                                    "none. Blocked; run the command the alias stands for.")
                if name.lower() in env_table:
                    return env_table[name.lower()]
                here = os.path.isdir(repo)
                check_candidates(name, line_dirs_ + ([repo] if here else []), line_cause)
                return alias_of(repo, name)  # a repo folder not there now refuses (no such folder)

            from_env = False
            expansion = None
            if resolve and sub not in BUILTINS and re.fullmatch(r"[\w.-]+", sub or "-"):
                from_env = sub.lower() in env_table
                expansion = lookup(sub)
            if moves_head(sub, [arg(t) for t in toks[j + 1:j + 2]] + (["--"] if "--" in toks[j + 1:] else [])):
                moved.append(seg.strip()[:80])
            if sub not in ("push", "config", "remote", "send-pack", "http-push", "subtree") and expansion is None:
                continue  # its arguments are never read: no O(n) copy per word on a long line (V-K8w F5)
            rest = [arg(x) for x in parts[1:]] + [arg(t) for t in toks[j + 1:]]
            if sub == "config" and config_write(rest) or sub == "remote" and \
                    any(a.lower().startswith("--mirror") for a in rest):
                CONFIG_CHANGES.append(seg.strip()[:80])
            if expansion is not None:
                name, depth = sub, 0
                while expansion is not None:
                    depth += 1
                    if depth > ALIAS_DEPTH:  # V-K8w F10: never pass an alias the gate did not resolve
                        raise PushBlock(f"push gate: the git alias `{name}` names another alias more than "
                                        f"{ALIAS_DEPTH} levels deep. Blocked; run the command it stands for.")
                    if expansion.lstrip().startswith("!"):
                        if PUSH_HINT.search(hl.despliced(expansion)):
                            raise PushBlock(f"push gate: the git alias `{name}` runs a shell command that "
                                            "pushes. Blocked; run the push as a plain `git push` line.")
                        break
                    words = expansion.split()
                    while words and words[0].startswith("-"):  # an alias may lead with global options
                        if words.pop(0).split("=", 1)[0] in GIT_OPTS_WITH_VALUE and PUSH_HINT.search(expansion):
                            raise PushBlock(f"push gate: the git alias `{name}` sets git options and names "
                                            "push. Blocked; run the push as a plain `git push` line.")
                    if not words:
                        break
                    sub, rest = arg(words[0]), [arg(x) for x in words[1:]] + rest
                    if sub in BUILTINS:
                        break
                    from_env = from_env or sub.lower() in env_table
                    expansion = lookup(sub)
            if sub in ("send-pack", "http-push"):
                raise PushBlock("push gate: a plumbing push (send-pack, http-push) is refused; use git push.")
            if subtree_push(sub, rest):
                raise PushBlock("push gate: `git subtree push` sends a commit it makes at run time, so the gate "
                                "cannot read its range. Blocked; run `git subtree split --prefix=<dir> -b "
                                "<branch>`, then push that branch with a plain `git push` line.")
            if sub == "push" and from_env:
                raise PushBlock(f"push gate: a git alias set in the environment runs a push (`{name[:40]}`, "
                                "GIT_CONFIG_KEY_<n>=alias.…). Blocked; run the push as a plain `git push` line.")
            if sub == "push":
                if redirected:
                    raise PushBlock("push gate: a push with a redirected git dir or config (GIT_DIR, --git-dir, "
                                    "--work-tree, GIT_CONFIG_*, HOME, --exec-path) cannot be range-checked. "
                                    "Blocked; cd into the repo.")
                run_time_args(toks[j + 1:])
                if moved and head_moves:
                    raise HeadMoveBlock(
                        f"push gate: `{moved[0]}` runs before the push on the same line. The gate reads the "
                        "range before the line runs, so it cannot see what that command adds or moves "
                        "(observation 0407). Blocked; split the commit and the push into separate calls, "
                        "then record the intent and the CI stamp for the new head.")
                pushes.append({"repo": repo, "args": rest, "segment": seg.strip()[:160]})
    return pushes


def blank_quotes(seg: str) -> str:
    """Quoted spans holding whitespace become empty quotes: prose a command prints, not words it runs."""
    return QUOTES.sub(lambda m: m.group(0)[0] * 2 if re.search(r"\s", m.group(0)) else m.group(0), seg)


# A file a shell or an interpreter may run (V-K8w2 FP-B): prose written anywhere else stays prose.
RUNNABLE = re.compile(r"(?i)\.(?:sh|bash|zsh|ksh|fish|ps1|psm1|psd1|bat|cmd|py|pyw|js|mjs|cjs|ts|pl|rb|php|vbs)$")
PS_WRITERS = {"set-content", "sc", "add-content", "ac", "out-file"}


def write_redirect(seg: str) -> bool:
    """True when the segment writes its output to a file a shell or interpreter may run (`> x.sh`,
    `Set-Content run.ps1`). Output to null, a stream or a data or notes file (`>> todo.txt`,
    `> plan.json`, `Out-File notes.md`) is not (V-K8w2 FP-B): a script written and run on the same line
    is still refused through ex.pending. A target is read whole, quotes kept (redirect_targets, YA3)."""
    for word, kind in redirect_targets(seg):
        if kind == "file" and (not word or RUNNABLE.search(hl.unquote(word))):
            return True
    toks = hl.tokens(seg)
    progs = [hl.prog(t) for t in toks]
    for k, p in enumerate(progs):
        if p in PS_WRITERS:
            paths = [hl.unquote(p2) for p2, _ in hl._writes(" ".join(toks[k:]), toks[k:], progs[k:], True, True)]
            if not paths or any(RUNNABLE.search(x) for x in paths):
                return True
    return False


def prose_program(toks: list[str]) -> bool:
    k = command_index(toks)
    if k is None:
        return False
    p = hl.prog(toks[k])
    if p == "gh":
        return not (k + 1 < len(toks) and hl.word(toks[k + 1]) == "alias")
    if p == "rg" and pre_program(toks) is not None:
        return False  # rg --pre runs a program on every file it searches: not a plain printer (W2 follow-up)
    if p in PROSE_PROGS or p in SINKS or p in PS_WRITERS:
        return True
    head = toks[k]
    if len(head) > 2 and head[0] == head[-1] and head[0] in "'\"" and re.search(r"\s", head):
        return True  # a PowerShell string literal it prints (`"…" | Out-File x`); no program has spaces
    if p != "git":
        return False
    j = k + 1
    while j < len(toks) and toks[j].startswith("-"):
        j += 2 if toks[j] in GIT_OPTS_WITH_VALUE else 1
    return j < len(toks) and hl.word(toks[j]) in GIT_PROSE


# Observation 0850: a searcher prints lines of what it reads, never its pattern, so a pattern that names
# `git push` is text even when a pipe carries the output on to a program that is not a printer
# (`grep -rn 'git push' . | python x.py`). Only flags known to shape the search count; any other flag
# (only-matching, replace, a label or separator, input on the line) keeps the loose count. Per program:
# short flags that take no value, and flags that take the next word (`-e` and `-Pattern` take the pattern).
SEARCHERS = {
    "grep": (set("rRnilvcEFGPwxsHhqLIZ"), {"-e", "--regexp", "-m", "--max-count", "-A", "-B", "-C",
                                           "--include", "--exclude", "--exclude-dir"}),
    "rg": (set("nilvcFwxsHqLSUPu."),{"-e", "--regexp", "-g", "--glob", "-t", "--type", "-T", "--type-not",
                                       "-m", "--max-count", "-A", "-B", "-C"}),
    "select-string": (set(), {"-pattern", "-path", "-literalpath", "-encoding", "-context", "-include",
                              "-exclude"}),
}
SEARCHERS.update(egrep=SEARCHERS["grep"], fgrep=SEARCHERS["grep"], sls=SEARCHERS["select-string"])
SEARCH_LONG = {"--recursive", "--line-number", "--ignore-case", "--count", "--files-with-matches",
               "--files-without-match", "--extended-regexp", "--fixed-strings", "--perl-regexp", "--word-regexp",
               "--line-regexp", "--no-messages", "--with-filename", "--no-filename", "--quiet", "--invert-match",
               "--hidden", "--no-ignore", "--smart-case", "--case-sensitive", "--no-heading", "--heading",
               "-simplematch", "-casesensitive", "-allmatches", "-notmatch", "-list", "-quiet", "-raw",
               "-noemphasis"}
PATTERN_OPTS = {"-e", "--regexp", "-pattern"}


def search_pattern_blanked(seg: str) -> str:
    """The segment with its search pattern's quoted words blanked, when the segment is a searcher whose
    words are all read: grep, egrep, fgrep, rg or Select-String, every flag from SEARCHERS or SEARCH_LONG, no
    variable where a flag could stand, no input given on the line (here-string, heredoc, process or command
    substitution), no output to a file a shell may run. Otherwise the segment unchanged (observation 0850)."""
    if write_redirect(seg) or re.search(r"<<|<\(|\$\(|`", seg):
        return seg
    toks = hl.tokens(seg)
    k = command_index(toks)
    if k is None or hl.prog(toks[k]) not in SEARCHERS:
        return seg
    ps = hl.prog(toks[k]) in {"select-string", "sls"}
    shorts, valued = SEARCHERS[hl.prog(toks[k])]
    pattern, positional, j, ended = None, [], k + 1, False
    while j < len(toks):
        t, w = toks[j], hl.despliced(toks[j])
        flag = w.lower() if ps else w
        if t.startswith("@") or (hl.word(t) == "\x00" and not ps):
            return seg  # a splat or a variable may stand for a flag
        if ended or not w.startswith("-") or w == "-":
            positional.append(j)
        elif w == "--":
            ended = True
        elif flag in valued:
            if j + 1 >= len(toks):
                return seg
            if flag in PATTERN_OPTS:
                if pattern is not None:
                    return seg
                pattern = j + 1
            j += 1
        elif flag in SEARCH_LONG or (not w.startswith("--") and not ps and
                                     (set(w[1:]) <= shorts or re.fullmatch(r"-[ABCm]\d+", w))):
            pass
        else:
            return seg  # a flag the gate does not know may print or run the searcher's own words
        j += 1
    if pattern is None:
        if not positional:
            return seg
        pattern = positional[0]
    out, at = [], 0
    for n, t in enumerate(toks):
        pos = seg.find(t, at)
        if pos < 0:
            return seg  # the words were rewritten while splitting: keep the line as written
        out.append(seg[at:pos] + (blank_quotes(t) if n == pattern else t))
        at = pos + len(t)
    return "".join(out) + seg[at:]


# XA (permission review 2026-12-17, cold review RA): the lines a searcher prints hold the words of its
# pattern, so a program after the pipe that runs its input (python -, perl -ne 'system $_', sed 's///e',
# crontab -, ForEach-Object { iex … }) runs them. A pattern is blanked only before programs that read and
# print text, written bare (no path: `./head` is a script), with no flag that writes or runs, and no output
# to a file (YA: a writer such as `tee -a .bashrc` puts the lines where a shell runs them later).
TEXT_READERS = {"head", "tail", "wc", "sort", "uniq", "cut", "tr", "cat", "less", "more", "column", "nl",
                "select-object", "measure-object", "sort-object", "out-string", "format-table", "format-list"}
PS_VARIABLE_PARAMS = ("-ov", "-outv", "-pv", "-pipelinev", "-ou", "-pi")


REDIRECT_WORD = re.compile(r"[^\s;|&<>()]*")
STREAM_WORD = re.compile(r"[0-9]+-?|-")
NULL_WORD = re.compile(r"(?i)/dev/null|\$null|nul")


def redirect_targets(seg: str) -> list[tuple[str, str]]:
    """Each output redirect of the segment (`>`, `>>`, `>|`, `>&`, outside quotes) as (target word as
    written, kind): kind is "stream" for a copy or close (`2>&1`, `>&-`), "null" for `/dev/null`, `$null`
    or `nul`, and "file" for anything else. The word runs, quotes and all, to unquoted whitespace or an
    operator, and only a word that is exactly a stream or null counts as one (YA3, verifier ZC P03-P09):
    bash joins `nul'.sh'`, `>&1'x'` and `nul\\/../x` into the file names `nul.sh`, `1x` and `nul/../x`, and
    `>&` then a non-ASCII digit or `> nul-x` writes a file too."""
    masked = QUOTES.sub(lambda m: "_" * len(m.group(0)), seg)
    out = []
    for m in re.finditer(r">+\|?", masked):
        at = m.end()
        at += len(masked[at:]) - len(masked[at:].lstrip())
        amp = masked.startswith("&", at)
        if amp:
            at += 1
            at += len(masked[at:]) - len(masked[at:].lstrip())
        end = at + len(REDIRECT_WORD.match(masked, at).group(0))
        word = seg[at:end]
        if amp and STREAM_WORD.fullmatch(word):
            out.append((word, "stream"))
        elif NULL_WORD.fullmatch(word):
            out.append((word, "null"))
        else:
            out.append((word, "file"))
    return out


def output_to_file(seg: str) -> bool:
    """True when the segment sends output to any file (`> x`, `>> ~/.bashrc`, `&> x`, `>| x`); a copy
    onto a stream (`2>&1`, `>&2`), a close (`>&-`) or to null (`/dev/null`, `$null`, `nul`) is not (YA).
    In bash `>&word` and `1>&word` write to the file `word` like `&>word` (YA2, verifier ZA N01-N16): only
    digits (with an optional trailing `-`) or a lone `-` after `>&` name a stream or a close. The target is
    the whole word, quotes kept (redirect_targets, YA3)."""
    return any(kind == "file" for _, kind in redirect_targets(seg))


def text_reader(seg: str) -> bool:
    """True when the segment is a TEXT_READERS program that only reads its input and prints it: no
    substitution, variable, script block, splat or input redirect anywhere outside single quotes, no
    output to a file, and none of `sort -o` / `--compress-program`, `uniq IN OUT`, a less or more option
    that logs or runs (only -R -S -N -X -F -r -i -I), or a PowerShell -OutVariable or -PipelineVariable.
    Anything unsure is not a reader (XA). A writer never is (YA, final review F1): `tee`, Out-File,
    Set-Content, Add-Content, Tee-Object, sponge and `dd of=` write the matched lines to a file a shell
    may run later (`.git/hooks/x`, `.bashrc`, `Makefile`) whatever its name, so none is on the list."""
    if output_to_file(seg) or re.search(r"[$`{}()@<]", re.sub(r"'[^']*'", "''", seg)):
        return False
    toks = hl.tokens(seg)
    if not toks:
        return False
    p, args = toks[0].lower(), [hl.unquote(t) for t in toks[1:]]
    if p not in TEXT_READERS:
        return False
    for a in args:
        low = a.lower()
        if "-" in p and low.startswith(PS_VARIABLE_PARAMS):
            return False
        if p == "sort" and (low.startswith(("--o", "--c")) or (a.startswith("-") and not a.startswith("--")
                                                                 and "o" in a)):
            return False
        if p == "uniq" and not a.startswith("-") and not a.isdigit():
            return False
        if p in {"less", "more"} and not re.fullmatch(r"-[RSNXFriI]+", a):
            return False
    return True


def pipe_groups(cmd: str) -> list[list[str]]:
    """The line's segments, grouped by pipe: each group is one pipeline."""
    groups, cur = [], []
    for seg, sep in hl.split_ops(cmd):
        cur.append(seg)
        if sep != "|":
            groups.append(cur)
            cur = []
    if cur:
        groups.append(cur)
    return groups


def searcher_feeds_runner(cmd: str) -> str:
    """The first segment after a searcher (SEARCHERS) whose own words hold `git … push`, when that segment
    is not a text reader (text_reader); empty when there is none. The searcher's matched lines hold the
    pattern's words, so a program that may run its input (`python -`, `xargs env`, `Sort-Object { iex … }`,
    `./head`) may run a push the gate never parsed (XA). Read on its own, so a pushed command the expander
    reads out of the pattern cannot balance the count.

    YA3 (verifier ZC Q02, P15): the searcher's own output to a file (`grep … > .bashrc`) writes the lines
    as a writer after it would. A brace group or subshell closed later on the line (`{ grep …|head; } >
    x`, `{ grep …; } | sh`) sends the lines on through its closing segment, so that segment's redirect
    and the pipe after it count as if they followed the searcher."""
    groups = pipe_groups(cmd)
    for n, group in enumerate(groups):
        for i, s in enumerate(group):
            toks = hl.tokens(s)
            k = command_index(toks)
            if k is None or hl.prog(toks[k]) not in SEARCHERS or not DETECT.search(hl.despliced(s).lower()):
                continue
            if output_to_file(s):
                return " ".join(s.split())[:60]
            for t in group[i + 1:]:
                if not text_reader(t):
                    return " ".join(t.split())[:60]
            for later in groups[n + 1:]:
                if not later[0].lstrip().startswith(("}", ")")):
                    continue
                if output_to_file(later[0]):
                    return " ".join(later[0].split())[:60]
                for t in later[1:]:
                    if not text_reader(t):
                        return " ".join(t.split())[:60]
    return ""


def detect_count(cmd: str) -> int:
    """How many `git … push` the text holds, read loosely. A pipeline of prose commands (echo, grep,
    rg, git commit -m, gh; head, sort and the like after a pipe) with no output written to a file
    has its quoted phrases blanked first (V-K8w FP1): `git commit -m "explain git push"` prints. In any
    other pipeline a searcher's own pattern is blanked (search_pattern_blanked, observation 0850), but
    only when every segment after it is a text reader (text_reader, XA) or it ends the pipe: its
    matched lines hold the words, and a program that runs its input would run them."""
    n = 0
    for group in pipe_groups(cmd):
        prose = all(prose_program(hl.tokens(s)) and not write_redirect(s) for s in group)
        for i, s in enumerate(group):
            if prose:
                text = blank_quotes(s)
            elif all(text_reader(t) for t in group[i + 1:]):
                text = search_pattern_blanked(s)
            else:
                text = s  # XA: the searcher's lines feed a program that may run them
            for m in DETECT.finditer(hl.despliced(text).lower()):
                words, prev, sub = m.group(0).split()[1:-1], "", False
                for w in words:
                    if not w.startswith("-") and (prev in VALUELESS or "=" in prev):
                        sub = True  # the word after a valueless option is the subcommand
                    prev = w if w.startswith("-") else ""
                n += not sub
    return n


def push_quote(*texts: str) -> str:
    """` The word push is in: `<segment>`.` for the first segment of these texts (comments aside) that
    names push, or of a file the hook read. Every "names push" refusal carries it (observation 0392), so a
    refusal never blames a line without showing where the word sits."""
    for text in [*texts, *hl.FILES_READ]:
        for seg in hl.segments(text or ""):
            flat = hl.despliced(seg)
            if PUSH_HINT.search(flat):
                return f" The word push is in: `{' '.join(flat.split())[:80]}`."
    return ""


def names_push(text: str) -> bool:
    return bool(PUSH_HINT.search(hl.despliced(text or ""))) or any(PUSH_HINT.search(t) for t in hl.FILES_READ)


def script_names_push(path: str) -> bool:
    """Whether a script's code names push, comments aside. A file that cannot be read counts: it may."""
    text = hl.read_small(path)
    if text is None:
        return True
    return bool(PUSH_HINT.search(hl.despliced(hl.strip_comments(text, bool(re.search(r"(?i)\.ps[md]?1$", path))))))


# Observation 0392: a PowerShell foreach over written-out file names that only reads each file runs no
# push, whatever its files are called. The whole line must fit: every name a quoted relative path with an
# extension, every step one of these readers, no other variable, block, call, redirect or expression.
LOOP_FILE = r"""(?:'[\w.-]+(?:[\\/][\w.-]+)*\.\w{1,5}'|"[\w.-]+(?:[\\/][\w.-]+)*\.\w{1,5}")"""
FILE_LOOP = re.compile(r"(?i)\s*foreach\s*\(\s*\$(?P<v>[a-z]\w*)\s+in\s+(?P<at>@\(\s*)?" + LOOP_FILE + r"(?:\s*,\s*"
                       + LOOP_FILE + r")*\s*(?(at)\)\s*)\)\s*\{(?P<body>[^{}()&`<>#@%]*)\}\s*")
LOOP_STEP = re.compile(r"""(?i)(?:get-content|gc|cat|type|select-string|sls|get-filehash|test-path|select-object|"""
                       r"""measure-object|out-string|write-output|write-host|echo)(?:\s+(?:"[^"]*"|'[^']*'|[^\s'"]+))*"""
                       r"""|git\s+show\s+(?:--stat\s+)?(?:\w[\w./~^-]*:\$f|"\w[\w./~^-]*:\$f")|"[^"]*"|'[^']*'""")
# The same loop with its variable dot-sourced: PowerShell runs each file as a script.
LOOP_VAR = re.compile(r"(?i)\bforeach\s*\(\s*\$(\w+)\s+in\b")


def only_reads_files(cmd: str) -> bool:
    """Whether the line is one such foreach and nothing else. PowerShell closes a quote at a curly one and
    ends a line at a bare CR, so a line that holds either is not read here."""
    cmd = cmd.replace("\r\n", "\n")
    loop = FILE_LOOP.fullmatch(cmd) if re.fullmatch(r"[\x20-\x7e\t\n]{,8000}", cmd) else None
    if not loop:
        return False
    body = re.sub(r"(?i)\$" + loop["v"] + r"(?![\w:.\[])", "$f", loop["body"])
    if re.search(r"\$(?!f(?![\w:.\[]))", body):  # a variable the line does not fill with a file name
        return False
    return all(LOOP_STEP.fullmatch(step) for step, _ in hl.split_ops(body, ps=True))


def runs_loop_file(text: str) -> bool:
    if LOOP_VAR.search(text) and re.search(r"(?i)\|\s*(?:iex|invoke-expression)\b", text):
        return True
    return any(re.search(r"""(?i)(?:^|[;{}|&(\n])\s*\.\s+["']?\$\{?""" + v + r"\b", text) for v in LOOP_VAR.findall(text))


def all_pushes(cmd: str, cwd: str, head_moves: bool = True) -> list[dict]:
    """Every push the command runs, after unwrapping; blocks what cannot be read."""
    cmd = without_message_heredocs(hl.real_marks(hl.join_lines(cmd)))
    if hl.is_powershell() and only_reads_files(cmd):
        return []
    try:
        ex = hl.expand(cmd, cwd, exact=True)
    except hl.Unparseable as exc:
        if exc.script:  # B2 (observation 0419): name the script and the depth; the verdict stays
            raise PushBlock(f"push gate: the script `{os.path.basename(exc.script)}` runs commands nested more "
                            f"than {hl.MAX_DEPTH} levels deep (level {exc.depth} reached), so it cannot be "
                            "checked for a push. Blocked; run the script's steps one by one.")
        if exc.hard or PUSH_HINT.search(hl.despliced(cmd)):
            raise PushBlock(f"push gate: {exc} cannot be checked for a push. Blocked; run the "
                            "command in plain text." + push_quote(cmd))
        # 0597: reading stopped inside a script, so the rest of it went unread. Its own text decides,
        # not the wrapper line, which only names the file.
        for script in exc.scripts:
            if script_names_push(script):
                raise PushBlock(f"push gate: the script `{os.path.basename(script)}` holds {exc}, so the gate "
                                "cannot read all of it, and its code names push. Blocked; fix the script's "
                                "quoting, or run the push as a plain `git push` line."
                                + push_quote(hl.strip_comments(hl.read_small(script) or "",
                                                               bool(re.search(r"(?i)\.ps[md]?1$", script)))))
        return []
    if ex.unread:  # a shell script on disk the gate could not read may hold a force push (K7-4-03)
        raise PushBlock(f"push gate: {ex.unread[0]} cannot be checked for a push. Blocked; run the "
                        "steps it holds as plain lines, or split the script.")
    if any(PUSH_HINT.search(hl.despliced(t)) for t in ex.big):
        raise PushBlock(f"push gate: a shell script over {hl.BIG // 1000} KB that names push is not parsed "
                        "word by word. Blocked; run the push as a plain `git push` line."
                        + push_quote(*[t for t in ex.big if PUSH_HINT.search(hl.despliced(t))][:1]))
    view = hl.prose_view(cmd, hl.is_powershell())  # observation 0392: printed or stored text is not a push
    named = bool(PUSH_HINT.search(hl.despliced(view)))
    if ex.pending and named:
        raise PushBlock(f"push gate: a script this line writes and runs ({os.path.basename(ex.pending[0])}) "
                        "cannot be read before it runs, on a line that names push. Blocked; write the "
                        "script in one call and run it in the next." + push_quote(view))
    if named and hl.is_powershell() and runs_loop_file(view):
        raise PushBlock("push gate: a foreach dot-sources its own variable, or pipes to iex, on a line that "
                        "names push, so what each name in its list holds runs as a script. Blocked; write the script out." + push_quote(view))
    found, counts = [], []
    # FIX-GW2: every folder the whole line names, nested shells and inline code included.
    texts = [cmd] + [t for t, _ in ex.shells] + [b for b, p in ex.code if not p]
    dirs, cause = line_dirs(texts, [cwd] + [w for _, w in ex.shells if w])
    shells, codes = [t for t, _ in ex.shells], [b for b, p in ex.code if not p]
    cause = cause or config_env_cause([cmd] + shells)
    code_cause = cause or class_write_cause(shells, codes, dirs, runs=False)
    cause = cause or class_write_cause(shells, codes, dirs)
    _LINE.update(dirs=dirs, cause=cause, searches=quoted_searches(cmd))
    try:
        for (text, where), sps in zip(ex.shells, ex.shell_ps):
            arms, seen = not sps and no_open_paren(text), len(found)
            text = inert_writer_bodies(text)
            head, bodies = split_heredocs(text, glob_free_bodies(text))
            for run in [head] + [body for reader, body in bodies if reader not in WRITERS | {"data"}]:
                for seg in hl.segments(run, ps=sps):
                    gh_ref_check(hl.tokens(seg))
            found += find_pushes(head, where or cwd, head_moves=head_moves, ps=sps, arms=arms)
            for reader, body in bodies:
                found += find_pushes(body, where or cwd, resolve=reader not in WRITERS | {"data"},
                                     globs=reader != "data", head_moves=head_moves,
                                     ps=sps, arms=arms)
            counts.append(len(found) - seen)
    finally:
        _LINE.clear()
    for body, path in ex.code:
        # Inline code only (python -c, node -e, a quoted heredoc an interpreter reads). A source file an
        # interpreter runs is not read for pushes: release tooling pushes by design (stated limit,
        # references/push-gate.md). Push words in code that can start no process are data (B1, 0382): a
        # string the code writes to a file never runs. Any process call, dynamic import or eval keeps
        # the refusal.
        if not path:
            body = re.sub(r"\\+(?=['\"])", "", body)  # `[\"git\", …]`: a quote inside a nested text
        if not path and CODE_PUSH.search(body) and CODE_RUNS.search(body):
            raise PushBlock("push gate: a push run from inline code cannot be range-checked. Blocked; "
                            "run it as a plain `git push` line.")
        # FIX-GW2 10: inline code picks its own folder (`os.chdir`, `cwd=`), so a git call in it is checked
        # against every candidate folder: a non-builtin subcommand that is a pushing alias in any of them is
        # refused, and so is a program name the code builds at run time (`'g'+'it'`, getattr, a decode).
        # Plain text that only names git (`writeFileSync('x', 'git hub')`) passes.
        if not path and CODE_RUNS.search(body):
            joined = SPLIT_LITERAL.sub("", body)
            if CODE_DYNAMIC.search(body) or len(re.findall(r"(?i)(?<![\w.-])git(?![\w-])", joined)) > \
                    len(re.findall(r"(?i)(?<![\w.-])git(?![\w-])", body)):
                raise PushBlock("push gate: inline code that starts a process builds a program name at run time "
                                "(a split string, join, getattr or decode), so the git subcommand it runs "
                                "cannot be checked for a pushing alias. Blocked; write the command out.")
            for sub in code_git_subs(joined):
                if sub not in BUILTINS and re.fullmatch(r"[\w.-]+", sub):
                    if code_cause:
                        raise unreadable(code_cause, sub)
                    for d in dirs:
                        if alias_pushes(d, sub):
                            raise PushBlock(f"push gate: inline code runs git `{sub[:40]}`, a git alias that "
                                            f"pushes in `{os.path.basename(d)[:40]}`, a folder this line names. "
                                            "Blocked; run the push as a plain `git push` line.")
    views = [inert_writer_bodies(hl.data_view(t)) for t in hl.readings(cmd)]
    runner = next(filter(None, map(searcher_feeds_runner, views)), "")
    if runner:
        raise PushBlock(f"push gate: the gate cannot parse a search whose pattern names `git push` and whose "
                        f"matched lines pipe into `{runner}`; that may run them or write them to a file "
                        "that runs later. Blocked; search with no output to a file, or pipe only into "
                        "a reader that prints (head, sort, wc, Select-Object), with no output to a file.")
    if max(map(detect_count, views)) > hl.counted_once(ex, counts):
        raise PushBlock("push gate: this line holds a push the gate cannot parse. Blocked; run the push "
                        "as a plain `git push` line. If the words `git push` are only text, put them in a "
                        "quoted message (`git commit -m`, `echo`, `grep`) or a heredoc, or write a file.")
    if CONFIG_CHANGES and named:  # `git config alias.gp 'push -f' && git gp`: the alias is not set yet
        raise PushBlock(f"push gate: a git config change that can turn a push into a force, mirror or "
                        f"delete push (`{CONFIG_CHANGES[0]}`) shares a line that names push. Blocked; change "
                        "the setting in its own call (the gate reads it before the next push)." + push_quote(view))
    if ex.opaque and named:
        raise PushBlock(f"push gate: {ex.opaque[0]} on a line that names push. Blocked; run the push as "
                        "a plain `git push` line." + push_quote(view))
    unique, seen = [], set()
    for p in found:
        key = (os.path.normcase(os.path.normpath(p["repo"])), tuple(p["args"]))
        if key not in seen:
            seen.add(key)
            unique.append(p)
    return unique


# A shell redirection on the push line (`2>&1`, `> log.txt`, `2> err`) is not a push argument.
REDIR = re.compile(r"^(?:\d*|&)(?:>>?|<)(?:&\d+|&-)?$")
REDIR_WITH_TARGET = re.compile(r"^(?:\d*|&)(?:>>?|<)(?:&\d+|&-|\S+)$")


def strip_redirections(args: list[str]) -> list[str]:
    """Drop shell redirections and their file targets from a push's argument list."""
    out, skip = [], False
    for a in args:
        if skip:
            skip = False
            continue
        if REDIR.match(a) and not a.endswith(("&1", "&2", "&-")):
            skip = True  # a bare `>` or `2>`: the next token is its file
            continue
        if REDIR_WITH_TARGET.match(a):
            continue
        out.append(a)
    return out


def push_positionals(args: list[str]) -> list[str]:
    """The remote and refspecs: option values (`-o x`, `--repo x`) skipped; `--repo` names the remote
    when no positional does."""
    args = strip_redirections(args)
    pos, repo, k = [], None, 0
    while k < len(args):
        a = args[k]
        if a == "--":
            pos += args[k + 1:]
            break
        if a.startswith("-") and len(a) > 1:
            name = a.split("=", 1)[0]
            if name == "--repo":
                repo = a.split("=", 1)[1] if "=" in a else (args[k + 1] if k + 1 < len(args) else None)
            k += 2 if name in PUSH_VALUE_OPTS and "=" not in a else 1
            continue
        pos.append(a)
        k += 1
    return pos if pos or not repo else [repo]


def refused_flag(args: list[str]) -> str | None:
    args = strip_redirections(args)
    for a in args:
        if a.startswith("--"):
            name = a.split("=", 1)[0].lower()
            for flag, why in REFUSED_LONG.items():
                # git takes any unique prefix of a long option (V-K8w F2): `--delet`, `--mir`, `--forc`.
                if name == flag or (len(name) >= 3 and flag.startswith(name)):
                    return f"{why} (`{a}`)"
        elif a.startswith("-") and len(a) > 1:
            if "f" in a[1:]:
                return f"force (`{a}`)"
            if "d" in a[1:]:
                return f"delete (`{a}`)"
        elif a.startswith("+"):
            return f"force (`{a}`)"
        elif a.startswith(":"):
            return f"delete (`{a}`)"
    return None


def config_refusal(repo: str, args: list[str]) -> str | None:
    """A plain push that the repo's git config turns into a mirror, force or delete push (K7-4-07):
    `remote.<name>.mirror` true, or a `remote.<name>.push` refspec starting `+` (force) or `:`
    (delete). A refspec on the command line replaces the configured ones, so those are read only
    when the line names none. With no remote named, every remote is checked: the one git picks
    (pushRemote, pushDefault, the upstream, origin) is among them. A `remotes.<group>` name stands for
    each remote it lists (V-K8w F11)."""
    pos = push_positionals(args)
    p = subprocess.run(["git", "config", "--get-regexp", r"^remote\..*\.(mirror|push)$|^remotes\."],
                       cwd=repo or None, capture_output=True, text=True, timeout=hl.budget_timeout(15),
                       creationflags=hl.NO_WINDOW)
    if p.returncode == 1:
        return None  # no such setting anywhere
    if p.returncode != 0:
        raise RuntimeError("git config could not be read")
    lines = p.stdout.splitlines()
    groups = {k[len("remotes."):].lower(): v.split() for k, _, v in (ln.partition(" ") for ln in lines)
              if k.lower().startswith("remotes.")}
    names = set(groups.get(pos[0].lower(), [pos[0]])) if pos else None
    for line in lines:
        key, _, value = line.partition(" ")
        if key.lower().startswith("remotes."):
            continue
        name, _, var = key[len("remote."):].rpartition(".")
        if names is not None and name not in names:
            continue
        if var == "mirror" and value.strip().lower() not in FALSE:
            return f"mirror (`remote.{name}.mirror` in git config)"
        if var == "push" and len(pos) < 2 and value.strip().startswith(("+", ":")):
            return (f"{'force' if value.strip().startswith('+') else 'delete'} "
                    f"(`remote.{name}.push = {value.strip()}` in git config)")
    return None


def ranges(repo: str, args: list[str]) -> list[dict]:
    pos = push_positionals(args)
    remote = pos[0] if pos else None
    specs = pos[1:]
    if remote is None:
        try:
            up = hl.run_git(repo, "rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{u}")
            remote = up.split("/", 1)[0]
        except RuntimeError:
            remote = "origin"
    if not specs:
        branch = hl.run_git(repo, "rev-parse", "--abbrev-ref", "HEAD")
        try:
            up = hl.run_git(repo, "rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{u}")
            dst = up.split("/", 1)[1]
        except (RuntimeError, IndexError):
            dst = branch
        specs = [f"{branch}:{dst}"]
    out = []
    for spec in specs:
        src, _, dst = spec.partition(":")
        dst = dst or src
        sha = hl.run_git(repo, "rev-parse", f"{src}^{{commit}}")
        short_dst = re.sub(r"^refs/(heads|tags)/", "", dst)
        span, note = remote_span(repo, remote, short_dst, dst, sha)
        count = int(hl.run_git(repo, "rev-list", "--count", *span) or 0)
        log = hl.run_git(repo, "log", "--oneline", "-n", "30", *span)
        out.append({"remote": remote, "dst": short_dst, "sha": sha, "count": count, "log": log, "note": note,
                    "tag": is_tag_push(repo, src, dst)})
    return out


def is_tag_push(repo: str, src: str, dst: str) -> bool:
    """The destination is a tag: `refs/tags/…` named out, or a short name that is a local tag and no branch."""
    if dst.startswith("refs/tags/"):
        return True
    if dst.startswith("refs/") or src.startswith("refs/heads/"):
        return False
    for ref, tag in ((f"refs/heads/{src}", False), (f"refs/tags/{src}", True)):
        try:
            hl.run_git(repo, "rev-parse", "--verify", "--quiet", ref)
            return tag
        except RuntimeError:
            continue
    return False


def remote_span(repo: str, remote: str, short_dst: str, dst: str, sha: str) -> tuple[list[str], str]:
    """The rev-list span this push sends, measured against the remote's real tip (observation 0356).

    A local remote-tracking ref goes stale when the remote is deleted, renamed or recreated: it
    then shows 0 new commits while the push sends the whole branch. So the remote is asked first.
    """
    full = dst if dst.startswith("refs/") else f"refs/heads/{short_dst}"
    os.environ["GIT_TERMINAL_PROMPT"] = "0"  # never wait on a credential prompt inside a hook
    try:
        listed = hl.run_git(repo, "ls-remote", remote, full, timeout=10)
    except Exception:  # offline, no such remote, a timeout
        listed = None
    if listed is not None:
        tip = listed.split()[0] if listed.strip() else ""
        if not tip:
            # The remote lacks the branch: every commit it does not already hold is sent.
            return [sha, "--not", f"--remotes={remote}"] if _remote_has_refs(repo, remote) else [sha], \
                "the remote has no such branch"
        try:
            hl.run_git(repo, "cat-file", "-e", f"{tip}^{{commit}}")
            return [f"{tip}..{sha}"], ""
        except RuntimeError:
            return [sha, "--not", f"--remotes={remote}"], "the remote tip is not in this clone"
    tracking = f"refs/remotes/{remote}/{short_dst}"
    try:
        hl.run_git(repo, "rev-parse", "--verify", "--quiet", tracking)
        return [f"{tracking}..{sha}"], "remote not reached; measured against the local tracking ref"
    except RuntimeError:
        return [sha, "--not", f"--remotes={remote}"], "remote not reached; measured against the local tracking refs"


def _remote_has_refs(repo: str, remote: str) -> bool:
    """True when the remote lists any branch: an empty (recreated) remote holds nothing, so a
    stale local tracking ref must not be subtracted."""
    try:
        return bool(hl.run_git(repo, "ls-remote", "--heads", remote, timeout=10).strip())
    except Exception:
        return True


def gw_dir(repo: str) -> str:
    return os.path.join(hl.run_git(repo, "rev-parse", "--absolute-git-dir"), "gatewarden")


# ---------------------------------------------------------------- public branch (observation 0441)
# A branch pushed to a public repository publishes every commit it carries. On 2026-10-15 a branch cut
# from a stale local main put 101 commits of rewritten history on a public repo. Owner decision
# 2026-10-17: refuse a branch push to a public repo when the branch carries commits not on the remote's
# main. Pushing main itself, a tag, and any push to a private repo are unchanged. Visibility comes from
# a cache in the state folder (VISIBILITY_TTL), refreshed by one read-only `gh api` call; when it cannot
# be known the push is checked as before and the cleared note says "visibility unknown".
PUBLIC_RULE = "push_gate.public_branch"
# Observation 0734: the owner's global rule's own words, so the rule and the hook name one stop point.
PUBLIC_STOP = "a public repo: stop before the branch push; a pushed branch is already public"
VISIBILITY_TTL = 86400.0
VISIBILITY_FILE = "repo-visibility.json"
GITHUB_URL = re.compile(r"(?i)^(?:https?://(?:[^@/\s]+@)?github\.com(?::\d+)?/|ssh://(?:[^@/\s]+@)?github\.com"
                        r"(?::\d+)?/|[\w.-]+@github\.com:)([\w.-]+)/([\w.-]+?)(?:\.git)?/?$")
_MAIN: dict[tuple[str, str], tuple[str, str, str]] = {}


# Observation 0976: an ssh or scp address may name a host alias from the ssh configuration, which hides
# github.com. A one-letter host before `:` is a drive, not a host.
SSH_URL = re.compile(r"(?i)^(?:(?:git\+)?ssh(?:\+git)?://(?:[^@/\s]+@)?([a-z0-9._][a-z0-9._-]*)(?::\d+)?/"
                     r"|(?:[^@/:\s]+@)?([a-z0-9._][a-z0-9._-]+):/?)([\w.-]+)/([\w.-]+?)(?:\.git)?/?$")
GITHUB_SSH_HOSTS = ("github.com", "ssh.github.com")


def github_slug(url: str) -> str | None:
    """`owner/repo` (lower case) for a github.com remote URL, an ssh host alias of it included (ssh_host);
    None for any other host or a path."""
    url = (url or "").strip()
    m = GITHUB_URL.match(url)
    if m:
        return f"{m.group(1)}/{m.group(2)}".lower()
    m = SSH_URL.match(url)
    if not m or not github_host(m.group(1) or m.group(2)):
        return None
    return f"{m.group(3)}/{m.group(4)}".lower()


def github_host(host: str) -> bool:
    """Whether ssh reaches GitHub under `host`. When ssh cannot say (it did not run, or gave the word back
    unresolved), a word without a dot that holds `github` counts: the visibility answer then settles it."""
    if host.lower() in GITHUB_SSH_HOSTS:
        return True
    real, host = ssh_host(host), host.lower()  # ssh matches its aliases as written
    if real and (real != host or "." in host):
        return real in GITHUB_SSH_HOSTS
    return "." not in host and "github" in host


def ssh_host(host: str) -> str:
    """The host name `ssh -G` resolves `host` to, or "". It reads the configuration and opens no connection;
    no other line of its answer (key files, users) is kept or shown."""
    prog = stub_program("GATEWARDEN_SSH", "ssh")
    if not prog:
        return ""
    try:
        p = subprocess.run([*prog, "-G", "--", host], capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=hl.budget_timeout(2), stdin=subprocess.DEVNULL,
                           creationflags=hl.NO_WINDOW)
    except (OSError, subprocess.SubprocessError):
        return ""
    m = re.search(r"(?im)^hostname[ \t]+(\S+)", p.stdout or "") if p.returncode == 0 else None
    return m.group(1).lower().rstrip(".") if m else ""


def remote_url(repo: str, remote: str) -> str:
    """The URL a push to `remote` goes to, as configured (pushurl first; `insteadOf` not applied)."""
    for key in (f"remote.{remote}.pushurl", f"remote.{remote}.url"):
        try:
            return hl.run_git(repo, "config", "--get", key)
        except RuntimeError:
            continue
    return remote if re.search(r"[/:]", remote) else ""


def stub_program(variable: str, plain: str) -> list[str]:
    """The program `variable` names (a word, or a JSON list with arguments), else `plain`; [] when unreadable."""
    raw = os.environ.get(variable) or plain
    if raw.startswith("["):
        try:
            prog = json.loads(raw)
            if isinstance(prog, list) and prog and all(isinstance(x, str) for x in prog):
                return prog
        except ValueError:
            pass
        return []
    return [raw]


def visibility(slug: str, refresh: bool = False) -> tuple[str, str]:
    """("public" | "private" | "unknown", where it came from). A cached answer younger than the TTL is
    used with no network call; otherwise one read-only `gh api repos/<slug> --jq .private` call refreshes
    it. A failed call (gh missing, signed out, offline, no access) answers unknown and caches nothing."""
    path = os.path.join(hl.state_dir(), VISIBILITY_FILE)
    key = f"github.com/{slug}"
    try:
        cache = hl.load_json(path)
        cache = cache if isinstance(cache, dict) else {}
    except (OSError, ValueError):
        cache = {}
    entry = cache.get(key) if isinstance(cache.get(key), dict) else {}
    now = time.time()
    try:
        age = now - float(entry.get("checked_at", 0))
    except (TypeError, ValueError):
        age = -1.0
    if not refresh and isinstance(entry.get("private"), bool) and 0 <= age + 60 and age < VISIBILITY_TTL:
        return ("private" if entry["private"] else "public"), f"cache, {int(age // 3600)} h old"
    prog = stub_program("GATEWARDEN_GH", "gh")
    if not prog:
        return "unknown", "GATEWARDEN_GH unreadable"
    env = dict(os.environ, GH_PROMPT_DISABLED="1", GH_NO_UPDATE_NOTIFIER="1", NO_COLOR="1")
    try:
        p = subprocess.run([*prog, "api", f"repos/{slug}", "--jq", ".private"], capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=hl.budget_timeout(8), env=env,
                           stdin=subprocess.DEVNULL, creationflags=hl.NO_WINDOW)
    except (OSError, subprocess.SubprocessError):
        return "unknown", "gh could not run"
    said = (p.stdout or "").strip().lower()
    if p.returncode != 0 or said not in ("true", "false"):
        return "unknown", "gh could not read the repo"
    cache[key] = {"private": said == "true", "checked_at": now}
    try:
        hl.write_json_atomic(path, cache)
    except OSError:
        pass  # the answer stands; the next push asks again
    return ("private" if said == "true" else "public"), "gh api"


def remote_main(repo: str, remote: str) -> tuple[str, str, str]:
    """(the remote's default branch, its tip or "", a note), from `git ls-remote --symref <remote> HEAD`;
    the local tracking refs when the remote cannot be reached. Read once per run."""
    key = (os.path.normcase(os.path.abspath(repo or ".")), remote)
    if key in _MAIN:
        return _MAIN[key]
    os.environ["GIT_TERMINAL_PROMPT"] = "0"
    name, tip, note = "main", "", ""
    try:
        listed = hl.run_git(repo, "ls-remote", "--symref", remote, "HEAD", timeout=10)
        for line in listed.splitlines():
            m = re.match(r"^ref:\s*refs/heads/(\S+)\s+HEAD$", line.strip())
            if m:
                name = m.group(1)
            elif re.match(r"^[0-9a-f]{40,64}\s+HEAD$", line.strip()):
                tip = line.split()[0]
        if not tip:
            note = f"the remote has no {name} branch"
    except Exception:
        try:
            name = hl.run_git(repo, "symbolic-ref", "--short", f"refs/remotes/{remote}/HEAD").split("/", 1)[-1]
        except RuntimeError:
            pass
        try:
            tip = hl.run_git(repo, "rev-parse", "--verify", "--quiet", f"refs/remotes/{remote}/{name}")
            note = "remote not reached; measured against the local tracking ref"
        except RuntimeError:
            note = "remote not reached and no local tracking ref"
    _MAIN[key] = (name, tip, note)
    return _MAIN[key]


def off_main(repo: str, remote: str, sha: str) -> tuple[str, int, str]:
    """(main's name, how many commits `sha` carries that the remote's main does not hold, a note)."""
    name, tip, note = remote_main(repo, remote)
    if tip:
        try:
            hl.run_git(repo, "cat-file", "-e", f"{tip}^{{commit}}")
            return name, int(hl.run_git(repo, "rev-list", "--count", sha, f"^{tip}") or 0), note
        except RuntimeError:
            note = f"the remote's {name} tip is not in this clone (moved or rewritten); fetch first"
    return name, int(hl.run_git(repo, "rev-list", "--count", sha) or 0), note


def fast_forward(repo: str, remote: str, sha: str) -> tuple[bool, str]:
    """(True, "") when `sha` is a fast-forward of the remote's main: the main tip read from the remote is
    an ancestor of `sha` and every commit between them has one parent, so the branch carries only new
    linear work on today's main. Otherwise (False, why). An unreachable remote, a tip missing from the
    clone, or a merge commit in the range is not a fast-forward (P-2026-11-04-01)."""
    name, tip, note = remote_main(repo, remote)
    if not tip or note:
        return False, note or f"the remote's {name} tip is unknown"
    try:
        hl.run_git(repo, "cat-file", "-e", f"{tip}^{{commit}}")
    except RuntimeError:
        return False, f"the remote's {name} tip is not in this clone; fetch first"
    try:
        hl.run_git(repo, "merge-base", "--is-ancestor", tip, sha)
    except RuntimeError:
        return False, f"the branch is not built on {remote}/{name}'s tip; rebase it on a fresh fetch"
    try:
        merges = hl.run_git(repo, "rev-list", "--merges", "--count", sha, f"^{tip}")
    except RuntimeError:
        return False, "the range could not be read"
    if int(merges or 0):
        return False, f"the range holds {merges} merge commit(s); a merge can carry history not on {name}"
    return True, ""


# P-2026-11-04-01 (owner 2026-11-04): on a public repo the PR is the merge path. A fast-forward branch
# passes once the leak checks have read its range; main (or the default branch) is not pushed straight.
MAIN_RULE = "push_gate.public_main"
LEAK_RULE = "push_gate.public_leak"
ZERO_SHA = "0" * 40
# Secret shapes the gate reads itself, on added lines and commit messages of the range: provider token
# prefixes, a cloud access key id, a private key block, a URL carrying a password. Never echoed.
SECRET_SHAPES = re.compile(
    r"(?<![A-Za-z0-9])(?:ghp_|gho_|ghs_|ghu_|ghr_|github_pat_|glpat-|sk-ant-|sk-proj-|xox[abprs]-)"
    r"[A-Za-z0-9_\-]{16,}|(?<![A-Za-z0-9])AKIA[0-9A-Z]{16}(?![A-Za-z0-9])|-----BEGIN [A-Z ]*PRIVATE KEY-----"
    r"|https?://[^\s/@:]+:[^\s/@]+@")


def secret_lines(repo: str, sha: str, tip: str) -> int:
    """How many added lines and commit-message lines in `tip..sha` hold a secret shape."""
    diff = hl.run_git(repo, "log", "-p", "-U0", "--no-color", "--format=%B", sha, f"^{tip}", timeout=15)
    return sum(1 for ln in diff.splitlines()
               if not ln.startswith(("+++", "---", "-", "@@", "diff ", "index ")) and SECRET_SHAPES.search(ln))


def run_pre_push(repo: str, remote: str, branch: str, sha: str, tip: str) -> tuple[str, str]:
    """Run the repo's armed pre-push hook (core.hooksPath honoured; on the rig that is pii_guard: author
    and committer email, user-folder paths, personal emails, the private names list) over `tip..sha`
    through `git hook run`, before git would. ("ok" | "hit" | "not run", a masked detail)."""
    try:
        hook = hl.run_git(repo, "rev-parse", "--git-path", "hooks/pre-push")
    except RuntimeError:
        return "not run", "the hook path could not be read"
    path = hook if os.path.isabs(hook) else os.path.join(repo or ".", hook)
    if not os.path.isfile(path):
        return "not run", "no pre-push hook is armed for this repo (core.hooksPath or .git/hooks)"
    import tempfile
    fd, feed = tempfile.mkstemp(prefix="gw-prepush-", suffix=".txt")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(f"refs/heads/{branch} {sha} refs/heads/{branch} {tip or ZERO_SHA}\n")
        hl.check_budget()
        p = subprocess.run(["git", "hook", "run", f"--to-stdin={feed}", "pre-push", "--", remote,
                            remote_url(repo, remote) or remote], cwd=repo or None, capture_output=True,
                           text=True, encoding="utf-8", errors="replace", timeout=hl.budget_timeout(12),
                           stdin=subprocess.DEVNULL, creationflags=hl.NO_WINDOW)
    except (OSError, subprocess.SubprocessError):
        return "not run", "the pre-push hook could not run in time"
    finally:
        try:
            os.remove(feed)
        except OSError:
            pass
    detail = " / ".join(hl.mask(ln.strip())[:160] for ln in (p.stderr + p.stdout).splitlines() if ln.strip())[:400]
    if p.returncode == 0:
        return "ok", ""
    if "cannot find a hook" in p.stderr or p.returncode == 129:
        return "not run", detail or "git could not run the hook"
    return "hit", f"exit {p.returncode}" + (f": {detail}" if detail else "")


def leak_check(push: dict, r: dict, tip: str, slug: str) -> str:
    """Run the leak checks over the range a public fast-forward branch publishes. Refuses (hard: a
    publish cannot be taken back) on a hit or on a check that could not run; returns the note text."""
    repo, branch = push["repo"], r["dst"]
    rows = [("read", push.get("segment", "?")), ("branch", f"{branch} → {r['remote']} ({slug}, public)"),
            ("range", f"{tip[:12]}..{r['sha'][:12]}")]
    fix = (f"the branch is not public yet: rewrite {branch}'s commits locally to drop the value, stamp and "
           "push again; a true false positive is the owner's push, in their own terminal")
    try:
        n = secret_lines(repo, r["sha"], tip)
    except RuntimeError:
        n = -1
    if n:
        why = ("the leak check could not read the range" if n < 0 else
               f"{n} line(s) in the range hold a secret-shaped value (token, key or URL password)")
        hl.block(hl.note("push gate", "refused", why=f"{why}; `{branch}` would publish it on a public repo.",
                         rows=rows + [("check", "gate secret shapes: " + ("not run" if n < 0 else "hit"))], fix=fix),
                 rule=LEAK_RULE, hard=True)
    state, detail = run_pre_push(repo, r["remote"], branch, r["sha"], tip)
    if state != "ok":
        why = (f"the pre-push leak check did not pass ({detail}); `{branch}` would publish the range on a "
               "public repo" if state == "hit" else
               f"the pre-push leak check was not run ({detail}): a check that did not run is never a pass")
        hl.block(hl.note("push gate", "refused", why=why, rows=rows + [("check", f"pre-push hook: {state}")],
                         fix=fix if state == "hit" else
                         "arm the repo's pre-push leak check (the rig's pii_guard through core.hooksPath), then push"),
                 rule=LEAK_RULE, hard=True)
    return "leak check passed (gate secret shapes, pre-push hook)"


def public_main(push: dict, r: dict, main: str, slug: str, source: str) -> list[tuple[str, str]]:
    """A push to main or the default branch of a public repo: the PR is the merge path (P-2026-11-04-01)."""
    noun = "commit" if r["count"] == 1 else "commits"
    why = (f"this push sends {r['count']} {noun} straight to {r['remote']}/{r['dst']} on {slug}, a public "
           "repository: there the PR is the merge path, so main is never pushed (P-2026-11-04-01).")
    mode = hl.mode_for(MAIN_RULE)
    if mode == "guard":
        hl.block(hl.note("push gate", "refused", why=why,
                         rows=[("read", push.get("segment", "?")), ("target", f"{r['remote']}/{r['dst']}"),
                               ("visibility", f"public ({source})")],
                         fix=f"push the work as a branch built on a fresh {r['remote']}/{main} (a fast-forward), "
                             "open a PR, wait for hosted CI, merge it there"),
                 rule=MAIN_RULE)
    nudged = mode == "nudge" and not hl._nudged_before(MAIN_RULE)
    hl.log_event(MAIN_RULE, mode, "nudged" if nudged else "logged", why, False)
    return [("public", f"nudge: {why} Push a branch and land it through a PR")] if nudged else []


def public_branch(push: dict, rows: list[dict]) -> list[tuple[str, str]]:
    """The public-branch rule for one push: refuses in guard, else returns rows for the cleared note
    (the nudge, the fast-forward pass, or "visibility unknown"). Watch logs only. A push to main on a
    public repo is push_gate.public_main's; the leak checks on a passing branch are push_gate.public_leak's."""
    out: list[tuple[str, str]] = []
    repo = push["repo"]
    for r in rows:
        if not r["count"] or r.get("tag"):
            continue
        main, n, note = off_main(repo, r["remote"], r["sha"])
        to_main = r["dst"] in ("main", main)
        if not to_main and n == 0:
            continue
        noun = "commit" if n == 1 else "commits"
        branch, where = r["dst"], f"{r['remote']}/{main}"
        slug = github_slug(remote_url(repo, r["remote"]))
        state, source = visibility(slug) if slug else ("unknown", "not a GitHub remote")
        if state == "private":
            continue
        if state == "unknown":
            if not to_main:
                out.append(("public", f"visibility unknown ({source}); `{branch}` has {n} {noun} not on {where}, "
                                      "pushed as before"))
            continue
        if to_main:
            out += public_main(push, r, main, slug, source)
            continue
        # P-2026-11-04-01 (owner 2026-11-04): a fast-forward of the remote's main carries only the new
        # work, which the PR then lands; it passes once the leak checks have read that range.
        ff, ff_why = fast_forward(repo, r["remote"], r["sha"])
        if ff:
            checked = leak_check(push, r, remote_main(repo, r["remote"])[1], slug)
            hl.log_event(PUBLIC_RULE, hl.mode_for(PUBLIC_RULE), "passed",
                         f"{branch}: fast-forward of {where}, {n} {noun} made public", False)
            out.append(("public", f"`{branch}` is a fast-forward of {where}: its {n} new {noun} become public "
                                  f"on {slug} with this push; land them through a PR"))
            out.append(("rule", f"a pushed branch is already public on {slug}"))
            out.append(("leaks", checked))
            continue
        why = (f"`{branch}` carries {n} {noun} not on {where}, and {slug} is a public repository: the push "
               f"would publish them (observation 0441). It is not a fast-forward: {ff_why}.")
        mode = hl.mode_for(PUBLIC_RULE)
        if mode == "guard":
            hl.block(hl.note("push gate", "refused", why=why,
                             rows=[("read", push.get("segment", "?")), ("branch", f"{branch} → {r['remote']}"),
                                   ("off main", f"{n} {noun}" + (f" ({note})" if note else "")),
                                   ("visibility", f"{PUBLIC_STOP} ({source})")],
                             fix=f"rebase {branch} onto a fresh {where} with no merge commits so it is a "
                                 f"fast-forward, then push it and land it through a PR; or push {branch} to "
                                 "a private remote"),
                     rule=PUBLIC_RULE)
        nudged = mode == "nudge" and not hl._nudged_before(PUBLIC_RULE)
        hl.log_event(PUBLIC_RULE, mode, "nudged" if nudged else "logged", why, False)
        if nudged:
            out.append(("public", f"nudge: {branch} carries {n} {noun} not on {where}; {slug} is public. "
                                  f"Rebase it onto a fresh {where} so it is a fast-forward, then land it through a PR"))
    return out


def visibility_main(argv: list[str]) -> int:
    """`push_gate.py visibility --repo <dir> [--remote origin] [--refresh]`: print what the public-branch
    rule reads for that remote. Read-only on GitHub; --refresh makes the one `gh api` call now."""
    ap = argparse.ArgumentParser(prog="push_gate.py visibility")
    ap.add_argument("--repo", default=".")
    ap.add_argument("--remote", default="origin")
    ap.add_argument("--refresh", action="store_true")
    a = ap.parse_args(argv)
    slug = github_slug(remote_url(a.repo, a.remote))
    if not slug:
        print(f"{a.remote}: visibility unknown (not a GitHub remote); the public-branch rule does not apply")
        return 0
    state, source = visibility(slug, refresh=a.refresh)
    print(f"{slug}: {state} ({source})")
    return 0


def refuse_hard(pushes: list[dict]) -> None:
    """Every hard refusal for every push, before any slow range work (a timeout must not reach them)."""
    for check in (lambda p: refused_flag(p["args"]), lambda p: config_refusal(p["repo"], p["args"])):
        for push in pushes:
            why = check(push)
            if why:
                # Name what was read (observation 0327): a refusal the agent cannot
                # explain can only be retried or routed around.
                hl.block(hl.note("push gate", "refused", why=f"a {why} push is refused.",
                                 rows=[("read", push.get("segment", "?")),
                                       ("rule", "pushes go to origin, one named range, never forced or deleting")],
                                 fix="none for Claude; if the owner wants this push, the owner runs it"),
                         rule="push_gate.irreversible", hard=True)


HERE = os.path.dirname(os.path.abspath(__file__))


def range_view(rows: list[dict]) -> tuple[list[tuple[str, str]], list[str]]:
    """Note rows (target, commits) and item lines (`<sha>  <subject>`) for the pushes' ranges."""
    out, items = [], []
    for r in rows:
        out += [("target", f"{r['remote']}/{r['dst']}"),
                ("commits", f"{r['count']}" + (f" ({r['note']})" if r.get("note") else ""))]
        items += [re.sub(r"^(\S+) ", r"\1  ", ln) for ln in r["log"].split("\n") if ln.strip()]
    return out, items


def over_max(total: int, named) -> str:
    return f"this push sends {total} commits; the request named at most {named}."


def check_push(push: dict) -> dict:
    """Return the push's note rows, commit lines and skipped CI checks; block otherwise (soft rules)."""
    repo = push["repo"]
    rows = ranges(repo, push["args"])
    total = sum(r["count"] for r in rows)
    view, items = range_view(rows)
    if total == 0:
        return {"rows": view + [("status", "nothing new to push")], "items": items, "partial": [],
                "ranges": rows, "checked": False}
    view += public_branch(push, rows)  # observation 0441: before the intent, so the fix comes first
    d = gw_dir(repo)
    head = rows[-1]["sha"][:12]
    intend = f'python "{os.path.join(HERE, "push_gate.py")}" intend --repo "{repo}"'

    def refuse(why: str, fix: str, rule: str) -> None:
        hl.block(hl.note("push gate", "refused", why=why, rows=view, items=items, fix=fix), rule=rule)

    if os.environ.get("GATEWARDEN_PUSH_NO_INTENT") != "1":
        intent_path = os.path.join(d, "push-intent.json")
        # R6: only an intent signed under this install's key counts; any other is no intent.
        intent, why = hl.load_signed(intent_path, "push-intent")
        if not intent or float(intent.get("expires_at", 0)) < time.time():
            state = "expired" if intent else why if why in ("absent", "unreadable") else (
                f"the file on disk is {why}: run the intend command again")
            if push.get("intend_on_line"):
                # Review 2026-11-11: the gate reads the whole line before any of it runs, so an intend
                # chained before the push has not been recorded yet. That is by design; say so.
                refuse(f"no live push intent for this repo ({state}). The intend "
                       "on this line has not run yet: the gate checks the whole line before any part runs. "
                       "Run intend as its own command, then the push.",
                       f"{intend} --max {total} --head {head}   (its own command, then the push)",
                       "push_gate.no_intent")
            refuse(f"no live push intent for this repo ({state}). Record the "
                   "range the request named first.", f"{intend} --max {total} --head {head}", "push_gate.no_intent")
        if total > int(intent.get("max_commits", 0)):
            refuse(over_max(total, intent.get("max_commits")),
                   f"push only the named range, or if the request covers all {total}: {intend} --max {total}",
                   "push_gate.range")
        want = intent.get("head")
        if want and all(not r["sha"].startswith(want.lower()) for r in rows):
            refuse(f"the intent names head {want[:12]}, but this push sends "
                   f"{', '.join(r['sha'][:12] for r in rows)}.",
                   f"push the named head, or if the request named this one: {intend} --max {total} --head {head}",
                   "push_gate.head")
    # R6: a stamp whose signature does not check under this install's key is no stamp at all.
    stamp, why = hl.load_signed(os.path.join(d, "ci-pass.json"), "ci-pass")
    stamp = stamp or {}
    bad = "" if why in ("", "absent") else f" The stamp on disk is {why}: run the stamp command again."
    for r in rows:
        if stamp.get("head") != r["sha"]:
            stamp_cmd = f'python "{os.path.join(HERE, "ci_stamp.py")}" run --repo "{repo}"'
            if not has_ci(repo):  # observation 0455: a repo with no CI gets the gate's baseline, not improvised steps
                refuse(f"no local CI pass for {r['sha'][:12]}.{bad} This repo has no CI (no tracked workflow or "
                       "ci-local script): stamp it with ci_stamp.py --no-ci, the gate's own baseline. Then push.",
                       f"{stamp_cmd} --no-ci", "push_gate.no_ci")
            refuse(f"no local CI pass for {r['sha'][:12]}.{bad} Run the repo's CI steps through ci_stamp.py, one "
                   "--step each (or one command after --), with no `bash -c` wrapper: on Windows it can start "
                   "WSL instead of Git Bash. Then push.",
                   f'{stamp_cmd} --step "<step 1>" --step "<step 2>"', "push_gate.no_ci")
    # A stamp that left a CI check out is partial: say so loudly (observation 0354). So is one that
    # covered fewer of its workflow's run: steps than the workflow has (B6, observation 0367).
    short = []
    try:
        total, covered = int(stamp.get("workflow_steps") or 0), int(stamp.get("steps_covered") or 0)
    except (TypeError, ValueError):
        total = covered = 0
    if total and covered < total:
        short.append(f"local CI covered {covered} of {total} run: steps in {stamp.get('workflow', 'the workflow')}")
    # A step the run itself printed as skipped or not run is partial too (observation 0780, 2026-12-14).
    skipped = [f"{n}: skipped in the stamped run" for n in stamp.get("steps_skipped") or [] if isinstance(n, str)]
    return {"rows": view, "items": items, "partial": list(stamp.get("excluded") or []) + skipped + short,
            "ranges": rows, "checked": True, "no_ci": bool(stamp.get("no_ci"))}


HAS_CI = re.compile(r"(?i)^\.github/workflows/[^/]+\.ya?ml$|(?:^|/)ci[-_]local(?:\.[a-z0-9]+)?$")


def has_ci(repo: str) -> bool:
    """True when the repo tracks a CI workflow or a ci-local script (ci_stamp.py's HAS_CI; observation
    0455). True when git cannot say, so the refusal keeps asking for the repo's own steps."""
    try:
        out = hl.run_git(repo, "ls-files")
    except Exception:  # noqa: BLE001 - a git failure must not turn into a --no-ci suggestion
        return True
    return not out or any(HAS_CI.search(f) for f in out.splitlines())


def owner_line(views: list[dict]) -> str:
    """The owner's copy of a cleared push: ONE line. The host prefixes every line of a hook's
    message with its own label, so the multi-line note reads as noise there; Claude still gets
    the full note as context. It says where the push goes, what it carries, and what was proved."""
    parts = []
    for v in views:
        for r in v["ranges"]:
            dest = f"{r['remote']}/{r['dst']}"
            if not r["count"]:
                parts.append(f"nothing new → {dest}")
                continue
            log = [ln for ln in r["log"].split("\n") if ln.strip()]
            noun = "commit" if r["count"] == 1 else "commits"
            if r["count"] == 1 and log:
                sha, _, subject = log[0].partition(" ")
                what = f"{sha[:7]} {hl.clip(subject, 56)}"
            else:
                what = f"{log[-1].split(' ')[0][:7]}..{log[0].split(' ')[0][:7]}" if log else r["sha"][:7]
            parts.append(f"{r['count']} {noun} → {dest} · {what}")
    proofs = []
    if any(v["checked"] for v in views):
        if os.environ.get("GATEWARDEN_PUSH_NO_INTENT") != "1":
            proofs.append("intent ✓")
        partial = [s for v in views for s in v["partial"]]
        no_ci = all(v.get("no_ci") for v in views if v["checked"])
        proofs.append(f"local CI PARTIAL ({len(partial)} left to GitHub CI)" if partial
                      else "no-CI baseline ✓" if no_ci else "local CI ✓")
    return " · ".join([f"{hl.GLYPHS['cleared']} push gate", *parts, *proofs])


def line_moves_head(cmd: str) -> bool:
    """True when any segment of the line runs a git command that can move HEAD (0407's list)."""
    for seg in [s for t in hl.readings(cmd) for s in hl.segments(t)]:
        toks = hl.tokens(seg)
        k = command_index(toks)
        if k is None or hl.prog(toks[k]) != "git":
            continue
        j = k + 1
        while j < len(toks) and toks[j].startswith("-"):
            j += 2 if toks[j] in GIT_OPTS_WITH_VALUE else 1
        if j < len(toks) and moves_head(hl.word(toks[j]), [arg(t) for t in toks[j + 1:j + 2]]
                                        + (["--"] if "--" in toks[j + 1:] else [])):
            return True
    return False


def verify_main(ev: dict, cmd: str) -> None:
    """PostToolUse (observation 0399): after a shell call that pushed, ask the remote whether it now holds
    what was pushed. git once printed "Everything up-to-date" with two commits still ahead; a push the
    remote did not take is reported as a failure, never as done. Read-only: it never blocks or refuses,
    and it asks for no intent or stamp. Silent when the line moves HEAD after the push (the local head
    is then not what was pushed) or when nothing was pushed."""
    if ev.get("tool_name") not in hl.SHELL_TOOLS or not PUSH_HINT.search(hl.despliced(cmd)):
        hl.allow()
    try:
        pushes = all_pushes(cmd, ev.get("cwd") or os.getcwd(), head_moves=False)
    except PushBlock:
        hl.allow()  # the pre-push gate refused or could not read it: nothing to compare
    if not pushes or line_moves_head(cmd):
        hl.allow()
    behind, unreached = [], []
    for push in pushes:
        for r in ranges(push["repo"], push["args"]):
            if r["note"].startswith("remote not reached"):
                unreached.append(f"{r['remote']}/{r['dst']}")
            elif r["count"]:
                behind.append(r)
    if behind:
        r = behind[0]
        noun = "commit" if r["count"] == 1 else "commits"
        reason = (f"push gate: the remote did not move. {r['remote']}/{r['dst']} still lacks {r['count']} "
                  f"{noun} up to {r['sha'][:12]} after this push, whatever git printed (observation 0399). "
                  f"The push is not done. Run `git push -v {r['remote']} {r['dst']}` once, then compare "
                  f"`git ls-remote {r['remote']} {r['dst']}` with the local head, and report the push as "
                  "failed until they match.")
        line = (f"{hl.GLYPHS['refused']} push gate · remote did not move · {r['remote']}/{r['dst']} lacks "
                f"{r['count']} {noun} · {r['sha'][:7]}")
        sys.stdout.write(json.dumps({"decision": "block", "reason": reason, "systemMessage": line}) + "\n")
        sys.exit(0)
    if unreached:
        hl.allow(context=f"push gate: could not reach {', '.join(unreached)} to confirm the push landed. "
                         "Check `git ls-remote` against the local head before reporting it done.")
    hl.allow()


def hook_main() -> None:
    GIT_FOLDERS.clear()
    ev, raw = hl.read_event()
    cmd = hl.command_of(ev) if ev else ""
    if ev and ev.get("hook_event_name") == "PostToolUse":
        try:
            verify_main(ev, cmd)
        except SystemExit:
            raise
        except Exception:
            hl.allow()  # a check after the fact never fails the call it follows

    hl.start_budget("push_gate.shape", "push gate: this push could not be checked in time.",
                    lambda: names_push(cmd or raw))
    try:
        if ev is None:
            raise ValueError("unreadable hook input")
        if ev.get("tool_name") not in hl.SHELL_TOOLS:
            hl.allow()
        if len(cmd) > hl.BIG:  # V-K8w F8: never parse a huge command word by word
            if names_push(cmd):
                hl.block(f"push gate: a command over {hl.BIG // 1000} KB that names push is not parsed word "
                         "by word. Blocked; run the push as a plain `git push` line." + push_quote(cmd),
                         rule="push_gate.shape", hard=True)
            hl.allow()
        head_move = None
        try:
            pushes = all_pushes(cmd, ev.get("cwd") or os.getcwd())
        except HeadMoveBlock as exc:
            # A HEAD move before the push (0407) is a range question, so it follows the range mode. The
            # line is read again without that rule first, so every hard refusal and shape still applies.
            head_move = exc
            try:
                pushes = all_pushes(cmd, ev.get("cwd") or os.getcwd(), head_moves=False)
            except PushBlock as inner:
                hl.block(str(inner), rule=inner.rule, hard=True)
        except PushBlock as exc:
            # Hard (K7-4-01): a push the gate cannot read may be a force or delete push in disguise.
            hl.block(str(exc), rule=exc.rule, hard=True)
        for p in pushes:  # B3 (observation 0435): the folder is made by this same command
            if not os.path.isdir(p["repo"]):
                hl.block(hl.note("push gate", "refused",
                                 why="the push target is created in this same command, so it cannot be "
                                     "checked before the command runs.",
                                 rows=[("read", p.get("segment", "?")), ("folder", p["repo"])],
                                 fix="create and commit first, then push in its own call"),
                         rule="push_gate.unreadable", hard=True)
        if head_move is not None:
            refuse_hard(pushes)
            if hl.mode_for(head_move.rule) != "watch":
                hl.block(str(head_move), rule=head_move.rule)
            hl.log_event(head_move.rule, "watch", "logged", str(head_move), False)
        if not pushes:
            hl.allow()
        refuse_hard(pushes)
        same_line = bool(re.search(r"push_gate\.py[\"']?\s+(?:intend|preflight)\b", cmd))
        for p in pushes:
            p["intend_on_line"] = same_line
        views = [check_push(p) for p in pushes]
        rows = [r for v in views for r in v["rows"]]
        partial = [s for v in views for s in v["partial"]]
        if partial:
            rows.append(("partial", "local CI was PARTIAL, not the CI verdict; not run locally: "
                         + "; ".join(partial) + ". CI on the push decides those."))
        msg = hl.note("push gate", "cleared", rows=rows, items=[i for v in views for i in v["items"]])
        loud = hl.mode_for("push_gate.no_intent") == "guard" or bool(partial)
        line = owner_line(views)
        if partial:  # the owner still needs the names of the checks local CI skipped
            line += " — not run locally: " + "; ".join(partial)
        hl.allow(context=msg, message=line if loud else "")
    except SystemExit:
        raise
    except Exception as exc:  # fail closed for a push
        if re.search(r"\bpush\b", raw or "") or hl.budget_hit():
            # git's stderr can echo a remote URL or a ref name: mask secret shapes (K7-4-12).
            hl.block(f"push gate: could not check this push ({type(exc).__name__}: {hl.scrub(str(exc))}). "
                     "Blocked.", rule="push_gate.unreadable", hard=True)
        hl.allow()


def intend_main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(prog="push_gate.py intend")
    ap.add_argument("--repo", default=".")
    ap.add_argument("--max", type=int, required=True, dest="max_commits")
    ap.add_argument("--head")
    ap.add_argument("--ttl", type=int, default=900)
    ap.add_argument("--quiet", action="store_true", help="the one-line verdict only (it is one line already)")
    a = ap.parse_args(argv)
    d = gw_dir(a.repo)
    os.makedirs(d, exist_ok=True)
    head = a.head
    if head:
        try:  # store the full sha, so a short one on the command line still matches
            head = hl.run_git(a.repo, "rev-parse", f"{head}^{{commit}}")
        except RuntimeError:
            print(f"push intent: {head} is not a commit in this repo", file=sys.stderr)
            return 2
    data = {"max_commits": a.max_commits, "head": head, "written_at": time.time(),
            "expires_at": time.time() + a.ttl}
    hl.write_json_atomic(os.path.join(d, "push-intent.json"), hl.sign_stamp("push-intent", data))
    print(f"push intent recorded: at most {a.max_commits} commit(s)"
          + (f", head {head[:12]}" if head else "") + f", for {a.ttl} s")
    return 0


def preflight_args(repo: str) -> list[str]:
    """The push a preflight stands for: this branch to its own name. A new branch often tracks
    origin/main, and a bare read of that would take it for a push to main."""
    branch = hl.run_git(repo, "rev-parse", "--abbrev-ref", "HEAD")
    if branch == "HEAD":
        return []
    return [ranges(repo, [])[0]["remote"], branch]


def before_ci(repo: str, args: list[str], most: int) -> str:
    """The hook's own refusal of this push, as far as it needs no stamp and no intent (observation 0955);
    "" when it has none. The rules' modes hold: what the hook only logs is not refused here."""
    import contextlib
    import io
    push = {"repo": repo, "args": args, "segment": " ".join(["git push", *args])}
    said = io.StringIO()
    try:
        with contextlib.redirect_stderr(said), contextlib.redirect_stdout(io.StringIO()):
            refuse_hard([push])
            rows = ranges(repo, args)
            total = sum(r["count"] for r in rows)
            if total > most and hl.mode_for("push_gate.range") == "guard":
                hl.block(hl.note("push gate", "refused", why=over_max(total, most), rows=range_view(rows)[0],
                                 fix="push only the named range, or name them all with --max if the request does"),
                         rule="push_gate.range")
            if total:
                public_branch(push, rows)
    except SystemExit as exc:
        return said.getvalue().strip() or f"exit {exc.code}"
    return ""


def preflight_main(argv: list[str]) -> int:
    """S3: the local CI stamp, the push intent and a one-line verdict in one call. It never pushes; the
    push stays its own visible call. What the gate can refuse without a stamp (--max, a merge commit or
    a secret shape on a public repo) is refused before the CI starts; --dry does only that part.

      python push_gate.py preflight --repo <r> --max <n> [--head <sha>] [--ttl 900] [--excluded "N: R"]
          [--workflow <file> [--covers N|all]] [--step "<cmd>" ...] [--quiet] [--dry] [-- <ci command>]

    The CI run has ci_stamp.py's rules (clean tree, HEAD unmoved, a skipped check is no stamp unless
    --excluded) and its full log stays in <git dir>/gatewarden/ci-last.log. The intent names the stamped
    head unless --head names another."""
    ap = argparse.ArgumentParser(prog="push_gate.py preflight")
    ap.add_argument("--repo", default=".")
    ap.add_argument("--max", type=int, required=True, dest="max_commits")
    ap.add_argument("--head")
    ap.add_argument("--ttl", type=int, default=900)
    ap.add_argument("--excluded", action="append", default=[])
    ap.add_argument("--step", action="append", default=[])
    ap.add_argument("--workflow")
    ap.add_argument("--covers")
    ap.add_argument("--runs", type=int, default=1)
    ap.add_argument("--quiet", action="store_true", help="accepted for symmetry; the output is one line")
    ap.add_argument("--dry", action="store_true", help="only the checks before the CI: no run, stamp or intent")
    ap.add_argument("command", nargs=argparse.REMAINDER)
    a = ap.parse_args(argv)
    try:
        push_args = preflight_args(a.repo)
        refused = before_ci(a.repo, push_args, a.max_commits)
    except (RuntimeError, OSError, subprocess.SubprocessError) as exc:
        refused = f"the push could not be read ({type(exc).__name__}: {hl.scrub(str(exc))})"
    if refused:
        print(f"preflight: refused before CI: {refused}", file=sys.stderr)
        return 2
    if a.dry:
        print(f"preflight: nothing refused before CI (git push {' '.join(push_args)}); no CI run, no intent")
        return 0
    stamp_args = [sys.executable, os.path.join(HERE, "ci_stamp.py"), "run", "--repo", a.repo, "--quiet",
                  "--runs", str(a.runs)]
    for item in a.excluded:
        stamp_args += ["--excluded", item]
    for step in a.step:
        stamp_args += ["--step", step]
    if a.workflow:
        stamp_args += ["--workflow", a.workflow] + (["--covers", a.covers] if a.covers else [])
    cmd = a.command[1:] if a.command[:1] == ["--"] else a.command
    if cmd:
        stamp_args += ["--", *cmd]
    p = subprocess.run(stamp_args, stdin=subprocess.DEVNULL, capture_output=True, text=True,
                       encoding="utf-8", errors="replace", creationflags=hl.NO_WINDOW)
    said = " ".join(((p.stdout or "") + " " + (p.stderr or "")).split())
    if p.returncode != 0:
        print(f"preflight: no stamp, no intent ({hl.clip(said, 200)})", file=sys.stderr)
        return p.returncode
    stamp, why = hl.load_signed(os.path.join(gw_dir(a.repo), "ci-pass.json"), "ci-pass")
    if stamp is None:
        print(f"preflight: the stamp could not be read back ({why}); no intent recorded", file=sys.stderr)
        return 2
    head = a.head or stamp.get("head")
    import contextlib
    import io
    with contextlib.redirect_stdout(io.StringIO()):
        rc = intend_main(["--repo", a.repo, "--max", str(a.max_commits), "--head", head, "--ttl", str(a.ttl)])
    if rc != 0:
        print(f"preflight: CI stamped, but the intent was not recorded (head {head})", file=sys.stderr)
        return rc
    rows = ranges(a.repo, push_args)
    total = sum(r["count"] for r in rows)
    span = ", ".join(f"{r['remote']}/{r['dst']}..{r['sha'][:12]}" for r in rows)
    partial = list(stamp.get("excluded") or []) + [f"{n}: skipped in the stamped run" for n in
                                                    stamp.get("steps_skipped") or [] if isinstance(n, str)]
    if int(stamp.get("workflow_steps") or 0) > int(stamp.get("steps_covered") or 0):
        partial.append(f"{stamp.get('steps_covered')} of {stamp.get('workflow_steps')} workflow steps")
    print(f"preflight: {os.path.basename(os.path.abspath(a.repo))} · {span} · {total} "
          f"commit{'s' if total != 1 else ''} · stamp {str(stamp.get('head'))[:12]} · "
          + (f"PARTIAL ({'; '.join(partial)})" if partial else "full")
          + (f" · over the intent of {a.max_commits}" if total > a.max_commits else ""))
    return 0


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "intend":
        sys.exit(intend_main(sys.argv[2:]))
    if len(sys.argv) > 1 and sys.argv[1] == "preflight":
        sys.exit(preflight_main(sys.argv[2:]))
    if len(sys.argv) > 1 and sys.argv[1] == "visibility":
        sys.exit(visibility_main(sys.argv[2:]))
    hook_main()
