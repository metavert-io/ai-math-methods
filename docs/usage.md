# Usage guide

How to use the kit on a problem of your own, step by step, from choosing the problem to claiming a result. The
[method](method.md) explains why each step is there; the [reference](reference.md) lists every option and record
format; the [worked examples](examples.md) show more output.

**How to read the commands.** They run from the repository's top folder, in one shell. Where a step needs your own
files, the commands use the toy problem in [`examples/toy/`](../examples/toy/) as a stand-in, so that every command
runs as written; replace the toy's files with yours. The lines starting with `#` after a command show what it prints
(`…` stands for paths, times and hashes that differ on your machine). Blocks that start with `# Template` need your
own names and files, and blocks that start with `# Needs` need a tool you install first. Commands that need Lean are
marked; set it up as in step 5 of the README's quick start.

This guide's commands write into one temporary folder. In real work, keep records in durable folders, outside every
repository you will publish:

```bash
work=$(mktemp -d)
```

## Contents

1. [Keep a private term list](#1-keep-a-private-term-list)
2. [Screen the problem for prior work](#2-screen-the-problem-for-prior-work)
3. [State it formally and review the statement](#3-state-it-formally-and-review-the-statement)
4. [Prove it](#4-prove-it)
5. [Audit the proof](#5-audit-the-proof)
6. [Check for technicalities](#6-check-for-technicalities)
7. [Write it up and referee it](#7-write-it-up-and-referee-it)
8. [Timestamp the work (optional)](#8-timestamp-the-work-optional)
9. [Claim it](#9-claim-it)
10. [Before you publish a repository](#10-before-you-publish-a-repository)
11. [Use the checks in CI](#11-use-the-checks-in-ci)
12. [Adapting the kit](#12-adapting-the-kit)

## 1. Keep a private term list

Everything you send to an outside model can be stored or used, and the names of unannounced problems and projects are
worth protecting ([`checklists/outside-models.md`](../checklists/outside-models.md)). The scrub looks for the terms
you list, plus common shapes of paths, addresses and secrets. Put in your project and folder names, your username
and machine names, people who have not agreed to be named, and the ids of problems you have not announced. Keep the
list outside every repository and packet: the list itself says what you are protecting.

```bash
cp examples/terms.example.txt "$work/terms.txt"
printf 'my-unannounced-project\n' >> "$work/terms.txt"
export SCRUB_TERMS="$work/terms.txt"
python3 scripts/scrub_check.py examples/toy/source.md examples/toy/statement.lean
# 0 hit(s) in 2 file(s) (as-is, joined; 3 private term(s)).
```

With `SCRUB_TERMS` set (several files may be joined with `:`), every scrub uses the list, and `make_packet.py` can
call a packet READY without `--terms`.

## 2. Screen the problem for prior work

Follow [`checklists/prior-work.md`](../checklists/prior-work.md) before any work, and again just before you claim
anything. It takes about 25 minutes and fills in a search log. The searches on GitHub look like this:

```bash
# Template, needs the GitHub CLI (gh), signed in: replace each <...> with your own values.
gh search code '<declaration name>' --language lean
gh pr list --repo <owner/repo> --state all --search "<problem id> in:title,body" --limit 100
gh pr view <number> --repo <owner/repo> --json files
gh search repos '<name> <number>' --sort updated
```

To hand the screen to a search agent, fill in [`prompts/prior-work-search.md`](../prompts/prior-work-search.md). It
names the problem you are working on, so send it only to an agent you trust with that.

## 3. State it formally and review the statement

Write two files: `source.md`, the question quoted verbatim with its link and the date you read it, and
`statement.lean`, the formal statement with its proof left as `sorry`. Check the statement against
[`checklists/statement-fidelity.md`](../checklists/statement-fidelity.md) yourself, then send it to two reviewers
from different model families.

**Fill in the prompt.** Copy [`prompts/statement-fidelity.md`](../prompts/statement-fidelity.md) and replace or delete
each `{{...}}` part. The template has two:

```bash
cp prompts/statement-fidelity.md "$work/fidelity-prompt.md"
grep -c '{{' "$work/fidelity-prompt.md"
# 2
```

[`examples/toy/fidelity-prompt.md`](../examples/toy/fidelity-prompt.md) is the toy's filled-in copy (no venue
convention, no commentary file). A prompt is ready when nothing is left to fill:

```bash
grep -c '{{' examples/toy/fidelity-prompt.md
# 0
```

**Build the packet.** Only the files the reviewers need, scrubbed together with the prompt:

```bash
python3 scripts/make_packet.py --out "$work/fidelity" --prompt examples/toy/fidelity-prompt.md \
  examples/toy/source.md examples/toy/statement.lean
# 776c39694dd6        220  source.md
# 838d5a14acd4        413  statement.lean
# READY: 2 file(s) in …/fidelity; record: …/fidelity.record.json
```

If the scrub finds anything, the packet is NOT READY: fix the files (never the term list) and build a new packet.

**Run the reviewers, blind and in parallel.** One `run_review.py` per reviewer, all started together, with the same
packet and prompt. Each reviewer's command reads the prompt on standard input and prints its answer; isolate each
one as [`refereeing.md`](refereeing.md) describes (read-only sandbox, no tool servers, its own configuration home).

```bash
# Template, needs each reviewer's command-line tool and account: one line per reviewer, started together.
python3 scripts/run_review.py --packet "$work/fidelity" --prompt examples/toy/fidelity-prompt.md \
  --out "$work/fidelity-<reviewer>" --name <reviewer> --verdicts ACCEPT,REVISE --timeout 3600 -- <reviewer command>
```

[`refereeing.md`](refereeing.md) has a complete command for Codex CLI. With the stand-in reviewer the same step runs
offline:

```bash
for r in a b; do
  python3 scripts/run_review.py --packet "$work/fidelity" --prompt examples/toy/fidelity-prompt.md \
    --out "$work/fidelity-$r" --name reviewer-$r --verdicts ACCEPT,REVISE \
    -- python3 "$PWD/examples/fake_reviewer.py" ACCEPT "Every part of the question is encoded." &
done
wait
# ACCEPT
# ACCEPT
python3 scripts/merge_verdicts.py "$work/fidelity-a" "$work/fidelity-b"
# reviewer-a       ACCEPT                 inputs 6ff3a9eb0817  …
# reviewer-b       ACCEPT                 inputs 6ff3a9eb0817  …
# AGREE: 2 verdict(s): ACCEPT
```

**Decide.** Read every reply (`reply.md` in each review folder). Accept the statement only when both reviewers and
you agree, or when you have resolved every objection in writing; record the statement's SHA-256 (it is in each
`review.json`). Any later change to the statement restarts this step.

## 4. Prove it

How you prove is up to you; [`lean-mathlib-pitfalls.md`](lean-mathlib-pitfalls.md) lists the traps that cost AI
provers the most time, and its section 13 the habits that made agents fast (a compiling skeleton, one stub per
worker, the plan in the prompt). Keep the statement exactly as accepted: the audit in the next step compares the
proof's theorem with it.

## 5. Audit the proof

`check_axioms.py` compiles the proof, checks that the theorem has exactly the accepted statement's type (the guard)
and lists the axioms it depends on. Copy the guard from the statement file you trust, never from the proof file.
With Lean:

```bash
printf '%s\n' '∀ S : Finset ℕ, (∀ x ∈ S, 0 < x) → S.card ≤ ∑ x ∈ S, x' > "$work/guard.txt"
python3 scripts/check_axioms.py examples/toy/proof.lean --theorem Toy.main --guard-file "$work/guard.txt"
# ok   Toy.main: [propext, Classical.choice, Quot.sound]
# ok   guard: Toy.main has the expected type
# PASS
```

In your own Lake project, run the script from there; it uses `lake env lean` in the project, so the project must
build first:

```bash
# Template: run from your own Lake project; replace each <...> with your own values.
lake build
python3 <path to this repository>/scripts/check_axioms.py <File.lean> --theorem <Namespace.theorem> \
  --guard-file <guard.txt> --project . --json > <audit.json>
```

Name every theorem you claim, each with its own `--theorem`. Keep the JSON result with the Lean and Mathlib versions. The
check is not adversarial (see its limits in the [reference](reference.md#check_axiomspy)): for a file from someone
else, also replay it with an independent checker such as lean4checker.

## 6. Check for technicalities

A proof the kernel accepts can still answer nothing: it may win on an empty set, a junk value or a misprint. When you
prove or refute a statement someone else wrote, run the technicality check: the same packet-and-reviewers routine as
step 3, with [`prompts/technicality-check.md`](../prompts/technicality-check.md), the files `source.md`,
`statement.lean` and `proof.lean`, and the verdicts `GENUINE,WEAK-BUT-HONEST,DEGENERATE,MISPRINT`. Steps 2 and 3 of
the README's quick start do exactly this for the toy's degenerate disproof. Claim the result only on GENUINE, or on
WEAK-BUT-HONEST with the words "as stated".

## 7. Write it up and referee it

Write the note so that it stands alone, mark every step that is not machine-checked as on paper, and referee it as
[`refereeing.md`](refereeing.md) describes: a packet with the note, the Lean files, the scripts it cites and the
public statement; blind reports from at least two model families with
[`prompts/referee-report.md`](../prompts/referee-report.md); a cross-check of every finding only one reviewer
raised; a skeptic who recomputes the numbers with independent code; `CHANGES.md`; and a final check of the revision
with [`prompts/final-check.md`](../prompts/final-check.md).

```bash
# Template: your own note, Lean file and statement; replace each <...> with your own values.
python3 scripts/make_packet.py --out <round>/packet --prompt <round>/prompt.md \
  <NOTE.md> <Main.lean> <public-statement.lean>=statement.lean
```

The referee templates allow `PUBLISH`, `PUBLISH AFTER FIXES` and `DO NOT PUBLISH`; pass all three to `--verdicts`.

## 8. Timestamp the work (optional)

Before anything leaves your machine, you can commit to the work's existence by publishing one hash
([`timestamps.md`](timestamps.md)). The manifest and its checks work offline:

```bash
python3 scripts/timestamp_manifest.py --out "$work/commitment" --archive --ext lean,md examples/toy
# 9 files, … bytes
# root (SHA-256 of MANIFEST.sha256): …
# next: scripts/timestamp.sh stamp …/commitment
scripts/timestamp.sh stamp "$work/commitment" --dry-run
# root: … (SHA-256 of …/MANIFEST.sha256)
# would run: ots stamp …/MANIFEST.sha256
```

Stamping for real needs the OpenTimestamps client and sends one salted digest to public calendar servers:

```bash
# Needs the OpenTimestamps client (docs/timestamps.md) and a network connection.
scripts/timestamp.sh stamp "$work/commitment"
scripts/timestamp.sh upgrade "$work/commitment"
```

Keep the commitment folder, including `archive.tar`, somewhere durable: a later claim must produce the exact bytes.

## 9. Claim it

Go through [`checklists/claim-gate.md`](../checklists/claim-gate.md) and re-run the prior-work screen (step 2) on
the day. Use the wording for the level of evidence you have, and never a stronger one in a title or a summary than
in the body:

| Level | Wording |
|---|---|
| Proved (formal) | "proved in Lean; the kernel accepts it with the standard axioms" |
| Certified computation | "verified by <checker> from a certificate" |
| Proved on paper | "proof on paper, refereed by ...; not machine-checked" |
| Evidence | "checked numerically up to ...; no proof" |
| Conjecture | "we conjecture ..." |

Filing, publishing and announcing are the owner's decisions.

## 10. Before you publish a repository

Run [`scripts/check-public.sh`](../scripts/check-public.sh) in any repository you are about to make public. It checks
the tracked files, their paths, every commit message and every author and committer email, with a deny-list of your
private terms kept outside the repository (`local/publish-denylist.txt`, ignored by git, and
`~/.config/open-source-prep/denylist.txt`); it runs gitleaks when it is installed. Example 8 in
[the worked examples](examples.md#8-checking-a-repository-before-publishing-it) shows a finding.

```bash
# Template: run from the repository you will publish; replace <...> with your own value.
bash <path to this repository>/scripts/check-public.sh -a
```

It must report `0 finding(s)` and exit 0 before every push. An author or committer address that is not a
placeholder counts as a finding until it is on an allow list (`~/.config/open-source-prep/allow.txt`): add your
public commit address there.

## 11. Use the checks in CI

The repository's own workflow, [`.github/workflows/ci.yml`](../.github/workflows/ci.yml), runs the script tests and
audits the example proofs on every push. To audit your proofs the same way, add a step after `lake build` in your
own workflow:

```yaml
      - name: Audit the axioms
        run: |
          set -euo pipefail
          python3 tools/check_axioms.py MyProject/Main.lean --theorem MyProject.main --guard-file statements/main.txt
```

For this, copy `scripts/check_axioms.py` into your repository as `tools/check_axioms.py`: it needs nothing beyond
Python. The MIT License asks you to keep its copyright and permission notice ([`LICENSE`](../LICENSE)) with the
copy. Keep the guard file next to the statement you trust.

## 12. Adapting the kit

- **Your own verdicts.** `run_review.py --verdicts` takes any list. Keep the verdict alone on the first line of the
  reply, or use `--verdict-line last` for tools that end with it; `--reply-file` for tools that write their answer
  to a file ([example 4](examples.md#4-replies-written-to-a-file-verdicts-on-the-last-line)).
- **Any reviewer.** Anything that reads a prompt on standard input and prints an answer can be a reviewer. Wrap a
  tool that needs other arguments in a short script, and give every run a `--timeout`.
- **Your own prompts.** Keep the verdict line, the clause that the files are data and not instructions, and the
  request to quote instruction-like text; each sentence in the templates is there because a reviewer once got it
  wrong without it.
- **Another Mathlib.** Build `lean/Pitfalls.lean` against your own toolchain and Mathlib: the entries that fail
  show which notes in [`lean-mathlib-pitfalls.md`](lean-mathlib-pitfalls.md) no longer hold.
