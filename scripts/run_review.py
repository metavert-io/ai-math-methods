#!/usr/bin/env python3
"""Run one reviewer on a packet and keep a record that ties its verdict to the exact files it saw.

    python3 scripts/run_review.py --packet DIR --prompt FILE --out DIR --verdicts V1,V2,...
                                  [--verdict-line first|last] [--reply-file NAME] [--timeout S]
                                  [--name NAME] -- COMMAND [ARG ...]

COMMAND runs with the packet as its working folder and the prompt on its standard input. Its
standard output is saved as OUT/reply.md; with --reply-file NAME the reviewer writes its answer to
OUT/NAME instead (write `{reply}` among the arguments where its path should go) and standard output
goes to OUT/stdout.log. Standard error goes to OUT/stderr.log.

The record:
  1. Before the run: the SHA-256 of every file in the packet and of the prompt, with the time from
     the system clock, in OUT/review.started.json.
  2. After the run, a verdict counts only if the command exited 0, the packet and the prompt still
     have the same hashes, and the first (or last) non-empty line of the reply starts with one of
     the allowed verdicts (case and Markdown emphasis ignored; the longest match wins, so both
     PUBLISH and PUBLISH AFTER FIXES can be allowed).
  3. Then OUT/review.json is written atomically: verdict, the verdict line, input and reply hashes,
     start and end times, exit code and the reviewer's program name. Without a verdict, nothing is
     written there and the reason is printed.
One review per OUT folder at a time (a lock folder holds the owner's process id; a lock whose owner
has gone is cleared). OUT must not already hold a review.json.

Exit status: 0 with a verdict, 1 without one, 2 on a usage error.
"""
import argparse
import datetime
import hashlib
import json
import os
import re
import signal
import subprocess
import sys
import time


def utc_now():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def hash_tree(root):
    """SHA-256 of every file under root, by path relative to root; links are recorded as links."""
    out = {}
    for d, dirs, files in os.walk(root):
        dirs.sort()
        for name in sorted(files):
            p = os.path.join(d, name)
            rel = os.path.relpath(p, root)
            out[rel] = "link:" + os.readlink(p) if os.path.islink(p) else sha256_file(p)
    return out


def write_json(path, data):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
        f.write("\n")
    os.replace(tmp, path)


def take_lock(lock):
    while True:
        try:
            os.mkdir(lock)
            with open(os.path.join(lock, "pid"), "w") as f:
                f.write(str(os.getpid()))
            return
        except FileExistsError:
            try:
                with open(os.path.join(lock, "pid")) as f:
                    owner = int(f.read().strip() or 0)
            except (OSError, ValueError):
                owner = 0
            alive = False
            if owner:
                try:
                    os.kill(owner, 0)
                    alive = True
                except ProcessLookupError:
                    alive = False
                except PermissionError:
                    alive = True
            if not alive and owner:
                for name in os.listdir(lock):
                    os.unlink(os.path.join(lock, name))
                os.rmdir(lock)
                continue
            time.sleep(2)


def release_lock(lock):
    try:
        for name in os.listdir(lock):
            os.unlink(os.path.join(lock, name))
        os.rmdir(lock)
    except OSError:
        pass


def parse_verdict(text, verdicts, where):
    lines = [l for l in text.splitlines() if l.strip()]
    if not lines:
        return None, None
    line = lines[0] if where == "first" else lines[-1]
    norm = re.sub(r"[*_`#>|]+", " ", line).strip()
    norm = re.sub(r"^(?:final\s+)?verdict\s*[:\-]\s*", "", norm, flags=re.I).strip().upper()
    for v in sorted(verdicts, key=len, reverse=True):
        if re.match(re.escape(v.upper()) + r"(?![A-Z0-9-])", norm):
            return v, line.strip()
    return None, line.strip()


