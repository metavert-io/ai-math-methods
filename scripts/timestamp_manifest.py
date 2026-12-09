#!/usr/bin/env python3
"""Build (or check) a manifest of SHA-256 hashes for a priority commitment.

    python3 scripts/timestamp_manifest.py --out DIR [--base DIR] [--since YYYY-MM-DD]
                                          [--ext md,lean,py,...] [--max-bytes N] [--exclude NAME ...]
                                          [--include-hidden] [--archive] ROOT [ROOT ...]
    python3 scripts/timestamp_manifest.py --check DIR [--archive]

Build: every file under the ROOTs that passes the filters is read once; its SHA-256 goes into
DIR/MANIFEST.sha256 (the `shasum -a 256` format, sorted by path, paths relative to --base, by
default the current folder), and DIR/files.txt lists the paths. The root of the commitment is the
SHA-256 of MANIFEST.sha256 itself; it is printed and saved with the time and counts in DIR/ROOT.txt.
With --archive the same bytes are also written to DIR/archive.tar, and its hash to
DIR/archive.tar.sha256: keep that archive, because working copies change and a later claim must
show the exact bytes.

Folders named .git, .lake, node_modules, __pycache__ and .venv are skipped, and hidden files and
folders unless --include-hidden; --exclude adds more folder or file names. Every ROOT must exist:
a missing one stops the build before anything is written.

Only the root (one hash) needs to leave your machine: timestamp it with scripts/timestamp.sh stamp DIR.
The manifest lists your paths, so keep it private until you need it.

Check: recompute the root from MANIFEST.sha256 and compare it with ROOT.txt; with --archive, also
check that every file in archive.tar has the hash the manifest gives it.

Exit status: 0 on success, 1 when a check fails, 2 on a usage error.
"""
import argparse
import datetime
import hashlib
import os
import sys
import tarfile

SKIP_DIRS = {".git", ".lake", "node_modules", "__pycache__", ".venv"}


