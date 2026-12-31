#!/usr/bin/env python3
"""brandscribe tokens_check — optional, standard library only, run (not read).

Four jobs, all offline, all read-only on their inputs:

  contrast FG BG        WCAG 2.x contrast ratio of two hex colours; a see-through colour is refused,
                        because its ratio depends on what lies under it: mix it first
  check tokens.json     list-shape, name, duplicate, value, alias, usage, theme, text
                        style and family checks for a Claude Design System tokens
                        file; exit 1 on findings, a NOTE line alone exits 0
  folder DIR            the same checks on the folder's tokens.json, and beside them: README.md
                        and the cover exist, the index has its marker and change record,
                        and its pictures and the picture files agree; exit codes as for check
  convert dtcg.json     turn a W3C DTCG (name-to-value map) file into the list shape,
                        printed to stdout; nothing is written

Example
  python scripts/tokens_check.py contrast "#1a1a1a" "#ffffff"
  python scripts/tokens_check.py check project/tokens.json

Exit codes: 0 fine, 1 findings, 2 a call this script cannot answer (one line on stderr says why).
The skill never requires this script. Without Python, the AI tool's own code runner computes the
same figures, or they are reported as unmeasured on this surface.
"""
import json
import math
import os
import re
import sys

NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,63}$")
HEX_RE = re.compile(r"^#(?:[0-9a-fA-F]{3,4}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})$")
FUNC_RE = re.compile(r"^(?:rgba?|hsla?|oklch|oklab|lab|lch|hwb)\(([^()]*)\)$", re.IGNORECASE)
ALIAS_RE = re.compile(r"^\{([^{}]+)\}$")
SIZE_RE = re.compile(r"^(?:0|(?:\d+\.?\d*|\.\d+)(?:px|rem|em|%))$")
MAX_THEMES = 8  # the page shows and compiles this many
COVER = "components/Cover/preview.html"
INDEX = "design-system.json"
PICTURES = (".svg", ".png", ".jpg", ".jpeg", ".webp", ".gif", ".avif", ".ico")
LOOKED_AT = "list shape, names, usage notes, aliases, colour values, themes, text styles, families"


def _hex_to_rgb(value):
    if not isinstance(value, str) or not HEX_RE.match(value):
        raise ValueError("not a hex colour: %r" % (value,))
    h = value[1:]
    if len(h) in (3, 4):
        h = "".join(c * 2 for c in h)
    if h[6:].lower() not in ("", "ff"):
        raise ValueError("see-through colour %s has no ratio of its own; mix it with its ground first" % value)
    return tuple(int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))


