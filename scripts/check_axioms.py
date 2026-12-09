#!/usr/bin/env python3
"""Check that a Lean file proves what it should, using only the standard axioms.

    python3 scripts/check_axioms.py FILE.lean --theorem NAME [--theorem NAME ...]
                                    [--guard TYPE | --guard-file FILE] [--allow AXIOM ...]
                                    [--lean "lake env lean"] [--project DIR] [--timeout S]
                                    [--scan-only] [--json]

What it does:
  1. Scans the source for constructs that a `#print axioms` report cannot see or that deserve a
     human look: `debug.skipKernelTC` and other `debug.` options fail the check; `sorry`, `admit`,
     `native_decide`, `axiom` declarations, `implemented_by`, `extern`, `unsafe`, `elab`, `macro`,
     `syntax`, `run_cmd`, `#eval` and `addDecl` are reported as warnings.
  2. Compiles a temporary copy of FILE with a statement guard and `#print axioms` appended, using
     `lake env lean` from the Lake project (default: the nearest folder above FILE, or the current
     folder, that has a lakefile).
  3. Fails if the file does not compile, if the guard does not type-check (`--guard TYPE` appends
     `example : TYPE := @_root_.NAME` for the first theorem), or if any theorem depends on an axiom
     outside propext, Classical.choice and Quot.sound (plus any `--allow`ed). `sorryAx` and the
     axiom that `native_decide` adds both show up in that report.

Exit status: 0 when every check passes, 1 when one fails, 2 on a usage error.

Limits: names are resolved at the end of FILE, so FILE must end outside any namespace or section.
The guard compares types as they elaborate in FILE: a file that redefines notation or shadows names
can make a guard mean something else, so keep the trusted statement in a file you control, and for
adversarial settings replay the environment with an independent checker such as lean4checker.
"""
import argparse
import json
import os
import re
import shlex
import subprocess
import sys
import tempfile

STANDARD = ["propext", "Classical.choice", "Quot.sound"]

# (pattern, severity, message). Patterns run on the source with comments and strings removed.
SCAN = [
    (r"\bdebug\.skipKernelTC\b", "fail", "disables kernel type checking"),
    (r"\bset_option\s+debug\.", "fail", "sets a debug option"),
    (r"\bsorry\b", "warn", "uses sorry"),
    (r"\badmit\b", "warn", "uses admit"),
    (r"\bnative_decide\b", "warn", "uses native_decide (trusts compiled code)"),
    (r"(?m)^\s*(?:private\s+|protected\s+)?axiom\s", "warn", "declares an axiom"),
    (r"\bimplemented_by\b", "warn", "uses implemented_by"),
    (r"@\[\s*extern\b|\bextern\b", "warn", "uses extern"),
    (r"\bunsafe\b", "warn", "uses unsafe"),
    (r"(?m)^\s*(?:elab|macro|syntax|macro_rules|elab_rules)\b", "warn", "defines syntax or elaborators"),
    (r"\brun_cmd\b|\brun_tac\b|\brun_elab\b", "warn", "runs metaprograms"),
    (r"#eval\b", "warn", "evaluates code"),
    (r"\baddDecl\b", "warn", "adds declarations from a metaprogram"),
]


def strip_comments_and_strings(src):
    """Remove Lean comments (nested block comments too) and string literals, keeping line breaks."""
    out, i, n, depth = [], 0, len(src), 0
    while i < n:
        if depth:
            if src.startswith("/-", i):
                depth += 1
                i += 2
            elif src.startswith("-/", i):
                depth -= 1
                i += 2
            else:
                out.append("\n" if src[i] == "\n" else " ")
                i += 1
        elif src.startswith("/-", i):
            depth = 1
            i += 2
        elif src.startswith("--", i):
            j = src.find("\n", i)
            i = n if j < 0 else j
        elif src[i] == '"':
            j = i + 1
            while j < n and src[j] != '"':
                j += 2 if src[j] == "\\" else 1
            out.append(" " * (j + 1 - i))
            i = j + 1
        else:
            out.append(src[i])
            i += 1
    return "".join(out)


def scan(src):
    text = strip_comments_and_strings(src)
    found = []
    for pattern, severity, message in SCAN:
        for m in re.finditer(pattern, text):
            line = text.count("\n", 0, m.start()) + 1
            found.append({"line": line, "severity": severity, "message": message})
    found.sort(key=lambda f: (f["line"], f["message"]))
    return found


def find_project(path):
    d = os.path.dirname(os.path.abspath(path))
    while True:
        if any(os.path.isfile(os.path.join(d, f)) for f in ("lakefile.toml", "lakefile.lean")):
            return d
        parent = os.path.dirname(d)
        if parent == d:
            return os.getcwd()
        d = parent


