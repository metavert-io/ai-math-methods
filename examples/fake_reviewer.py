#!/usr/bin/env python3
"""A stand-in for a model's command-line tool, for trying the review scripts without a model.

    python3 examples/fake_reviewer.py VERDICT [REASON]

It reads the prompt from standard input, lists the files in its working folder (the packet), and
prints VERDICT on the first line with a short reason. It makes no network calls and reads nothing
outside the packet. Replace it with a real reviewer command (docs/refereeing.md).
"""
import os
import sys

if len(sys.argv) < 2:
    sys.exit("usage: fake_reviewer.py VERDICT [REASON]")
prompt = sys.stdin.read()
files = sorted(f for f in os.listdir(".") if not f.startswith("."))
print(sys.argv[1])
print()
print(sys.argv[2] if len(sys.argv) > 2 else "Canned reply from the stand-in reviewer.")
print(f"(read a {len(prompt.split())}-word prompt and {len(files)} files: {', '.join(files)})")
