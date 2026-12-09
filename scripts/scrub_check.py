#!/usr/bin/env python3
"""Check files for private terms and personal details before they leave your machine.

    python3 scripts/scrub_check.py [--terms FILE ...] [--allow-email ADDR ...] [--no-builtin]
                                   [--squash] [--allow-binary] [--json] PATH [PATH ...]

PATH may be a file or a folder (searched recursively, hidden files included: everything in a
packet is sent). Each file is checked three ways:
  as-is    line by line, so hits come with line numbers;
  joined   with every line break removed, which catches a path or a name split across two lines;
  squash   (with --squash) with all whitespace removed, which also catches words split by indentation.

What counts as a hit:
  terms     every line of every --terms file (case-insensitive substrings; `#` starts a comment).
            Keep term files outside the packet and never send them: the list says what you protect.
            SCRUB_TERMS may name more term files, separated by `:`.
  built-in  (unless --no-builtin) home folders (/Users/NAME, /home/NAME, C:\\Users\\NAME), ~/ and
            $HOME paths, mounted volumes and temporary folders (/Volumes/, /private/, /var/folders/,
            /mnt/, /media/), file:// URLs, email addresses, @-mentions of accounts in text files
            (not in .lean files, where @ is syntax), and common secret formats (private keys,
            GitHub, OpenAI-style, AWS and Slack tokens).
Files that are not UTF-8 text cannot be checked and count as hits unless --allow-binary is given.

Exit status: 0 when nothing is found, 1 when anything is, 2 on a usage error.
"""
import argparse
import json
import os
import re
import sys

PLACEHOLDER_EMAIL = re.compile(r"@(?:[a-z0-9-]+\.)*(?:example\.(?:com|org|net)|example|test|invalid|localhost)$", re.I)

BUILTIN = [
    ("home-path", re.compile(r"/(?:Users|home)/[A-Za-z0-9._-]+")),
    ("home-path", re.compile(r"[A-Za-z]:\\+Users\\+[A-Za-z0-9._ -]+", re.I)),
    ("home-path", re.compile(r"(?<![\w/~])~/[A-Za-z0-9._-]")),
    ("home-path", re.compile(r"\$\{?HOME\}?|(?<![A-Za-z0-9_])HOME/")),
    ("system-path", re.compile(r"/(?:Volumes|private|mnt|media)/[A-Za-z0-9._-]+|/var/folders/")),
    ("file-url", re.compile(r"file://", re.I)),
    ("email", re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}\b")),
    ("secret", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("secret", re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{30,}\b|\bgithub_pat_[A-Za-z0-9_]{30,}")),
    ("secret", re.compile(r"\bsk-[A-Za-z0-9_-]{20,}")),
    ("secret", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("secret", re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{10,}")),
]
# A GitHub-style mention: @name at the start of a word, not an email and not Lean's @[...] or @Name.
MENTION = ("mention", re.compile(r"(?<![\w.@/`])@[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})\b(?![.(\[])"))


def read_terms(paths):
    terms = []
    for p in paths:
        with open(p, encoding="utf-8") as f:
            for line in f:
                t = line.strip()
                if t and not t.startswith("#"):
                    terms.append(t.lower())
    return sorted(set(terms), key=lambda t: (-len(t), t))


def files_under(paths):
    for p in paths:
        if os.path.isdir(p):
            for root, dirs, files in os.walk(p):
                dirs.sort()
                for name in sorted(files):
                    yield os.path.join(root, name)
        elif os.path.isfile(p):
            yield p
        else:
            raise FileNotFoundError(p)


def rules_for(path, builtin):
    if not builtin:
        return []
    rules = list(BUILTIN)
    if not path.endswith(".lean"):
        rules.append(MENTION)
    return rules


def find(text, terms, rules, allow_email):
    """Return (rule, matched text, start offset) for every hit in text."""
    hits = []
    low = text.lower()
    for t in terms:
        start = 0
        while True:
            i = low.find(t, start)
            if i < 0:
                break
            hits.append(("term", text[i:i + len(t)], i))
            start = i + 1
    for name, rx in rules:
        for m in rx.finditer(text):
            s = m.group(0)
            if name == "email" and (PLACEHOLDER_EMAIL.search(s) or s.lower() in allow_email):
                continue
            hits.append((name, s, m.start()))
    return hits


def check_file(path, terms, builtin, allow_email, squash, allow_binary):
    try:
        with open(path, "rb") as f:
            raw = f.read()
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        if allow_binary:
            return [], True
        return [{"file": path, "mode": "-", "line": None, "rule": "binary", "match": "",
                 "context": "not UTF-8 text: cannot be checked"}], False
    rules = rules_for(path, builtin)
    found, seen = [], set()
    lines = text.split("\n")
    for n, line in enumerate(lines, 1):
        for rule, s, i in find(line, terms, rules, allow_email):
            found.append({"file": path, "mode": "as-is", "line": n, "rule": rule, "match": s,
                          "context": line.strip()[:160]})
            seen.add((rule, s.lower()))
    variants = [("joined", text.replace("\r", "").replace("\n", ""))]
    if squash:
        variants.append(("squash", re.sub(r"\s+", "", text)))
    for mode, joined in variants:
        for rule, s, i in find(joined, terms, rules, allow_email):
            if (rule, s.lower()) in seen:
                continue
            seen.add((rule, s.lower()))
            found.append({"file": path, "mode": mode, "line": None, "rule": rule, "match": s,
                          "context": joined[max(0, i - 50): i + len(s) + 50]})
    return found, True


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("paths", nargs="+", metavar="PATH")
    ap.add_argument("--terms", action="append", default=[], metavar="FILE", help="file of private terms (repeatable)")
    ap.add_argument("--allow-email", action="append", default=[], metavar="ADDR", help="an address that may appear")
    ap.add_argument("--no-builtin", action="store_true", help="check only the terms")
    ap.add_argument("--squash", action="store_true", help="also check with all whitespace removed")
    ap.add_argument("--allow-binary", action="store_true", help="skip files that are not UTF-8 text")
    ap.add_argument("--json", action="store_true", help="print the result as JSON")
    a = ap.parse_args()

    term_files = list(a.terms) + [p for p in os.environ.get("SCRUB_TERMS", "").split(":") if p]
    try:
        terms = read_terms(term_files)
        files = list(files_under(a.paths))
    except FileNotFoundError as e:
        print(f"scrub_check: no such file or folder: {e}", file=sys.stderr)
        return 2
    allow_email = {e.lower() for e in a.allow_email}

    hits, checked = [], 0
    for path in files:
        found, ok = check_file(path, terms, not a.no_builtin, allow_email, a.squash, a.allow_binary)
        hits += found
        checked += ok

    if a.json:
        print(json.dumps({"files": len(files), "checked": checked, "terms": len(terms),
                          "hits": hits, "ok": not hits}, indent=2, ensure_ascii=False))
    else:
        for h in hits:
            where = f"{h['file']}:{h['line']}" if h["line"] else f"{h['file']} ({h['mode']})"
            print(f"HIT {where} [{h['rule']}] {h['match']!r}: {h['context']}")
        modes = "as-is, joined" + (", squash" if a.squash else "")
        print(f"{len(hits)} hit(s) in {len(files)} file(s) ({modes}; {len(terms)} private term(s)"
              f"{'' if not a.no_builtin else ', built-in checks off'}).")
        if not term_files:
            print("note: no --terms file was given, so only the built-in checks ran.")
    return 1 if hits else 0


if __name__ == "__main__":
    sys.exit(main())