def utc_now():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def read_text(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


class HashingReader:
    """A file wrapper that hashes and counts every byte read through it."""

    def __init__(self, f):
        self.f, self.hash, self.count = f, hashlib.sha256(), 0

    def read(self, size=-1):
        data = self.f.read(size)
        self.hash.update(data)
        self.count += len(data)
        return data


def walk(roots, base, exclude, include_hidden):
    seen = set()
    for root in roots:
        if os.path.isfile(root):
            candidates = [root]
        else:
            candidates = []
            for d, dirs, files in os.walk(root):
                dirs[:] = sorted(x for x in dirs if x not in SKIP_DIRS and x not in exclude
                                 and (include_hidden or not x.startswith(".")))
                for name in sorted(files):
                    if name in exclude or (not include_hidden and name.startswith(".")):
                        continue
                    candidates.append(os.path.join(d, name))
        for p in candidates:
            if os.path.islink(p) or not os.path.isfile(p):
                continue
            rel = os.path.relpath(os.path.abspath(p), base)
            if rel.startswith(".."):
                raise ValueError(f"{p} is outside --base {base}")
            if rel not in seen:
                seen.add(rel)
                yield rel, p


def build(a):
    out = os.path.abspath(a.out)
    if os.path.exists(os.path.join(out, "MANIFEST.sha256")):
        print(f"{a.out} already holds a manifest; use a new folder", file=sys.stderr)
        return 2
    # A ROOT that does not exist (a typo, a folder not made yet) would otherwise drop out of the
    # commitment without a word: refuse before anything is written.
    missing = [r for r in a.roots if not os.path.exists(r)]
    if missing:
        print(f"no such file or folder: {', '.join(missing)}; nothing written", file=sys.stderr)
        return 2
    os.makedirs(out, exist_ok=True)
    base = os.path.abspath(a.base or os.getcwd())
    exts = {e.strip().lstrip(".").lower() for e in a.ext.split(",")} if a.ext else None
    since = None
    if a.since:
        since = datetime.datetime.strptime(a.since, "%Y-%m-%d").timestamp()
    rows, total = [], 0
    tar = tarfile.open(os.path.join(out, "archive.tar"), "w", format=tarfile.PAX_FORMAT) if a.archive else None
    try:
        for rel, p in sorted(walk(a.roots, base, set(a.exclude), a.include_hidden)):
            if os.path.abspath(p).startswith(out + os.sep):
                continue
            if exts is not None and os.path.splitext(p)[1].lstrip(".").lower() not in exts:
                continue
            st = os.stat(p)
            if a.max_bytes is not None and st.st_size > a.max_bytes:
                continue
            if since is not None and st.st_mtime < since:
                continue
            if "\n" in rel or "\\" in rel:
                raise ValueError(f"unsupported character in path: {rel!r}")
            with open(p, "rb") as f:
                reader = HashingReader(f)
                if tar is not None:
                    # The archive gets exactly the bytes that are hashed, read once.
                    info = tarfile.TarInfo(rel)
                    info.size = st.st_size
                    info.mtime = int(st.st_mtime)
                    info.mode = 0o644
                    tar.addfile(info, reader)
                else:
                    while reader.read(1 << 20):
                        pass
            if tar is not None and reader.count != st.st_size:
                raise ValueError(f"{p} changed while it was read")
            rows.append((rel, reader.hash.hexdigest()))
            total += reader.count
    finally:
        if tar is not None:
            tar.close()
    if not rows:
        print("no file matched; nothing written", file=sys.stderr)
        return 2
    manifest = "".join(f"{d}  {rel}\n" for rel, d in rows).encode("utf-8")
    with open(os.path.join(out, "MANIFEST.sha256"), "wb") as f:
        f.write(manifest)
    with open(os.path.join(out, "files.txt"), "w", encoding="utf-8") as f:
        f.write("".join(rel + "\n" for rel, _ in rows))
    root = hashlib.sha256(manifest).hexdigest()
    made = utc_now()
    lines = [f"root {root}", f"created_utc {made}", f"files {len(rows)}", f"bytes {total}"]
    if tar is not None:
        tar_digest = sha256_file(os.path.join(out, "archive.tar"))
        with open(os.path.join(out, "archive.tar.sha256"), "w") as f:
            f.write(f"{tar_digest}  archive.tar\n")
        lines.append(f"archive_sha256 {tar_digest}")
    with open(os.path.join(out, "ROOT.txt"), "w") as f:
        f.write("\n".join(lines) + "\n")
    print(f"{len(rows)} files, {total} bytes")
    print(f"root (SHA-256 of MANIFEST.sha256): {root}")
    print(f"next: scripts/timestamp.sh stamp {a.out}")
    return 0


def check(a):
    d = a.check
    try:
        with open(os.path.join(d, "MANIFEST.sha256"), "rb") as f:
            manifest = f.read()
        saved = dict(l.split(" ", 1) for l in read_text(os.path.join(d, "ROOT.txt")).splitlines() if " " in l)
    except OSError as e:
        print(f"FAIL: {e}", file=sys.stderr)
        return 1
    root = hashlib.sha256(manifest).hexdigest()
    ok = root == saved.get("root")
    print(f"{'ok  ' if ok else 'FAIL'} root {root} {'matches' if ok else 'differs from'} ROOT.txt")
    if a.archive:
        want = {}
        for line in manifest.decode("utf-8").splitlines():
            digest, rel = line.split("  ", 1)
            want[rel] = digest
        tar_path = os.path.join(d, "archive.tar")
        try:
            recorded = read_text(os.path.join(d, "archive.tar.sha256")).split()[0]
            actual = sha256_file(tar_path)
        except (OSError, IndexError) as e:
            print(f"FAIL archive: {e} (was the manifest built with --archive?)")
            return 1
        if actual != recorded:
            print(f"FAIL archive.tar hash {actual} differs from archive.tar.sha256")
            ok = False
        seen = set()
        with tarfile.open(tar_path) as tar:
            for m in tar.getmembers():
                if not m.isfile():
                    continue
                data = tar.extractfile(m).read()
                digest = hashlib.sha256(data).hexdigest()
                seen.add(m.name)
                if want.get(m.name) != digest:
                    print(f"FAIL {m.name}: archived bytes do not match the manifest")
                    ok = False
        for rel in sorted(set(want) - seen):
            print(f"FAIL {rel}: in the manifest but not in archive.tar")
            ok = False
        if ok:
            print(f"ok   archive.tar: all {len(want)} files match the manifest")
    return 0 if ok else 1


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("roots", nargs="*", metavar="ROOT")
    ap.add_argument("--out")
    ap.add_argument("--check", metavar="DIR")
    ap.add_argument("--base")
    ap.add_argument("--since")
    ap.add_argument("--ext")
    ap.add_argument("--max-bytes", type=int)
    ap.add_argument("--exclude", action="append", default=[])
    ap.add_argument("--include-hidden", action="store_true")
    ap.add_argument("--archive", action="store_true")
    a = ap.parse_args()
    if a.check:
        return check(a)
    if not a.out or not a.roots:
        ap.error("give --out DIR and at least one ROOT (or --check DIR)")
    try:
        return build(a)
    except (ValueError, OSError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