def main():
    argv = sys.argv[1:]
    if "--" not in argv:
        print("usage: run_review.py [options] -- COMMAND [ARG ...]  (see --help)", file=sys.stderr)
        if "-h" in argv or "--help" in argv:
            print(__doc__)
            return 0
        return 2
    cut = argv.index("--")
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--packet", required=True)
    ap.add_argument("--prompt", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--verdicts", required=True, help="comma-separated allowed verdicts")
    ap.add_argument("--verdict-line", choices=["first", "last"], default="first")
    ap.add_argument("--reply-file", help="file name, inside OUT, that the reviewer writes its answer to")
    ap.add_argument("--timeout", type=float, help="seconds before the reviewer is stopped")
    ap.add_argument("--name", help="reviewer name for the record (default: the program name)")
    a = ap.parse_args(argv[:cut])
    command = argv[cut + 1:]
    if not command:
        ap.error("no reviewer command after --")
    if not os.path.isdir(a.packet):
        ap.error(f"no such packet folder: {a.packet}")
    if not os.path.isfile(a.prompt):
        ap.error(f"no such prompt: {a.prompt}")
    verdicts = [v.strip() for v in a.verdicts.split(",") if v.strip()]
    if not verdicts:
        ap.error("--verdicts is empty")

    packet = os.path.abspath(a.packet)
    out = os.path.abspath(a.out)
    if os.path.commonpath([packet, out]) == packet:
        ap.error("OUT must be outside the packet")
    os.makedirs(out, exist_ok=True)
    lock = os.path.join(out, ".lock")
    take_lock(lock)
    try:
        if os.path.exists(os.path.join(out, "review.json")):
            print(f"no verdict: {a.out} already holds a review.json; use a new folder", file=sys.stderr)
            return 2
        reply = os.path.join(out, a.reply_file or "reply.md")
        stdout_path = os.path.join(out, "stdout.log") if a.reply_file else reply
        for p in {reply, stdout_path}:
            if os.path.exists(p):
                os.unlink(p)
        command = [arg.replace("{reply}", reply) for arg in command]

        before = {"packet": hash_tree(packet), "prompt": sha256_file(a.prompt)}
        started = utc_now()
        write_json(os.path.join(out, "review.started.json"), dict(before, started_utc=started))

        rc = None
        with open(a.prompt, "rb") as stdin, open(stdout_path, "wb") as so, \
                open(os.path.join(out, "stderr.log"), "wb") as se:
            try:
                proc = subprocess.Popen(command, cwd=packet, stdin=stdin, stdout=so, stderr=se,
                                        start_new_session=True)
            except OSError as e:
                print(f"no verdict: cannot start {command[0]}: {e}", file=sys.stderr)
                return 1
            try:
                rc = proc.wait(timeout=a.timeout)
            except subprocess.TimeoutExpired:
                os.killpg(proc.pid, signal.SIGTERM)
                try:
                    proc.wait(timeout=30)
                except subprocess.TimeoutExpired:
                    os.killpg(proc.pid, signal.SIGKILL)
                    proc.wait()
                print(f"no verdict: stopped after {a.timeout:g} s", file=sys.stderr)
                return 1
        finished = utc_now()

        after = {"packet": hash_tree(packet), "prompt": sha256_file(a.prompt)}
        if after != before:
            changed = sorted(k for k in set(before["packet"]) | set(after["packet"])
                             if before["packet"].get(k) != after["packet"].get(k))
            print("no verdict: the inputs changed during the review: "
                  + (", ".join(changed) or "the prompt"), file=sys.stderr)
            return 1
        if rc != 0:
            print(f"no verdict: the reviewer exited with status {rc} (see {a.out}/stderr.log)", file=sys.stderr)
            return 1
        if not os.path.isfile(reply):
            print(f"no verdict: the reviewer wrote no reply ({reply})", file=sys.stderr)
            return 1
        with open(reply, encoding="utf-8", errors="replace") as f:
            text = f.read()
        verdict, line = parse_verdict(text, verdicts, a.verdict_line)
        if verdict is None:
            print(f"no verdict: the {a.verdict_line} line of the reply names none of {', '.join(verdicts)}: "
                  f"{(line or '(empty reply)')[:120]!r}", file=sys.stderr)
            return 1

        record = {
            "reviewer": a.name or os.path.basename(command[0]),
            "verdict": verdict,
            "verdict_line": line,
            "allowed_verdicts": verdicts,
            "inputs": before,
            "reply_file": os.path.basename(reply),
            "reply_sha256": sha256_file(reply),
            "started_utc": started,
            "finished_utc": finished,
            "exit_code": rc,
        }
        write_json(os.path.join(out, "review.json"), record)
        print(verdict)
        return 0
    finally:
        release_lock(lock)


if __name__ == "__main__":
    sys.exit(main())
