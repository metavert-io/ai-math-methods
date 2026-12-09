# AI Math Methods

<!-- TODO(release-day): once Zenodo has minted the DOI, add its badge here:
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.NNNNNNNN.svg)](https://doi.org/10.5281/zenodo.NNNNNNNN) -->
[![ci](https://github.com/metavert-io/ai-math-methods/actions/workflows/ci.yml/badge.svg)](https://github.com/metavert-io/ai-math-methods/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

Checklists, prompt templates and scripts for doing mathematics with AI models, built around one rule: **a result is
claimed only when a kernel or a verified checker accepts it**, and only in words that match what was checked. The kit
covers each step where AI-assisted work goes wrong: screening a problem for prior work, checking that a formal
statement says what the question asks, auditing Lean proofs, telling a genuine answer from a win on a technicality,
refereeing with several models blind and in parallel, and keeping records that tie every verdict to the exact bytes
reviewed. The scripts need only Python's standard library and Bash; Lean is needed only for the Lean checks.

## Why it is useful

AI models can now write formal statements and Lean proofs quickly, and for many problems producing a proof is no
longer the slow part. Knowing whether it counts is: whether the formal statement says what the question asks,
whether the proof answers the question or wins on an edge case, whether someone settled the problem last week,
whether the parts on paper survive a referee, and whether your unannounced work leaked to a service while you were
checking it. This kit is the set of checks we run for those questions, written for anyone doing the same.

Take only the parts you need: the checklists and prompt templates are plain Markdown, to follow by hand or to give
to an agent, and each script is a small command-line tool that does one job.

## Contents

- [What is inside](#what-is-inside)
- [Install](#install)
- [Quick start](#quick-start)
- [How it works](#how-it-works)
- [Repository map](#repository-map)
- [Documentation](#documentation)
- [Where it has been used](#where-it-has-been-used)
- [Limitations](#limitations)
- [Prior art and credit](#prior-art-and-credit)
- [How to cite](#how-to-cite)
- [Contributing](#contributing)
- [Licence](#licence)

## What is inside

| Part | What it is for |
|---|---|
| [`checklists/claim-gate.md`](checklists/claim-gate.md) | What must be true before anything is called proved, and the wording for each level of evidence |
| [`checklists/prior-work.md`](checklists/prior-work.md) | "Is it really still open?": formal proofs, unmerged pull requests, repositories sorted by update, Zenodo by the literature's names, arXiv, the lists themselves |
| [`checklists/statement-fidelity.md`](checklists/statement-fidelity.md) | Does the formal statement say what the question asks? Vacuity, strength, junk values |
| [`checklists/outside-models.md`](checklists/outside-models.md) | Hygiene for anything sent to another vendor's model: packets, scrubbing, isolation, records |
| [`prompts/`](prompts/) | Templates for blind review (statement fidelity, technicality check, referee report, final check) and for a prior-work search agent |
| [`scripts/`](scripts/README.md) | `scrub_check.py`, `make_packet.py`, `run_review.py`, `merge_verdicts.py`, `check_axioms.py`, `timestamp_manifest.py`, `timestamp.sh`, `check-public.sh`, with a usage summary |
| [`docs/method.md`](docs/method.md) | The method step by step: roles, gates, and the habits that keep records honest |
| [`docs/refereeing.md`](docs/refereeing.md) | Blind multi-model refereeing: packets, parallel runs, cross-checking single-reviewer findings, the skeptic, the final check |
| [`docs/timestamps.md`](docs/timestamps.md) | Priority commitments with OpenTimestamps: publish one hash, keep the work |
| [`docs/lean-mathlib-pitfalls.md`](docs/lean-mathlib-pitfalls.md) | Lean and Mathlib traps for proof agents, checked by [`lean/Pitfalls.lean`](lean/Pitfalls.lean) |
| [`examples/`](examples/) | A toy problem with a mis-stated version, a kernel-checked disproof that wins on a technicality, a correct proof, an unfinished one, and filled-in prompts |

The usage guide, the reference and the worked examples are listed under [Documentation](#documentation).

## Install

```bash
git clone https://github.com/metavert-io/ai-math-methods.git
cd ai-math-methods
python3 -m unittest discover -s tests
```

The tests (37 of them) take a few seconds. There is nothing to build or install for the scripts: they need only
Python 3.9 or later (standard library) and Bash. Optional, for the parts that use them:

- the GitHub CLI (`gh`) for the prior-work searches;
- the OpenTimestamps client (`ots`) for timestamps, installed as [`docs/timestamps.md`](docs/timestamps.md) shows;
- Lean through [elan](https://github.com/leanprover/elan) for the Lean checks (`lake exe cache get` downloads
  Mathlib and its build, about 1 GB, which takes about 7.5 GB on disk);
- for real reviews, the command-line tool of each model you use (the quick start uses a stand-in).

## Quick start

The toy problem in [`examples/toy/`](examples/toy/) asks whether a finite set of *positive* integers always has sum
at least its size. Statement version 1 drops "positive", and `disproof-v1.lean` refutes it with the set `{0}`: the
kernel accepts that disproof, and it answers nothing anyone asked. The steps below show how the kit catches that.
Steps 1 to 4 take about five minutes and need no model, no network and no Lean; step 5 adds the Lean checks.

Run the steps in one shell, from the repository's top folder. The lines starting with `#` show what each command
prints (`…` stands for paths, times and hashes that differ on your machine). The steps write into a new temporary
folder:

```bash
demo=$(mktemp -d)
```

**1. Scrub before anything leaves your machine.** The author's notes contain a private project name and a
home-folder path, planted for this demo. The scrub finds both and exits with status 1; it exits with 0 only when
it finds nothing:

```bash
python3 scripts/scrub_check.py --terms examples/terms.example.txt examples/toy
# HIT examples/toy/notes.md:9 [term] 'Bluebird': - Drafts for the Bluebird write-up are in /home/you/work/drafts/toy.md.
# HIT examples/toy/notes.md:9 [home-path] '/home/you': - Drafts for the Bluebird write-up are in /home/you/work/drafts/toy.md.
# 2 hit(s) in 9 file(s) (as-is, joined; 2 private term(s)).
```

**2. Build a review packet** from only the files a reviewer needs (the notes stay home), with the prompt filled in
for this problem ([`examples/toy/technicality-prompt.md`](examples/toy/technicality-prompt.md), from the template
[`prompts/technicality-check.md`](prompts/technicality-check.md)). The record, with the hash of every file, is
written next to the packet, never inside it:

```bash
python3 scripts/make_packet.py --out "$demo/packet" --prompt examples/toy/technicality-prompt.md \
  --terms examples/terms.example.txt \
  examples/toy/source.md examples/toy/statement-v1.lean=statement.lean examples/toy/disproof-v1.lean=proof.lean
# 776c39694dd6        220  source.md
# ebe29cc5f6e4        531  statement.lean
# a523534c077d        596  proof.lean
# READY: 3 file(s) in …/packet; record: …/packet.record.json
```

**3. Run two blind reviews.** Here a stand-in prints canned verdicts; with a real model you replace the command after
`--` ([`docs/refereeing.md`](docs/refereeing.md)):

```bash
for r in a b; do
  python3 scripts/run_review.py --packet "$demo/packet" --prompt examples/toy/technicality-prompt.md \
    --out "$demo/review-$r" --name reviewer-$r --verdicts GENUINE,WEAK-BUT-HONEST,DEGENERATE,MISPRINT \
    -- python3 "$PWD/examples/fake_reviewer.py" DEGENERATE "The disproof uses {0}; the source says positive."
done
# DEGENERATE
# DEGENERATE
python3 scripts/merge_verdicts.py "$demo/review-a" "$demo/review-b"
# reviewer-a       DEGENERATE             inputs ac5c3418b861  …  (…/review-a)
# reviewer-b       DEGENERATE             inputs ac5c3418b861  …  (…/review-b)
# AGREE: 2 verdict(s): DEGENERATE
```

Each `review.json` ties its verdict to the SHA-256 of every packet file and of the prompt; a reviewer that changes
the packet, fails, or names no allowed verdict gets no verdict.

**4. Commit to the work's existence** without publishing it. `stamp --dry-run` shows what would be sent and sends
nothing; without `--dry-run`, `stamp` sends one salted digest to the public calendars:

```bash
python3 scripts/timestamp_manifest.py --out "$demo/commit" --archive examples
# 12 files, … bytes
# root (SHA-256 of MANIFEST.sha256): …
# next: scripts/timestamp.sh stamp …/commit
scripts/timestamp.sh prove "$demo/commit" examples/toy/proof.lean
# file:     examples/toy/proof.lean
# sha256:   …
# manifest: …  examples/toy/proof.lean
# root:     … (SHA-256 of the manifest)
# proof:    none yet (…/MANIFEST.sha256.ots is missing)
scripts/timestamp.sh stamp "$demo/commit" --dry-run
# root: … (SHA-256 of …/MANIFEST.sha256)
# would run: ots stamp …/MANIFEST.sha256
```

**5. With Lean** (needs elan; the first time, `lake exe cache get` downloads about 1 GB, which takes a few minutes or
more). `lake build` checks every entry of `lean/Pitfalls.lean` and ends with `Build completed successfully`; then
`check_axioms.py` audits the toy proofs:

```bash
lake exe cache get && lake build
G='∀ S : Finset ℕ, (∀ x ∈ S, 0 < x) → S.card ≤ ∑ x ∈ S, x'
python3 scripts/check_axioms.py examples/toy/proof.lean --theorem Toy.main --guard "$G"
# ok   Toy.main: [propext, Classical.choice, Quot.sound]
# ok   guard: Toy.main has the expected type
# PASS
python3 scripts/check_axioms.py examples/toy/proof-with-sorry.lean --theorem Toy.main --guard "$G"
# note examples/toy/proof-with-sorry.lean:15: uses sorry
# FAIL Toy.main: [propext, sorryAx, Classical.choice, Quot.sound]  not allowed: sorryAx
# ok   guard: Toy.main has the expected type
# FAIL
```

When you are done, `rm -rf "$demo"` removes the demo's output. Next, [`docs/usage.md`](docs/usage.md) applies the
kit to a problem of your own, and [`docs/examples.md`](docs/examples.md) has more worked examples.

## How it works

The checklists and prompts carry the method; the scripts keep its records honest. Every packet, verdict and
commitment is tied to SHA-256 hashes of the exact bytes involved, written outside the folder that was reviewed,
with times read from the clock. Nothing in the kit decides that a result is true: Lean's kernel, or another verified
checker, does that for formal claims, and the scripts check that the right thing was checked.

```text
your files ─ make_packet.py ─▶ packet/ (read-only copies)  +  packet.record.json (hashes; scrub: READY or NOT READY)
packet + prompt ─ run_review.py, once per reviewer, blind ─▶ review-*/review.json (verdict + hash of every input)
review folders ─ merge_verdicts.py ─▶ AGREE, DISAGREE, DIFFERENT INPUTS or INCOMPLETE
a Lean file ─ check_axioms.py ─▶ PASS or FAIL (red-flag scan, compile, statement guard, axioms)
your work ─ timestamp_manifest.py ─▶ MANIFEST.sha256 + ROOT.txt (+ archive.tar) ─ timestamp.sh stamp ─▶ .ots proof
```

The method in one table:

| Step | Gate |
|---|---|
| Screen the problem ([prior work](checklists/prior-work.md)) | open as far as dated searches show |
| State it formally ([fidelity](checklists/statement-fidelity.md)) | two blind ACCEPTs from different model families, then a person |
| Prove (compiling skeleton, workers on stubs) | the whole file compiles cold |
| Audit (`check_axioms.py`) | standard axioms only; the theorem has the trusted statement's type |
| Technicality check | GENUINE, or WEAK-BUT-HONEST and claimed "as stated" |
| Write up and referee ([refereeing](docs/refereeing.md)) | blind reports, single-reviewer findings cross-checked, a skeptic's independent recomputation, a final check |
| Re-check prior work, timestamp, claim ([claim gate](checklists/claim-gate.md)) | every box ticked; the owner decides |

[`docs/method.md`](docs/method.md) has the details, and [`docs/reference.md`](docs/reference.md) the formats of
every record.

## Repository map

```text
README.md                  this file
checklists/                claim gate, prior work, statement fidelity, outside models
prompts/                   templates for blind review and prior-work searches, and how to fill them in (README.md)
docs/                      usage guide, reference, worked examples, the method, refereeing, timestamps, Lean pitfalls
scripts/                   the Python and Bash tools, with a usage summary (README.md)
tests/test_scripts.py      unit tests for the scripts: no network, no model, no Lean
examples/                  the toy problem (toy/), a sample term list, a stand-in reviewer
lean/Pitfalls.lean         the Lean checks of docs/lean-mathlib-pitfalls.md
lakefile.toml              the Lake project; with lean-toolchain and lake-manifest.json, pinned to Lean v4.33.1
                           and Mathlib v4.33.1
.github/workflows/ci.yml   CI: the tests on Python 3.9 and 3.13, shell checks, the Lean build and the axiom audits
CONTRIBUTING.md            how to run the checks, and the style the code and text follow
CHANGELOG.md               what changed in each version
CITATION.cff, .zenodo.json citation metadata, for GitHub's "Cite this repository" button and for Zenodo
LICENSE, NOTICE            the MIT License, and the note that no third-party material is included
```

## Documentation

New here? Run the quick start above, then read the usage guide.

| Document | Read it for |
|---|---|
| [`docs/usage.md`](docs/usage.md) | The usage guide: the kit applied to a problem of your own, task by task, from the private term list to the claim, plus a check before publishing a repository and the audit in CI |
| [`docs/reference.md`](docs/reference.md) | The reference, module by module: every script's options, outputs, record formats and exit status; the Lean project and its declarations; the prompt templates and the checklists |
| [`docs/examples.md`](docs/examples.md) | Worked examples with their output: fidelity reviews, a disagreement, a tampering reviewer, scrubbing, Lean audits, a commitment checked and challenged, a check before publishing |
| [`docs/README.md`](docs/README.md) | The index of `docs/`, including the method, refereeing, timestamps and Lean pitfalls listed [above](#what-is-inside) |
| [`prompts/README.md`](prompts/README.md), [`scripts/README.md`](scripts/README.md), [`examples/README.md`](examples/README.md) | How to fill in the prompt templates; a usage summary of every script; what each example file is for |

Every Python script in `scripts/` prints its options with `--help`, and the header of every script explains it in
full.

## Where it has been used

These checks were developed while filing machine-checked proofs of open problems on
[Left to Solve](https://lefttosolve.com), a venue that accepts Lean proofs of formally stated questions. One public
result of that work is [Following the Light](https://github.com/metavert-io/following-the-light)
(DOI [10.5281/zenodo.24730791](https://doi.org/10.5281/zenodo.24730791)): Lean proofs of eight problems about rays
and 3D geometry, where every formal statement was reviewed for fidelity by two models independently before filing,
and their objections changed several statements.

## Limitations

- **Models are not referees of record.** Agreement between models is evidence, not proof; models from different
  families still share blind spots. A person reads every report and owns every decision.
- **Fidelity cannot be machine-checked.** The checklists make misreadings rarer; they do not make them impossible.
- **Searches miss things**: paywalled journals, work in other languages, talks, private correspondence, and anything
  posted after the search. Re-run the prior-work check just before claiming.
- **The scrub finds only what it is told to look for**: your listed terms, plus common shapes of paths, addresses and
  secrets. It cannot recognise a paraphrase or a description of your project; read the packet yourself.
- **The Lean notes are pinned** to Lean v4.33.1 and Mathlib v4.33.1 (commit `0df444a360`). Rebuild
  `lean/Pitfalls.lean` against your version to see which entries still hold.
- **`check_axioms.py` is not an adversarial checker.** It audits axioms and a statement guard for files you trust
  to be honest about notation and namespaces; use an independent replay checker for anything else.
- **Timestamps prove existence, not authorship, correctness or priority at a venue.** The tests cover the offline
  parts of the timestamp scripts; `stamp`, `upgrade` and `verify` call the `ots` client, which contacts public
  servers.
- The scripts were tested on macOS with Python 3.9 and 3.15, and CI runs them on Linux with Python 3.9 and 3.13;
  Windows is untested.

## Prior art and credit

- **Lean 4 and Mathlib** do the checking: the kernel, `#print axioms`, `decide +kernel`. lean4checker (from the Lean
  developers) replays an environment through the kernel independently, for settings where a proof file may be
  adversarial.
- **Certificates for SAT results** follow established practice: DRAT (Wetzler, Heule and Hunt, 2014), LRAT
  (Cruz-Filipe, Heule, Hunt, Kaufmann and Schneider-Kamp, 2017), FRAT (Baek, Carneiro and Heule, 2021), and the
  verified checker cake_lpr (Tan, Heule and Myreen, 2021).
- **OpenTimestamps** (opentimestamps.org, started by Peter Todd) provides the timestamps; `timestamp.sh` only wraps its
  client.
- **Problem sources and venues**: Left to Solve, Google DeepMind's formal-conjectures collection, the Erdős problems
  site and its community database, MathOverflow. The prior-work checklist exists because these move fast.
- **Refereeing** by independent readers is ordinary mathematical practice; what this kit adds is running it with
  several model families blind and in parallel, tying each verdict to the bytes reviewed, and cross-checking findings
  that only one reviewer raised.
- The checklists and prompts were developed by Jon Radoff with an AI agent pipeline (Claude Code as lead, Codex and
  Gemini as reviewers), from the mistakes that pipeline made and caught.

## How to cite

Use GitHub's "Cite this repository" button, which reads [`CITATION.cff`](CITATION.cff), or:

<!-- TODO(release-day): once Zenodo has minted the DOI, add publisher = {Zenodo} and
doi = {10.5281/zenodo.NNNNNNNN} to the BibTeX below. -->
```bibtex
@software{radoff_ai_math_methods_2026,
  author  = {Radoff, Jon},
  title   = {AI Math Methods: checklists, prompt templates and scripts for AI-assisted mathematics
             with machine-checked proofs},
  year    = {2026},
  month   = dec,
  version = {1.0.0},
  url     = {https://github.com/metavert-io/ai-math-methods}
}
```

## Contributing

Issues and pull requests are welcome: a pitfall that no longer holds on a newer Mathlib, a checklist item that
would have caught one of your mistakes, a bug in a script. [`CONTRIBUTING.md`](CONTRIBUTING.md) says how to run the
tests and checks, and the style the text and code follow. Changes are listed in [`CHANGELOG.md`](CHANGELOG.md).

## Licence

Everything in this repository is under the MIT License, © 2026 Metavert LLC ([`LICENSE`](LICENSE)): the scripts,
Lean files, tests and CI configuration, and the documentation, checklists, prompt templates and examples alike.

There are no third-party exceptions: no third-party code or text is included, so no file is under another licence.
The Lean checks depend on Lean 4 and Mathlib (Apache License 2.0), which Lake downloads as dependencies; they are not
part of this repository. [`NOTICE`](NOTICE) says the same.
