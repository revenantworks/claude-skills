"""This member ships in a public repo, so no shipped file names an account (repo rule "no machine
or account name"). The one account handle a review found here is counted over the whole member
tree; the test joins it from parts, so this file never holds it in one piece."""
import unittest
from pathlib import Path

MEMBER = Path(__file__).resolve().parent.parent
HANDLE = "Mick" + "Mac" + "PW"


def holders(root: Path = MEMBER) -> dict:
    """Relative path -> count of the handle (any case) for every file under the member."""
    found = {}
    needle = HANDLE.lower()
    for p in sorted(root.rglob("*")):
        if not p.is_file() or "__pycache__" in p.parts:
            continue
        try:
            text = p.read_text(encoding="utf-8", errors="replace").lower()
        except OSError:
            continue
        n = text.count(needle)
        if n:
            found[p.relative_to(root).as_posix()] = n
    return found


class NoAccountName(unittest.TestCase):
    def test_no_file_in_the_member_names_the_account(self):
        found = holders()
        self.assertEqual(sum(found.values()), 0, sorted(found))

    def test_this_file_does_not_hold_the_handle_whole(self):
        own = Path(__file__).read_text(encoding="utf-8").lower()
        self.assertEqual(own.count(HANDLE.lower()), 0)


if __name__ == "__main__":
    unittest.main()