def _luminance(rgb):
    def chan(c):
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (chan(c) for c in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast_ratio(fg, bg):
    """WCAG 2.x contrast ratio between two hex colours (order-free)."""
    a = _luminance(_hex_to_rgb(fg))
    b = _luminance(_hex_to_rgb(bg))
    hi, lo = max(a, b), min(a, b)
    return (hi + 0.05) / (lo + 0.05)


def _colour_value_ok(v):
    if isinstance(v, str):
        if HEX_RE.match(v) or ALIAS_RE.match(v):
            return True
        return bool(FUNC_RE.match(v.strip()))
    return False


def _is_object_value(v):
    """True for a value the page cannot read: a list, a {value, unit} object, or a nested one.

    A flat map such as {"light": ..., "dark": ...} is a legal per-theme value.
    """
    if isinstance(v, dict):
        return ("value" in v and "unit" in v) or any(isinstance(x, (dict, list)) for x in v.values())
    return isinstance(v, list)


def _values_of(token):
    v = token.get("value")
    if isinstance(v, dict):
        return list(v.values())
    return [v]


def _themes(doc):
    """The value of color.themes, or None when the file has none."""
    color = doc.get("color")
    return color.get("themes") if isinstance(color, dict) else None


def _check_themes(doc):
    """Each theme is {id, name}, and each theme key in a colour or shadow value is one of the ids."""
    findings, themes, ids = [], _themes(doc), set()
    if themes is not None and (not isinstance(themes, list) or not themes):
        return ["THEME color.themes: not a filled list of {\"id\", \"name\"} objects"]
    for t in themes or []:
        tid, label = (t.get("id"), t.get("name")) if isinstance(t, dict) else (t, None)
        if isinstance(tid, str):
            ids.add(tid.lower())  # a broken entry is one finding, not one more per value that uses it
        if not (isinstance(tid, str) and NAME_RE.match(tid) and isinstance(label, str) and label.strip()):
            findings.append("THEME color.themes: %r is not an object with an id and a name" % (t,))
    for fam in ("color", "shadow"):
        body = doc.get(fam)
        tokens = body.get("tokens") if isinstance(body, dict) else None
        used = {}
        for t in tokens if isinstance(tokens, list) else []:
            value = t.get("value") if isinstance(t, dict) else None
            if isinstance(value, dict) and not _is_object_value(value):
                for key in value:
                    used[key] = used.get(key, 0) + 1
        for key, count in used.items():
            if key.lower() not in ids:
                findings.append("THEME %s: %r, used in %d value(s), is no id in color.themes" % (fam, key, count))
    return findings


def _check_type(doc):
    """type.groups[] holds lists of {name, fontSize} styles, and each family is in type.families."""
    if "type" not in doc:
        return []
    body = doc["type"]
    if not isinstance(body, dict):
        return ["TYPE type: not an object with families and groups"]
    findings = []
    families, groups = body.get("families", {}), body.get("groups", [])
    if not isinstance(families, dict):
        findings.append("TYPE type.families: not a map of family name to font stack")
        families = {}
    if not isinstance(groups, list):
        return findings + ["TYPE type.groups: not a list"]
    known = {k.lower() for k in families}

    def exists(family):
        return isinstance(family, str) and family.lower() in known

    for g in groups:
        if not isinstance(g, dict):
            findings.append("TYPE type.groups: %r is not an object" % (g,))
            continue
        where = "TYPE group %r" % (g.get("name"),)
        styles = g.get("styles")
        if not isinstance(styles, list):
            findings.append("%s: styles is not a list, so the page shows no text style" % where)
            styles = []
        # A style may name its own family, so a group without one is fine when every style does.
        own = bool(styles) and all(isinstance(st, dict) and "family" in st for st in styles)
        if not exists(g.get("family")) and ("family" in g or not own):
            findings.append("%s: family %r is not in type.families" % (where, g.get("family")))
        for st in styles:
            if not isinstance(st, dict):
                findings.append("%s: style %r is not an object" % (where, st))
                continue
            name, size = st.get("name"), st.get("fontSize")
            if not isinstance(name, str) or not NAME_RE.match(name):
                findings.append("%s: a style has the name %r, which breaks the name grammar" % (where, name))
            number = isinstance(size, (int, float)) and not isinstance(size, bool)
            if not number and not (isinstance(size, str) and SIZE_RE.match(size)):
                findings.append("%s: style %r has fontSize %r; the page needs px, rem, em, %% or a number"
                                % (where, name, size))
            if "family" in st and not exists(st["family"]):
                findings.append("%s: style %r has family %r, not in type.families" % (where, name, st["family"]))
    return findings


def token_notes(doc):
    """Things to know that are not findings."""
    themes, notes = _themes(doc), []
    if isinstance(doc.get("color"), dict) and themes is None:
        notes.append("NOTE color: no themes; the page's format lists at least one {id, name}")
    if isinstance(themes, list) and len(themes) > MAX_THEMES:
        notes.append("NOTE color.themes: %d themes; the page shows and compiles %d, the rest only stay in the file"
                     % (len(themes), MAX_THEMES))
    return notes


def check_tokens(doc):
    """Return a list of findings (strings) for a Design System tokens document."""
    findings = []
    seen = {}
    if "motion" in doc:
        findings.append("FAMILY motion: the claude.ai Design System page does not read it (fine in a file for "
                        "another tool)")
    for fam in ("color", "spacing", "radius", "shadow"):
        if fam in doc and not isinstance(doc[fam], dict):
            findings.append("SHAPE %s: not a {\"tokens\": [...]} object" % fam)
    findings += _check_themes(doc) + _check_type(doc)
    families = [k for k, v in doc.items() if isinstance(v, dict) and k not in ("type", "meta")]
    for fam in families:
        body = doc[fam]
        tokens = body.get("tokens")
        if not isinstance(tokens, list):
            findings.append("SHAPE %s: not a {\"tokens\": [...]} list (a DTCG map the page cannot read)" % fam)
            continue
        for t in tokens:
            if not isinstance(t, dict):
                findings.append("SHAPE %s: entry is not an object" % fam)
                continue
            name = t.get("name")
            if not isinstance(name, str) or not NAME_RE.match(name):
                findings.append("NAME %s: %r breaks the name grammar" % (fam, name))
            elif name in seen:
                findings.append("DUPLICATE %s: %r already used in %s" % (fam, name, seen[name]))
            else:
                seen[name] = fam
            if not str(t.get("usage", "")).strip():
                findings.append("USAGE %s: %r has no usage note" % (fam, name))
    for fam in families:
        tokens = doc[fam].get("tokens")
        if not isinstance(tokens, list):
            continue
        for t in tokens:
            if not isinstance(t, dict):
                continue
            name = t.get("name")
            if _is_object_value(t.get("value")):
                findings.append("VALUE %s: %r has %r, an object the page cannot read" % (fam, name, t["value"]))
                continue
            for v in _values_of(t):
                m = ALIAS_RE.match(v) if isinstance(v, str) else None
                if m:
                    target = m.group(1)
                    if target == name or target not in seen:
                        findings.append("ALIAS %s: %r points at %r (missing or itself)" % (fam, name, target))
                elif fam == "color" and not _colour_value_ok(v):
                    findings.append("VALUE color: %r has %r, which the page drops" % (name, v))
    return findings


def _value_to_list(value):
    """One DTCG $value as the page reads it: aliases renamed, unit and colour objects as strings."""
    if isinstance(value, dict):
        num, hexa, alpha = value.get("value"), value.get("hex"), value.get("alpha", 1)
        if isinstance(num, (int, float)) and isinstance(value.get("unit"), str):
            return "%s%s" % (num, value["unit"])
        if isinstance(hexa, str) and HEX_RE.match(hexa):
            if len(hexa) == 7 and isinstance(alpha, (int, float)) and 0 <= alpha < 1:
                hexa += "%02x" % round(alpha * 255)
            return hexa
    if isinstance(value, str):
        m = ALIAS_RE.match(value)
        if m:
            parts = m.group(1).split(".")
            return "{%s}" % "-".join(parts[1:] or parts)
    return value


def dtcg_to_list(src):
    """Convert a DTCG nested map into the Design System list shape (one family per top-level group)."""
    out = {}
    for fam, group in src.items():
        if fam.startswith("$") or not isinstance(group, dict):
            continue
        entries = []

        def walk(node, path):
            if isinstance(node, dict) and "$value" in node:
                entries.append({
                    "name": "-".join(path),
                    "value": _value_to_list(node["$value"]),
                    "usage": node.get("$description", ""),
                })
                return
            if isinstance(node, dict):
                for k, v in node.items():
                    if not k.startswith("$"):
                        walk(v, path + [k])

        walk(group, [])
        out[fam] = {"tokens": entries}
    return out


def _load(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def _load_object(path):
    """The JSON object in a file named on the command line; ValueError, one line, for anything else."""
    try:
        doc = _load(path)
    except OSError as err:
        raise ValueError("cannot read %s: %s" % (path, err.strerror or type(err).__name__))
    except (ValueError, RecursionError):
        raise ValueError("%s is not valid JSON" % path)
    if not isinstance(doc, dict):
        raise ValueError("%s holds no JSON object" % path)
    return doc


def _picture_files(*places):
    """[(path below its place, full path)] of every picture file, slashes forward."""
    out = []
    for place in places:
        for d, _, names in os.walk(place):
            for n in sorted(names):
                if n.lower().endswith(PICTURES):
                    full = os.path.join(d, n)
                    out.append((os.path.relpath(full, place).replace(os.sep, "/"), full))
    return out


def _check_index(index, pictures, shown):
    """Findings, notes and a (compared, named) size count for a parsed index and the picture files."""
    findings, notes, compared, total, used = [], [], 0, 0, set()
    where = "INDEX " + shown(INDEX)
    for key, what in (("createdOnFiles", "marker"), ("lastChange", "change record")):
        if not isinstance(index.get(key), dict) or not index[key]:
            findings.append("%s: no %s %s" % (where, key, what))
    groups = index.get("assetGroups", {})
    if not isinstance(groups, dict):
        findings.append("%s: assetGroups is not a map of groups" % where)
        groups = {}
    for gid, group in groups.items():
        files = group.get("files", {}) if isinstance(group, dict) else None
        if not isinstance(files, dict):
            findings.append("%s: assetGroups %r has no map of files" % (where, gid))
            continue
        for name, entry in files.items():
            total += 1
            label = "%s/%s" % (gid, name)
            blob = entry.get("blob") if isinstance(entry, dict) else None
            if not isinstance(blob, str) or not blob.strip():
                findings.append("%s: picture %s has no id (blob)" % (where, label))
                blob = None
            # The store's copy is named by id; before the upload the file sits in its group's folder.
            by_id = [p for p in pictures if blob and os.path.splitext(p[0])[0] == blob]
            by_name = [p for p in pictures if p[0] in (label, name)]
            used.update(full for _, full in by_id + by_name)
            found = by_id or by_name
            if not found:
                if pictures:
                    findings.append("%s: picture %s: no such picture file in the folder" % (where, label))
            elif isinstance(entry, dict):
                compared += 1
                size, real = entry.get("size"), os.path.getsize(found[0][1])
                if isinstance(size, bool) or size != real:
                    findings.append("PICTURE %s: the file's size is %d, the index says %r"
                                    % (shown(found[0][1]), real, size))
    if total and not pictures:
        notes.append("NOTE %s: the folder holds no picture file, so no size was compared" % shown(INDEX))
    for _, full in pictures:
        if full not in used:
            findings.append("PICTURE %s: not in the index" % shown(full))
    return findings, notes, (compared, total)


def check_folder(folder):
    """(findings, notes, looked at) for a design system folder: the one with tokens.json, or its parent."""
    base, sub = folder, os.path.join(folder, "project")
    if os.path.isdir(sub) and not os.path.isfile(os.path.join(folder, "tokens.json")):
        base = sub
    places = [os.path.join(base, "assets")]
    if os.path.basename(os.path.abspath(base)) == "project":
        places.append(os.path.join(base, os.pardir, "assets"))  # a saved copy keeps the store's pictures here

    def shown(path):
        return os.path.relpath(os.path.join(base, path), folder).replace(os.sep, "/")

    def read(name):
        """(document, None), or (None, finding) for a file that is no JSON object."""
        try:
            doc = _load(os.path.join(base, name))
        except (OSError, ValueError, RecursionError) as err:
            return None, "FILE %s: cannot be read as JSON (%s)" % (shown(name), type(err).__name__)
        return (doc, None) if isinstance(doc, dict) else (None, "FILE %s: not a JSON object" % shown(name))

    findings, notes, looked = [], [], []
    if os.path.isfile(os.path.join(base, "tokens.json")):
        doc, broken = read("tokens.json")
        if broken:
            findings.append(broken)
        else:
            findings += check_tokens(doc)
            notes += token_notes(doc)
            looked.append("tokens.json (%s)" % LOOKED_AT)
    else:
        findings.append("FILE %s: missing" % shown("tokens.json"))
    for name in ("README.md", COVER):
        full = os.path.join(base, name)
        if not os.path.isfile(full) or not os.path.getsize(full):
            findings.append("FILE %s: missing or empty" % shown(name))
    looked.append("that README.md and the cover exist")
    if not os.path.exists(os.path.join(base, INDEX)):
        notes.append("NOTE %s: index not written yet; run this again when it is" % shown(INDEX))
        return findings, notes, looked
    index, broken = read(INDEX)
    if broken:
        return findings + [broken], notes, looked
    more, said, count = _check_index(index, _picture_files(*places), shown)
    looked.append("the index (createdOnFiles, lastChange, picture ids, %d of %d picture sizes, files it does not name)"
                  % count)
    return findings + more, notes + said, looked


def run(argv):
    if argv and argv[0] in ("--help", "-h"):
        print(__doc__.strip())
        return 0
    if len(argv) == 3 and argv[0] == "contrast":
        # Cut, not rounded: 4.499 must never print as 4.50 and seem to clear a floor.
        print("%.2f:1" % (math.floor(contrast_ratio(argv[1], argv[2]) * 100 + 1e-9) / 100))
        return 0
    if len(argv) == 2 and argv[0] == "check":
        doc = _load_object(argv[1])
        findings = check_tokens(doc)
        for f in findings:
            print(f)
        for n in token_notes(doc):
            print(n)
        print("%d finding(s). Looked at: %s; nothing else" % (len(findings), LOOKED_AT))
        return 1 if findings else 0
    if len(argv) == 2 and argv[0] == "folder":
        if not os.path.isdir(argv[1]):
            raise ValueError("not a folder: %s" % argv[1])
        findings, notes, looked = check_folder(argv[1])
        for line in findings + notes:
            print(line)
        print("%d finding(s). Looked at: %s; nothing else" % (len(findings), "; ".join(looked)))
        return 1 if findings else 0
    if len(argv) == 2 and argv[0] == "convert":
        print(json.dumps(dtcg_to_list(_load_object(argv[1])), indent=2))
        return 0
    raise ValueError("use contrast FG BG, check FILE, folder DIR or convert FILE; --help shows an example")


def main(argv):
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    try:
        return run(argv)
    except ValueError as err:
        sys.stderr.write("tokens_check: %s\n" % err)
        return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
