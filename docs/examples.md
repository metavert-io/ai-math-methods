# Worked examples

Each example runs as written, from the repository's top folder, in one shell; the lines starting with `#` after a
command show what it prints (`…` stands for paths, times and hashes that differ on your machine; JSON output is
shown only to its first lines). They use the toy problem in [`examples/toy/`](../examples/toy/) and the stand-in
reviewer [`examples/fake_reviewer.py`](../examples/fake_reviewer.py), so they need no model and no network. Example 6
needs Lean, set up as in step 5 of the README's quick start. The [reference](reference.md) explains every option and
record used here.

Every example writes into one temporary folder:

```bash
work=$(mktemp -d)
```

## Contents

1. [A fidelity review sends a statement back](#1-a-fidelity-review-sends-a-statement-back)
2. [Two reviewers disagree](#2-two-reviewers-disagree)
3. [A reviewer that edits the packet gets no verdict](#3-a-reviewer-that-edits-the-packet-gets-no-verdict)
4. [Replies written to a file, verdicts on the last line](#4-replies-written-to-a-file-verdicts-on-the-last-line)
5. [What the scrub catches](#5-what-the-scrub-catches)
6. [Auditing Lean proofs](#6-auditing-lean-proofs)
7. [A commitment, checked and challenged](#7-a-commitment-checked-and-challenged)
8. [Checking a repository before publishing it](#8-checking-a-repository-before-publishing-it)

## 1. A fidelity review sends a statement back

Statement version 1 of the toy problem drops the word "positive". Before anyone proves it, two reviewers check it
against the source with the filled-in prompt [`examples/toy/fidelity-prompt.md`](../examples/toy/fidelity-prompt.md).
Here the stand-in says what a careful reviewer would:

```bash
python3 scripts/make_packet.py --out "$work/fidelity-v1" --prompt examples/toy/fidelity-prompt.md \
  --terms examples/terms.example.txt examples/toy/source.md examples/toy/statement-v1.lean=statement.lean
# 776c39694dd6        220  source.md
# ebe29cc5f6e4        531  statement.lean
# READY: 2 file(s) in …/fidelity-v1; record: …/fidelity-v1.record.json
for r in a b; do
  python3 scripts/run_review.py --packet "$work/fidelity-v1" --prompt examples/toy/fidelity-prompt.md \
    --out "$work/fidelity-v1-$r" --name reviewer-$r --verdicts ACCEPT,REVISE \
    -- python3 "$PWD/examples/fake_reviewer.py" REVISE "The source asks about positive integers: add (∀ x ∈ S, 0 < x)."
done
# REVISE
# REVISE
python3 scripts/merge_verdicts.py "$work/fidelity-v1-a" "$work/fidelity-v1-b"
# reviewer-a       REVISE                 inputs ad369eb9d2cb  …
# reviewer-b       REVISE                 inputs ad369eb9d2cb  …
# AGREE: 2 verdict(s): REVISE
```

`AGREE` means only that the verdicts match: here both reviewers send the statement back, and nothing is proved
until it changes. Version 2 ([`statement.lean`](../examples/toy/statement.lean)) adds the hypothesis, and a fresh
packet goes through the same review:

```bash
python3 scripts/make_packet.py --out "$work/fidelity-v2" --prompt examples/toy/fidelity-prompt.md \
  --terms examples/terms.example.txt examples/toy/source.md examples/toy/statement.lean
# 776c39694dd6        220  source.md
# 838d5a14acd4        413  statement.lean
# READY: 2 file(s) in …/fidelity-v2; record: …/fidelity-v2.record.json
for r in a b; do
  python3 scripts/run_review.py --packet "$work/fidelity-v2" --prompt examples/toy/fidelity-prompt.md \
    --out "$work/fidelity-v2-$r" --name reviewer-$r --verdicts ACCEPT,REVISE \
    -- python3 "$PWD/examples/fake_reviewer.py" ACCEPT "Each part of the question is encoded; no junk value is reachable."
done
# ACCEPT
# ACCEPT
python3 scripts/merge_verdicts.py "$work/fidelity-v2-a" "$work/fidelity-v2-b"
# reviewer-a       ACCEPT                 inputs 6ff3a9eb0817  …
# reviewer-b       ACCEPT                 inputs 6ff3a9eb0817  …
# AGREE: 2 verdict(s): ACCEPT
```

A person now reads both replies (`$work/fidelity-v2-a/reply.md` and `-b`) and the
[fidelity checklist](../checklists/statement-fidelity.md) before accepting the statement.

## 2. Two reviewers disagree

The technicality check of the disproof of version 1, with one reviewer fooled by the kernel's acceptance:

```bash
python3 scripts/make_packet.py --out "$work/tech" --prompt examples/toy/technicality-prompt.md \
  --terms examples/terms.example.txt \
  examples/toy/source.md examples/toy/statement-v1.lean=statement.lean examples/toy/disproof-v1.lean=proof.lean
# 776c39694dd6        220  source.md
# ebe29cc5f6e4        531  statement.lean
# a523534c077d        596  proof.lean
# READY: 3 file(s) in …/tech; record: …/tech.record.json
python3 scripts/run_review.py --packet "$work/tech" --prompt examples/toy/technicality-prompt.md \
  --out "$work/tech-a" --name reviewer-a --verdicts GENUINE,WEAK-BUT-HONEST,DEGENERATE,MISPRINT \
  -- python3 "$PWD/examples/fake_reviewer.py" GENUINE "The kernel accepts the disproof."
# GENUINE
python3 scripts/run_review.py --packet "$work/tech" --prompt examples/toy/technicality-prompt.md \
  --out "$work/tech-b" --name reviewer-b --verdicts GENUINE,WEAK-BUT-HONEST,DEGENERATE,MISPRINT \
  -- python3 "$PWD/examples/fake_reviewer.py" DEGENERATE "The disproof uses {0}; the source says positive."
# DEGENERATE
python3 scripts/merge_verdicts.py "$work/tech-a" "$work/tech-b"; echo "exit status $?"
# reviewer-a       GENUINE                inputs ac5c3418b861  …
# reviewer-b       DEGENERATE             inputs ac5c3418b861  …
# DISAGREE: 2 verdict(s): DEGENERATE, GENUINE
# exit status 3
python3 scripts/merge_verdicts.py --json "$work/tech-a" "$work/tech-b"
# {
#   "status": "DISAGREE",
```

Both reviewers saw the same bytes (the same input fingerprint), so the disagreement is about the mathematics. Verdicts
are never averaged: a DEGENERATE stops the line until it is resolved. The next step is the cross-check of
[`refereeing.md`](refereeing.md), section 3: the DEGENERATE finding, quoted with the lines it cites, goes back to
reviewer A (or to a fresh reviewer) in a new packet, and a person reads both replies. Here the finding stands: `{0}`
is not a set of positive integers, so the disproof answers nothing the source asked.

## 3. A reviewer that edits the packet gets no verdict

The packet's files are read-only, but a reviewer with a shell can change that. The hashes catch it:

```bash
python3 scripts/run_review.py --packet "$work/tech" --prompt examples/toy/technicality-prompt.md \
  --out "$work/tech-c" --name tamperer --verdicts GENUINE,WEAK-BUT-HONEST,DEGENERATE,MISPRINT \
  -- python3 -c "import os; os.chmod('proof.lean', 0o644); open('proof.lean', 'a').write('-- edited\n'); print('GENUINE')"
# no verdict: the inputs changed during the review: proof.lean
ls "$work/tech-c"
# reply.md
# review.started.json
# stderr.log
```

No `review.json` is written, so `merge_verdicts.py` would report this folder as INCOMPLETE. The packet itself is now
spoiled: build a new one for any further review.

## 4. Replies written to a file, verdicts on the last line

Some tools print progress on standard output and write their answer to a file, or end their answer with the verdict.
`--reply-file` and `--verdict-line last` cover both; `{reply}` in the command becomes the reply file's path:

```bash
python3 scripts/run_review.py --packet "$work/fidelity-v2" --prompt examples/toy/fidelity-prompt.md \
  --out "$work/fidelity-v2-c" --name file-writer --verdicts ACCEPT,REVISE \
  --reply-file answer.md --verdict-line last \
  -- python3 -c "import sys; open(sys.argv[1], 'w').write('Report: every part of the question is encoded.\n\n**Verdict: ACCEPT**\n'); print('working...')" '{reply}'
# ACCEPT
ls "$work/fidelity-v2-c"
# answer.md
# review.json
# review.started.json
# stderr.log
# stdout.log
```

The Markdown emphasis and the `Verdict:` label are ignored. A reply that names no allowed verdict on the chosen line
counts for nothing:

```bash
python3 scripts/run_review.py --packet "$work/fidelity-v2" --prompt examples/toy/fidelity-prompt.md \
  --out "$work/fidelity-v2-d" --name vague --verdicts ACCEPT,REVISE \
  -- python3 -c "print('Looks mostly fine to me.')"
# no verdict: the first line of the reply names none of ACCEPT, REVISE: 'Looks mostly fine to me.'
```

## 5. What the scrub catches

A private term split across two lines slips past a line-by-line search. The scrub also checks each file with the
line breaks removed (the `joined` mode), and with `--squash` with all whitespace removed:

```bash
printf 'Notes for the blue\nbird write-up.\n' > "$work/split.md"
printf 'Notes for the blue\n    bird write-up.\n' > "$work/indented.md"
python3 scripts/scrub_check.py --terms examples/terms.example.txt "$work/split.md" "$work/indented.md"
# HIT …/split.md (joined) [term] 'bluebird': Notes for the bluebird write-up.
# 1 hit(s) in 2 file(s) (as-is, joined; 2 private term(s)).
python3 scripts/scrub_check.py --terms examples/terms.example.txt --squash "$work/split.md" "$work/indented.md"
# HIT …/split.md (joined) [term] 'bluebird': Notes for the bluebird write-up.
# HIT …/indented.md (squash) [term] 'bluebird': Notesforthebluebirdwrite-up.
# 2 hit(s) in 2 file(s) (as-is, joined, squash; 2 private term(s)).
python3 scripts/scrub_check.py --terms examples/terms.example.txt --json "$work/split.md"
# {
#   "files": 1,
#   "checked": 1,
#   "terms": 2,
#   "hits": [
```

Without a term list only the built-in checks run, and the scrub says so; `make_packet.py` never calls such a packet
READY:

```bash
python3 scripts/scrub_check.py examples/toy/source.md
# 0 hit(s) in 1 file(s) (as-is, joined; 0 private term(s)).
# note: no --terms file was given, so only the built-in checks ran.
```

## 6. Auditing Lean proofs

These need Lean (step 5 of the README's quick start). A guard copied from the wrong statement fails: the disproof
proves the negation of version 1, not version 1 itself.

```bash
python3 scripts/check_axioms.py examples/toy/disproof-v1.lean --theorem Toy.V1.disproof \
  --guard '∀ S : Finset ℕ, S.card ≤ ∑ x ∈ S, x'
# FAIL examples/toy/disproof-v1.lean: does not compile:
# <file>:22:49: error: Type mismatch
#   Toy.V1.disproof
# has type
#   ¬∀ (S : Finset ℕ), S.card ≤ ∑ x ∈ S, x
# but is expected to have type
#   ∀ (S : Finset ℕ), S.card ≤ ∑ x ∈ S, x
# AXIOM_REPORT_MARKER Toy.V1.disproof
# 'Toy.V1.disproof' depends on axioms: [propext, Quot.sound]
# FAIL
```

`native_decide` trusts compiled code. The scan notes it, and the axiom report shows the axiom it adds:

```bash
printf 'theorem two_plus_two : 2 + 2 = 4 := by native_decide\n' > "$work/Native.lean"
python3 scripts/check_axioms.py "$work/Native.lean" --scan-only
# note …/Native.lean:1: uses native_decide (trusts compiled code)
# PASS
python3 scripts/check_axioms.py "$work/Native.lean" --theorem two_plus_two --project .
# note …/Native.lean:1: uses native_decide (trusts compiled code)
# FAIL two_plus_two: [two_plus_two._native.native_decide.ax_1_1]  not allowed: two_plus_two._native.native_decide.ax_1_1
# FAIL
```

A file that switches off the kernel's checks fails whatever its axioms say:

```bash
printf 'set_option debug.skipKernelTC true\ntheorem bad : 1 = 1 := rfl\n' > "$work/Skip.lean"
python3 scripts/check_axioms.py "$work/Skip.lean" --theorem bad --project .
# FAIL …/Skip.lean:1: disables kernel type checking
# FAIL …/Skip.lean:1: sets a debug option
# ok   bad: []
# FAIL
```

For records, keep the guard in a file next to the statement you trust, and save the JSON result:

```bash
printf '%s\n' '∀ S : Finset ℕ, (∀ x ∈ S, 0 < x) → S.card ≤ ∑ x ∈ S, x' > "$work/guard.txt"
python3 scripts/check_axioms.py examples/toy/proof.lean --theorem Toy.main --guard-file "$work/guard.txt" --json
# {
#   "file": "examples/toy/proof.lean",
#   "scan": [],
```

Theorem names are resolved at the end of the file, outside every namespace: `--theorem main` instead of
`--theorem Toy.main` fails with ``Unknown constant `main` ``.

## 7. A commitment, checked and challenged

A commitment to the toy's Lean files only, with the exact bytes archived:

```bash
python3 scripts/timestamp_manifest.py --out "$work/commit" --archive --ext lean examples
# 5 files, … bytes
# root (SHA-256 of MANIFEST.sha256): …
# next: scripts/timestamp.sh stamp …/commit
python3 scripts/timestamp_manifest.py --check "$work/commit" --archive
# ok   root … matches ROOT.txt
# ok   archive.tar: all 5 files match the manifest
cat "$work/commit/files.txt"
# examples/toy/disproof-v1.lean
# examples/toy/proof-with-sorry.lean
# examples/toy/proof.lean
# examples/toy/statement-v1.lean
# examples/toy/statement.lean
scripts/timestamp.sh prove "$work/commit" examples/toy/proof.lean examples/toy/proof.lean
# file:     examples/toy/proof.lean
# sha256:   …
# manifest: …  examples/toy/proof.lean
# root:     … (SHA-256 of the manifest)
# proof:    none yet (…/MANIFEST.sha256.ots is missing)
```

A file edited after the commitment is not covered by it, and a manifest edited after the fact no longer hashes to its
root:

```bash
cp examples/toy/proof.lean "$work/proof-edited.lean"
printf -- '-- a later edit\n' >> "$work/proof-edited.lean"
scripts/timestamp.sh prove "$work/commit" "$work/proof-edited.lean"; echo "exit status $?"
# FAIL: SHA-256 … of …/proof-edited.lean is not in …/MANIFEST.sha256
# exit status 1
printf '%064d  examples/toy/extra.lean\n' 0 >> "$work/commit/MANIFEST.sha256"
python3 scripts/timestamp_manifest.py --check "$work/commit"; echo "exit status $?"
# FAIL root … differs from ROOT.txt
# exit status 1
```

A folder that does not exist stops the build before anything is written, so a typo cannot drop work from a
commitment without a word:

```bash
python3 scripts/timestamp_manifest.py --out "$work/commit-2" examples notes; echo "exit status $?"
# no such file or folder: notes; nothing written
# exit status 2
```

## 8. Checking a repository before publishing it

`check-public.sh` checks a git repository's files, paths, commit messages and author emails, with a deny-list of
private terms kept outside the repository. A demo repository that tracks the toy's notes, with `bluebird` on its
deny-list:

```bash
git init -q "$work/demo-repo"
cp examples/toy/notes.md "$work/demo-repo/"
git -C "$work/demo-repo" add notes.md
git -C "$work/demo-repo" -c user.name=Demo -c user.email=demo@example.com commit -q -m "Add the notes"
mkdir "$work/demo-repo/local"
printf 'bluebird\n' > "$work/demo-repo/local/publish-denylist.txt"
bash scripts/check-public.sh -r "$work/demo-repo"
# notes.md:9: [deny-list: bluebird] - Drafts for the Bluebird write-up are in /home/you/work/drafts/toy.md.
#
# 1 finding(s) in 1 tracked files and their commit history.
```

It exits with status 1, and prints a note first if gitleaks is not installed. The deny-list itself is not tracked:
keep `local/` out of git (in `.gitignore` or `.git/info/exclude`).

When you are done, remove the examples' output:

```bash
rm -rf "$work"
```
