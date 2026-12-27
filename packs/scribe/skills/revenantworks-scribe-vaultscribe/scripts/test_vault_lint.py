"""Tests for vault_lint.py. Stdlib unittest only; every vault is invented and written into a
temporary folder. Personal-data and secret shapes are assembled at run time, so no tracked file
holds one.

Run: python -m unittest discover -s <skill>/scripts -p "test_*.py"
"""
import contextlib
import datetime
import io
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import unittest.mock
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import vault_lint  # noqa: E402

TODAY = datetime.date(2026, 11, 9)


def page(sources, body, updated="2026-11-01"):
    head = "---\nsources:\n" + "".join(f"  - {s}\n" for s in sources) + f"updated: {updated}\n---\n"
    return head + body


class Vault:
    def __init__(self, test):
        self.root = Path(tempfile.mkdtemp())
        test.addCleanup(shutil.rmtree, self.root, ignore_errors=True)
        for d in ("raw/notes", "wiki/topics"):
            (self.root / d).mkdir(parents=True)
        self.write("raw/tides.md", "Tides follow the moon.\n")
        self.write("raw/salt.md", "Sea salt is mostly sodium chloride.\n")
        self.write("wiki/topics/tides.md", page(["raw/tides.md"], "Tides. See [[salt]].\n"))
        self.write("wiki/topics/salt.md", page(["raw/salt.md"], "Salt. See [[tides]].\n", "2026-10-01"))
        self.write("wiki/index.md", "# Index\n- [[tides]] the tide page\n- [[salt]] the salt page\n")
        self.write("wiki/log.md", "## 2026-11-01 ingest | tides\n")
        self.write("wiki/privacy-signals.md", "")

    def write(self, rel, text):
        p = self.root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(text.encode("utf-8"))
        return p

    def lint(self, **kw):
        kw.setdefault("use_git", False)
        out, count = vault_lint.lint(self.root, today=TODAY, **kw)
        return "\n".join(out), count


class CleanVault(unittest.TestCase):
    def test_clean_vault_has_no_problems(self):
        out, count = Vault(self).lint()
        self.assertEqual(count, 0, out)
        self.assertIn("pages: 2", out)
        self.assertIn("raw files waiting to be ingested: 0", out)
        self.assertIn("NOT-RUN: raw change check (--no-git)", out)

    def test_review_lists_oldest_first(self):
        out, _ = Vault(self).lint(review=1)
        self.assertIn("REVIEW: salt (updated 2026-10-01)", out)
        self.assertNotIn("REVIEW: tides", out)