def run_lean(src, theorems, guard, lean_cmd, project, timeout):
    marker = "AXIOM_REPORT_MARKER"
    tail = ["", ""]
    if guard:
        tail.append(f"example : {guard} := @_root_.{theorems[0]}")
    for t in theorems:
        tail += [f'#print "{marker} {t}"', f"#print axioms {t}"]
    fd, tmp = tempfile.mkstemp(suffix=".lean", prefix="check_axioms_")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(src.rstrip("\n") + "\n" + "\n".join(tail) + "\n")
        try:
            run = subprocess.run(shlex.split(lean_cmd) + [tmp], capture_output=True, text=True,
                                 cwd=project, timeout=timeout)
        except subprocess.TimeoutExpired:
            return None, f"timed out after {timeout} s"
        except FileNotFoundError as e:
            return None, f"cannot run {lean_cmd!r}: {e}"
    finally:
        os.unlink(tmp)
    log = (run.stdout + run.stderr).replace(tmp, "<file>")
    errors = [l for l in log.splitlines() if re.search(r":\d+:\d+: error", l)]
    if run.returncode != 0 or errors:
        return None, "does not compile:\n" + "\n".join(log.splitlines()[:40])
    return log, marker


def axioms_of(log, marker, theorem):
    cut = log.find(f"{marker} {theorem}")
    if cut < 0:
        return None
    rest = log[cut:]
    name = re.escape(f"'{theorem}'")
    if re.search(name + r" does not depend on any axioms", rest):
        return []
    m = re.search(name + r" depends on axioms: \[(.*?)\]", rest, re.S)
    if not m:
        return None
    return [a.strip() for a in m.group(1).replace("\n", " ").split(",") if a.strip()]


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("file")
    ap.add_argument("--theorem", action="append", default=[], help="theorem to audit (repeatable)")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--guard", help="the type the first theorem must have")
    g.add_argument("--guard-file", help="file holding that type")
    ap.add_argument("--allow", action="append", default=[], help="another axiom to accept")
    ap.add_argument("--lean", default="lake env lean", help='command that compiles a file (default "lake env lean")')
    ap.add_argument("--project", help="Lake project folder to run in (default: found from FILE)")
    ap.add_argument("--timeout", type=float, default=None, help="seconds before the compile is stopped")
    ap.add_argument("--scan-only", action="store_true", help="only scan the source; do not compile")
    ap.add_argument("--json", action="store_true", help="print the result as JSON")
    a = ap.parse_args()

    if not os.path.isfile(a.file):
        ap.error(f"no such file: {a.file}")
    if not a.scan_only and not a.theorem:
        ap.error("give at least one --theorem (or --scan-only)")
    guard = a.guard
    if a.guard_file:
        if not os.path.isfile(a.guard_file):
            ap.error(f"no such guard file: {a.guard_file}")
        with open(a.guard_file, encoding="utf-8") as f:
            guard = f.read().strip()
    with open(a.file, encoding="utf-8") as f:
        src = f.read()
    allowed = set(STANDARD) | set(a.allow)

    result = {"file": a.file, "scan": scan(src), "theorems": [], "compiled": None, "ok": True}
    if any(f["severity"] == "fail" for f in result["scan"]):
        result["ok"] = False

    if not a.scan_only:
        project = a.project or find_project(a.file)
        log, info = run_lean(src, a.theorem, guard, a.lean, project, a.timeout)
        result["compiled"] = log is not None
        if log is None:
            result["ok"] = False
            result["error"] = info
        else:
            for t in a.theorem:
                axs = axioms_of(log, info, t)
                bad = None if axs is None else sorted(set(axs) - allowed)
                ok = axs is not None and not bad
                result["theorems"].append({"theorem": t, "axioms": axs, "not_allowed": bad, "ok": ok})
                result["ok"] = result["ok"] and ok
            result["guard"] = guard

    if a.json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
    else:
        for f in result["scan"]:
            tag = "FAIL" if f["severity"] == "fail" else "note"
            print(f"{tag} {a.file}:{f['line']}: {f['message']}")
        if result.get("error"):
            print(f"FAIL {a.file}: {result['error']}")
        for t in result["theorems"]:
            if t["axioms"] is None:
                print(f"FAIL {t['theorem']}: no axiom report (is the name right?)")
            elif t["ok"]:
                print(f"ok   {t['theorem']}: [{', '.join(t['axioms'])}]")
            else:
                print(f"FAIL {t['theorem']}: [{', '.join(t['axioms'])}]  not allowed: {', '.join(t['not_allowed'])}")
        if result.get("guard") and result["compiled"]:
            print(f"ok   guard: {a.theorem[0]} has the expected type")
        print("PASS" if result["ok"] else "FAIL")
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
