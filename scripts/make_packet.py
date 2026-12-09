#!/usr/bin/env python3
"""Build a review packet: a fresh folder holding only the files a reviewer should see, scrubbed.

    python3 scripts/make_packet.py --out DIR [--prompt FILE] [--terms FILE ...] [--record FILE]
                                   [--allow-email ADDR ...] [--squash] SRC[=NAME] [SRC[=NAME] ...]

Each SRC file is copied into DIR, as NAME when given (`notes/draft-3.md=NOTE.md`). DIR must not exist.
Folders, links and duplicate names are refused: list every file you mean to send.

The packet holds no record of where its files came from. That record (source paths, sizes, SHA-256
of every file and of the prompt, the time from the system clock and the scrub result) is written
next to the packet, as DIR.record.json unless --record says otherwise, and never inside it.

The packet files and the prompt (which is sent too, usually on stdin) are then checked with
scrub_check.py. The packet is ready only if that check finds nothing; the record says READY or
NOT READY, and the exit status is 0 or 1. Files are made read-only.
"""
import argparse
import datetime
import hashlib
import json
import os
import shutil
import stat
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def utc_now():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("sources", nargs="+", metavar="SRC[=NAME]")
    ap.add_argument("--out", required=True, help="packet folder to create")
    ap.add_argument("--prompt", help="the prompt that will be sent with the packet (scrubbed, not copied)")
    ap.add_argument("--terms", action="append", default=[], metavar="FILE", help="private terms (repeatable)")
    ap.add_argument("--allow-email", action="append", default=[], metavar="ADDR")
    ap.add_argument("--squash", action="store_true", help="also scrub with all whitespace removed")
    ap.add_argument("--record", help="where to write the record (default: OUT.record.json)")
    a = ap.parse_args()

    out = os.path.abspath(a.out)
    record_path = os.path.abspath(a.record or out.rstrip(os.sep) + ".record.json")
    if os.path.commonpath([out, record_path]) == out:
        ap.error("the record must be written outside the packet")
    if os.path.exists(out):
        ap.error(f"{a.out} exists: a packet is always built in a new folder")

    plan, names = [], set()
    for item in a.sources:
        src, _, name = item.partition("=")
        name = name or os.path.basename(src)
        if os.path.islink(src) or not os.path.isfile(src):
            ap.error(f"not a regular file: {src}")
        # Every part of the name must be a plain, visible name: no hidden parts, `.`, `..` or empty parts.
        if name in names or os.path.isabs(name) or any(not p or p.startswith(".") for p in name.split("/")):
            ap.error(f"bad or duplicate name in the packet: {name}")
        names.add(name)
        plan.append((src, name))
    if a.prompt and not os.path.isfile(a.prompt):
        ap.error(f"no such prompt: {a.prompt}")
    # Check the term files now: a missing one found by the scrub would leave a half-built packet behind.
    for t in a.terms + [p for p in os.environ.get("SCRUB_TERMS", "").split(":") if p]:
        if not os.path.isfile(t):
            ap.error(f"no such term file: {t}")

    os.makedirs(out)
    files = []
    for src, name in plan:
        dest = os.path.join(out, name)
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        shutil.copyfile(src, dest)
        os.chmod(dest, stat.S_IRUSR | stat.S_IRGRP | stat.S_IROTH)
        files.append({"name": name, "source": os.path.abspath(src), "bytes": os.path.getsize(dest),
                      "sha256": sha256(dest)})

    scrub = [sys.executable, "-I", os.path.join(HERE, "scrub_check.py"), "--json"]
    for t in a.terms:
        scrub += ["--terms", t]
    for e in a.allow_email:
        scrub += ["--allow-email", e]
    if a.squash:
        scrub.append("--squash")
    targets = [out] + ([a.prompt] if a.prompt else [])
    run = subprocess.run(scrub + targets, capture_output=True, text=True)
    try:
        result = json.loads(run.stdout)
    except ValueError:
        print(run.stdout + run.stderr, file=sys.stderr)
        return 2

    ready = run.returncode == 0 and bool(a.terms or os.environ.get("SCRUB_TERMS"))
    record = {
        "packet": out,
        "created_utc": utc_now(),
        "files": files,
        "prompt": None if not a.prompt else {"source": os.path.abspath(a.prompt), "sha256": sha256(a.prompt)},
        "scrub": {"hits": result["hits"], "terms": result["terms"], "squash": a.squash,
                  "files_checked": result["checked"]},
        "status": "READY" if ready else "NOT READY",
    }
    tmp = record_path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(record, f, indent=2, ensure_ascii=False)
        f.write("\n")
    os.replace(tmp, record_path)

    for f in files:
        print(f"{f['sha256'][:12]}  {f['bytes']:>9}  {f['name']}")
    for h in result["hits"]:
        where = f"{os.path.relpath(h['file'], out)}:{h['line']}" if h["line"] else f"{h['file']} ({h['mode']})"
        print(f"HIT {where} [{h['rule']}] {h['match']!r}")
    if not (a.terms or os.environ.get("SCRUB_TERMS")):
        print("NOT READY: no --terms file was given, so your private terms were not checked.")
    print(f"{record['status']}: {len(files)} file(s) in {a.out}; record: {record_path}")
    return 0 if ready else 1


if __name__ == "__main__":
    sys.exit(main())