class Structure(unittest.TestCase):
    def test_broken_link_orphan_and_index(self):
        v = Vault(self)
        v.write("wiki/topics/moon.md", page(["raw/tides.md"], "Moon. See [[nowhere]].\n"))
        out, count = v.lint()
        self.assertIn("PROBLEM BROKEN-LINK: wiki/topics/moon.md links [[nowhere]]", out)
        self.assertIn("PROBLEM NOT-INDEXED: wiki/topics/moon.md", out)
        self.assertIn("PROBLEM ORPHAN: wiki/topics/moon.md", out)
        self.assertEqual(count, 3)

    def test_link_inside_code_is_not_a_link(self):
        v = Vault(self)
        v.write("wiki/topics/tides.md", page(["raw/tides.md"], "See [[salt]]. `[[ghost]]`\n"))
        out, count = v.lint()
        self.assertEqual(count, 0, out)

    def test_sources_missing_bad_and_escaping(self):
        v = Vault(self)
        v.write("wiki/topics/salt.md", "No front matter. [[tides]]\n")
        v.write("wiki/topics/tides.md", page(["raw/none.md", "raw/../wiki/index.md", "notes.md"], "[[salt]]\n"))
        out, _ = v.lint()
        self.assertIn("PROBLEM NO-SOURCES: wiki/topics/salt.md", out)
        for bad in ("raw/none.md", "raw/../wiki/index.md", "notes.md"):
            self.assertIn(f"cites {bad}, which is not a file under raw/", out)

    def test_sources_on_one_line(self):
        v = Vault(self)
        one = "---\nsources: [raw/tides.md, 'raw/salt.md']\nupdated: 2026-11-01\n---\n[[salt]]\n"
        v.write("wiki/topics/tides.md", one)
        v.write("wiki/topics/salt.md", page(["raw/tides.md"], "[[tides]]\n"))
        out, count = v.lint()
        self.assertEqual(count, 0, out)
        self.assertNotIn("NEW:", out)
        v.write("wiki/topics/tides.md", one.replace("raw/tides.md", "raw/none.md"))
        self.assertIn("PROBLEM BAD-SOURCE: wiki/topics/tides.md cites raw/none.md", v.lint()[0])
        v.write("wiki/topics/tides.md", one.replace("raw/tides.md, 'raw/salt.md'", " "))
        self.assertIn("PROBLEM NO-SOURCES: wiki/topics/tides.md", v.lint()[0])

    def test_hub_at_wiki_root_needs_no_sources(self):
        v = Vault(self)
        v.write("wiki/topics.md", "# Topics\n- [[tides]]\n- [[salt]]\n")
        v.write("wiki/index.md", "- [[topics]]\n- [[tides]]\n- [[salt]]\n")
        v.write("wiki/topics/salt.md", page(["raw/salt.md"], "Salt. [[topics]]\n"))
        out, count = v.lint()
        self.assertEqual(count, 0, out)
        v.write("wiki/topics.md", page(["raw/none.md"], "[[tides]] [[salt]]\n"))
        out, _ = v.lint()
        self.assertIn("PROBLEM BAD-SOURCE: wiki/topics.md cites raw/none.md", out)

    def test_index_lists_missing_page_and_duplicate_names(self):
        v = Vault(self)
        v.write("wiki/index.md", "- [[tides]]\n- [[salt]]\n- [[gone]]\n")
        v.write("wiki/other/Salt.md", page(["raw/salt.md"], "[[tides]]\n"))
        out, _ = v.lint()
        self.assertIn("PROBLEM INDEX-MISSING: wiki/index.md links [[gone]]", out)
        self.assertIn("PROBLEM DUP-NAME:", out)

    def test_new_raw_files_listed_and_snapshots_skipped(self):
        v = Vault(self)
        v.write("raw/clips/new-article.md", "A clipped article.\n")
        v.write("raw/empty.md", "")
        v.write("raw/snapshots/2026-11-01/team/handbook/README.md", "Handbook.\n")
        out, count = v.lint()
        self.assertIn("NEW: raw/clips/new-article.md", out)
        self.assertNotIn("raw/empty.md", out)
        self.assertNotIn("NEW: raw/snapshots", out)
        self.assertIn("raw files waiting to be ingested: 1", out)
        self.assertEqual(count, 0, out)


