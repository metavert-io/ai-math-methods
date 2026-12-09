#!/usr/bin/env python3
"""Put the verdicts of several blind reviews of one packet side by side.

    python3 scripts/merge_verdicts.py [--json] OUT [OUT ...]

Each OUT is a folder written by run_review.py. The script reads every OUT/review.json and checks
that all reviewers saw byte-identical inputs (the same packet files and the same prompt). It does
not read the replies: merging the findings themselves is a job for a person or a further review
(docs/refereeing.md, "Merge and cross-check").

Exit status: 0 when every review has a verdict, the inputs match and the verdicts agree;
3 when the verdicts disagree; 1 when a record is missing or the inputs differ; 2 on a usage error.
"""
import argparse
import hashlib
import json
import os
import sys


def fingerprint(inputs):
    blob = json.dumps(inputs, sort_keys=True).encode()
    return hashlib.sha256(blob).hexdigest()[:12]


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("outs", nargs="+", metavar="OUT")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()

    rows, missing = [], []
    for d in a.outs:
        p = os.path.join(d, "review.json")
        if not os.path.isfile(p):
            missing.append(d)
            continue
        with open(p, encoding="utf-8") as f:
            r = json.load(f)
        rows.append({"folder": d, "reviewer": r.get("reviewer"), "verdict": r.get("verdict"),
                     "inputs": fingerprint(r.get("inputs")), "finished_utc": r.get("finished_utc")})

    same_inputs = len({r["inputs"] for r in rows}) <= 1
    verdicts = sorted({r["verdict"] for r in rows})
    if missing or not same_inputs:
        status, code = "INCOMPLETE" if missing else "DIFFERENT INPUTS", 1
    elif len(verdicts) > 1:
        status, code = "DISAGREE", 3
    else:
        status, code = "AGREE", 0

    if a.json:
        print(json.dumps({"status": status, "reviews": rows, "missing": missing,
                          "same_inputs": same_inputs, "verdicts": verdicts}, indent=2))
    else:
        for r in rows:
            print(f"{r['reviewer'] or '?':<16} {r['verdict']:<22} inputs {r['inputs']}  {r['finished_utc']}  ({r['folder']})")
        for d in missing:
            print(f"{'?':<16} {'(no review.json)':<22} ({d})")
        if not same_inputs:
            print("The reviewers did not see the same inputs: their verdicts cannot be compared.")
        print(f"{status}: {len(rows)} verdict(s): {', '.join(verdicts) or 'none'}")
    return code


if __name__ == "__main__":
    sys.exit(main())