class TrustBoundary(unittest.TestCase):
    def test_exfiltration_and_hiding_routes(self):
        v = Vault(self)
        body = ("[[salt]]\n![chart](https://img.example.net/c.png?q=1)\n<img src=x>\n"
                "<iframe src=y></iframe>\n<script>1</script>\n<!-- hidden -->\n")
        v.write("wiki/topics/tides.md", page(["raw/tides.md"], body))
        out, count = v.lint()
        for code, line in (("REMOTE-EMBED", 7), ("HTML-IMG", 8), ("IFRAME", 9), ("SCRIPT", 10), ("HTML-COMMENT", 11)):
            self.assertIn(f"PROBLEM {code}: wiki/topics/tides.md:{line}", out)
        self.assertEqual(count, 5)

    def test_local_embed_and_fenced_html_pass(self):
        v = Vault(self)
        body = "[[salt]]\n![map](../assets/map.png)\n```html\n<!-- example -->\n<script></script>\n```\n"
        v.write("wiki/topics/tides.md", page(["raw/tides.md"], body))
        out, count = v.lint()
        self.assertEqual(count, 0, out)

    def flagged(self, body):
        v = Vault(self)
        v.write("wiki/topics/tides.md", page(["raw/tides.md"], "[[salt]]\n" + body))
        out, count = v.lint()
        return [ln.split(":")[0].removeprefix("PROBLEM ") for ln in out.splitlines() if "tides.md:" in ln], count

    def test_every_other_remote_load_is_flagged(self):
        far = "https://img.example.net/c.png"
        for code, body in (
                ("REMOTE-EMBED", f"![chart][p]\n\n[p]: {far}\n"),
                ("REMOTE-EMBED", f"![P][]\n\n[p]: <{far}>\n"),
                ("REMOTE-EMBED", f"![p]\n\n> [p]:\n> {far}\n"),
                ("REMOTE-EMBED", f"![r][]\n\n- [r]: {far}\n"),
                ("REMOTE-EMBED", f"![r]\n\n1. [r]: {far}\n"),
                ("REMOTE-EMBED", f"![r]\n\n> - [r]: {far}\n"),
                ("REMOTE-EMBED", "![x](https:\\/\\/img.example.net/c.png)\n"),
                ("REMOTE-EMBED", "![x](https&#58;//img.example.net/c.png)\n"),
                ("REMOTE-EMBED", "![x](https&colon;&sol;&sol;img.example.net/c.png)\n"),
                ("REMOTE-EMBED", "![r]\n\n[r]: https&#58;//img.example.net/c.png\n"),
                ("REMOTE-EMBED", "![x](https:/img.example.net/c.png)\n"),
                ("REMOTE-EMBED", "![x](file://img.example.net/c.png)\n"),
                ("REMOTE-EMBED", f"![a [b](c.png) d]({far})\n"),
                ("REMOTE-EMBED", f"![a ![b [c] d]({far}) e](f.png)\n"),
                ("REMOTE-EMBED", f"![a [b] c]({far})\n"),
                ("REMOTE-EMBED", f"![a[b]({far})\n"),
                ("REMOTE-EMBED", f"one ~~~ two\n![x]({far})\nthree ~~~ four\n"),
                ("REMOTE-EMBED", f"```\na\n```x\n```\n![x]({far})\n```\nb\n```\n"),
                ("REMOTE-EMBED", f"- ```\n  a\n  ```\n![x]({far})\n```\nb\n```\n"),
                ("HTML-EMBED", f"<video src={far}></video>\n"),
                ("HTML-EMBED", f"<svg><image href={far} /></svg>\n"),
                ("HTML-EMBED", f"<p style='background:url({far})'>x</p>\n"),
                ("HTML-EMBED", f"<object data={far}></object>\n"),
                ("HTML-EMBED", f"<embed src={far}>\n")):
            with self.subTest(body=body):
                self.assertEqual(self.flagged(body), ([code], 1))

    def test_only_the_start_of_an_address_is_read(self):
        row = "![a](" * 400
        self.assertEqual({len(hit[1]) for p in vault_lint.EMBEDS for hit in p.finditer(row) if hit.start() < 1000}, {300})
        long = "https://img.example.net/" + "c" * 5000
        for text in (f"![x]({long})\n", f"![r]\n\n[r]: {long}\n"):
            self.assertEqual([code for code, _ in vault_lint.active(text)], ["REMOTE-EMBED"], text[:30])

    def test_links_footnotes_and_fenced_examples_pass(self):
        far = "https://docs.example.net/a"
        for body in (
                f"![[map.png]] and [the docs][d]\n\n[d]: {far}\n",
                f"![map](../assets/map.png) [docs]({far}) and a note.[^1]\n\n[^1]: {far}\n",
                "![m][m]\n\n[m]: ../assets/map.png\n",
                f"![m][m]\n\n- [m]: ../assets/map.png\n- [n]: {far}\n",
                "![m](file:///srv/map.png) ![n](https-guide/map.png) ![o](/assets/map.png)\n",
                "The style = plain, the source and the link stay.\n",
                f"~~~html\n![x]({far})\n<video src=x>\n~~~\n",
                "Write `<video>` or `![x](https://a.example)` in code.\n"):
            with self.subTest(body=body):
                self.assertEqual(self.flagged(body), ([], 0))

    def test_raw_html_is_not_flagged_as_active(self):
        v = Vault(self)
        v.write("raw/clips/page.md", "<!-- tracker --><img src=https://t.example.net/p.gif>\n")
        out, _ = v.lint()
        self.assertNotIn("HTML-COMMENT", out)
        self.assertNotIn("HTML-IMG", out)


class Questions(unittest.TestCase):
    ASK = "How does the moon move the tides?"

    def rivals(self, v, body, count=6):
        for n in range(count):
            v.write(f"wiki/topics/rival-{n}.md", page(["raw/tides.md"], body))

    def asked(self, v, listing):
        v.write("tools/questions.txt", listing)
        out, count = v.lint()
        return [ln for ln in out.splitlines() if ln.startswith(("questions:", "GAP:", "MISS:"))], count

    def test_no_file_no_output(self):
        out, _ = Vault(self).lint()
        for word in ("questions", "GAP", "MISS"):
            self.assertNotIn(word, out)

    def test_a_hit_is_only_counted(self):
        v = Vault(self)
        v.write("wiki/topics/tides.md", page(["raw/tides.md"], "The moon moves each tide. [[salt]]\n"))
        for answer in ("tides", "[[Tides]]", "wiki/topics/tides.md", "[[tides|The tides]]", "[[tides#When]]",
                       "[[topics/tides#When|the | tides]]"):
            with self.subTest(answer=answer):
                found, count = self.asked(v, f"\ufeff# real questions\n\n{self.ASK} | {answer}\n")
                self.assertEqual((found, count), (["questions: 1, gaps: 0, misses: 0"], 0))

    def test_a_question_without_a_page_is_a_gap(self):
        listing = "Who pays | the ferry | \nWhat is brine?\nWhat is foam? | foam\n"
        found, count = self.asked(Vault(self), listing)
        self.assertEqual(found, ["questions: 3, gaps: 3, misses: 0",
                                 "GAP: Who pays | the ferry (no page named)",
                                 "GAP: What is brine? (no page named)",
                                 "GAP: What is foam? (no page [[foam]])"])
        self.assertEqual(count, 0)

    def test_a_page_outside_the_first_five_is_a_miss(self):
        v = Vault(self)
        self.rivals(v, "The moon moves the tide.\n", 5)
        problems = v.lint()[1]
        found, count = self.asked(v, f"{self.ASK} | salt\n{self.ASK} | tides\nWhy? | salt\n")
        first = ", ".join(f"rival-{n}" for n in range(5))
        self.assertEqual(found, ["questions: 3, gaps: 0, misses: 3",
                                 f"MISS: {self.ASK} (not [[salt]]; first: {first})",
                                 f"MISS: {self.ASK} (not [[tides]]; first: {first})",
                                 "MISS: Why? (not [[salt]]; first: none)"])
        self.assertEqual(count, problems)

    def test_a_long_page_counts_by_its_best_section(self):
        v = Vault(self)
        v.write("wiki/topics/tides.md", page(["raw/tides.md"], "The moon moves them. [[salt]]\n"))
        self.rivals(v, "# All\nmoon moon\n\n## Two\nmove move\n\n### Three\ntides tides tides\n")
        self.assertEqual(self.asked(v, f"{self.ASK} | tides\n")[0], ["questions: 1, gaps: 0, misses: 0"])
        v.write("wiki/topics/tides.md", page(["raw/tides.md"], "Water. [[salt]]\n"))
        v.write("wiki/topics/salt.md", page(["raw/salt.md"], "# Salt\n[[tides]]\n\n## Entry\nThe moon and the tide move.\n"))
        self.assertEqual(self.asked(v, f"{self.ASK} | salt\n")[0], ["questions: 1, gaps: 0, misses: 0"])

    def test_a_comment_in_a_code_block_opens_no_section(self):
        v = Vault(self)
        self.rivals(v, "The moon pulls the tide.\n")
        body = "[[salt]]\n```\nmoon\n# note\nmove\n```\n"
        v.write("wiki/topics/tides.md", page(["raw/tides.md"], body))
        self.assertEqual(self.asked(v, f"{self.ASK} | tides\n")[0], ["questions: 1, gaps: 0, misses: 0"])

    def test_a_private_value_in_a_question_is_named_never_printed(self):
        v = Vault(self)
        email = "jordan.reed" + "@" + "mailhost.example"
        v.write("tools/questions.txt", f"What is brine?\nWho is {email}?\n")
        out, count = v.lint()
        self.assertNotIn(email, out)
        self.assertIn("GAP: (value not shown) (no page named)", out)
        self.assertIn("PROBLEM EMAIL: tools/questions.txt:2 (value not shown)", out)
        self.assertEqual(count, 1)


class Privacy(unittest.TestCase):
    def test_email_path_and_secret_named_never_printed(self):
        v = Vault(self)
        email = "jordan.reed" + "@" + "mailhost.example"
        path = os.sep.join(["C:", "Users", "jreed", "notes.txt"])
        secret = "gh" + "p_" + "Q7" * 18
        v.write("raw/clips/leak.md", f"line one\ncontact {email}\nfile {path}\ntoken {secret}\n")
        out, count = v.lint()
        self.assertIn("PROBLEM EMAIL: raw/clips/leak.md:2 (value not shown)", out)
        self.assertIn("PROBLEM USER-PATH: raw/clips/leak.md:3 (value not shown)", out)
        self.assertIn("PROBLEM SECRET: raw/clips/leak.md:4 (value not shown; rotate it first", out)
        for value in (email, "jreed", secret):
            self.assertNotIn(value, out)
        self.assertEqual(count, 3)

    def test_noreply_and_placeholder_paths_pass(self):
        v = Vault(self)
        noreply = "12345+bot" + "@" + "users.noreply.github.com"
        placeholders = "/" + "Users/<you>/vault\n" + "/" + "home/user/vault\n~/vault\n"  # split: no path literal
        v.write("raw/clips/ok.md", f"{noreply}\n{placeholders}")
        out, count = v.lint()
        self.assertEqual(count, 0, out)

    def test_privacy_signal_threshold(self):
        v = Vault(self)
        recent = [(TODAY - datetime.timedelta(days=d)).isoformat() for d in (1, 10, 29)]
        old = (TODAY - datetime.timedelta(days=45)).isoformat()
        v.write("wiki/privacy-signals.md", "".join(f"{d} health\n" for d in recent[:2]) + f"{old} address\n")
        out, _ = v.lint()
        self.assertIn("privacy signals, last 30 days: 2", out)
        self.assertNotIn("ADVICE: ", out)
        v.write("wiki/privacy-signals.md", "".join(f"{d} contact\n" for d in recent))
        out, _ = v.lint()
        self.assertIn("ADVICE: 3 privacy signals in 30 days", out)
        self.assertIn("moving never erases git history", out)


@unittest.skipUnless(shutil.which("git"), "git not installed")
class RawChanges(unittest.TestCase):
    def git(self, root, *args):
        env = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@users.noreply.github.com",
                   GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@users.noreply.github.com")
        no_window = {"creationflags": subprocess.CREATE_NO_WINDOW} if os.name == "nt" else {}
        subprocess.run(["git", "-c", "commit.gpgsign=false", *args], cwd=root, env=env, check=True,
                       capture_output=True, stdin=subprocess.DEVNULL, **no_window)

    def test_changed_raw_flagged_notes_and_ok_list_exempt(self):
        v = Vault(self)
        v.write("raw/notes/mine.md", "draft\n")
        self.git(v.root, "init", "-q")
        self.git(v.root, "add", "-A")
        self.git(v.root, "commit", "-q", "-m", "init")
        v.write("raw/tides.md", "Tides follow the moon and the sun.\n")
        v.write("raw/notes/mine.md", "edited\n")
        (v.root / "raw/salt.md").unlink()
        v.write("raw-removed-ok.txt", "raw/salt.md\n")
        out, _ = v.lint(use_git=True)
        self.assertIn("PROBLEM RAW-CHANGED: raw/tides.md", out)
        self.assertNotIn("RAW-CHANGED: raw/notes/mine.md", out)
        self.assertNotIn("RAW-CHANGED: raw/salt.md", out)

    def test_no_git_tree_is_not_run_not_pass(self):
        v = Vault(self)
        with unittest.mock.patch.dict(os.environ, {"GIT_CEILING_DIRECTORIES": str(v.root.parent)}):
            out, _ = v.lint(use_git=True)
        self.assertIn("NOT-RUN: raw change check", out)


class Cli(unittest.TestCase):
    def run_main(self, *args):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = vault_lint.main(list(args))
        return code, buf.getvalue()

    def test_exit_codes(self):
        v = Vault(self)
        self.assertEqual(self.run_main(str(v.root), "--no-git", "--today", "2026-11-09")[0], 0)
        v.write("wiki/topics/tides.md", page([], "[[salt]]\n"))
        self.assertEqual(self.run_main(str(v.root), "--no-git")[0], 1)
        code, out = self.run_main(str(v.root / "raw"))
        self.assertEqual(code, 2)
        self.assertIn("no wiki/ folder", out)
        self.assertEqual(self.run_main(str(v.root), "--today", "soon")[0], 2)

    def test_lint_writes_nothing(self):
        v = Vault(self)
        before = sorted((p.as_posix(), p.stat().st_mtime_ns) for p in v.root.rglob("*"))
        self.run_main(str(v.root), "--no-git")
        after = sorted((p.as_posix(), p.stat().st_mtime_ns) for p in v.root.rglob("*"))
        self.assertEqual(before, after)


if __name__ == "__main__":
    unittest.main()
