# Changelog

All notable changes to this project are listed here. Versions follow [Semantic Versioning](https://semver.org/).

## 1.0.0 (2026-12-09)

First public release, under the MIT License.

- **Checklists**: the claim gate (what must hold before anything is called proved, and the wording for each level of
  evidence); "is it really still open?" (prior work, including unmerged pull requests, repositories sorted by update
  and Zenodo searches by the literature's names); statement fidelity; and hygiene for anything sent to an outside
  model.
- **Prompt templates** for blind review: statement fidelity, the technicality check (GENUINE, WEAK-BUT-HONEST,
  DEGENERATE, MISPRINT), referee report, final check and prior-work search.
- **Scripts** (Python standard library and Bash): `scrub_check.py`, `make_packet.py`, `run_review.py`,
  `merge_verdicts.py`, `check_axioms.py`, `timestamp_manifest.py`, `timestamp.sh` and `check-public.sh`, with 37
  tests that need no network, model or Lean.
- **Documentation**: a usage guide, a reference to every script, record format and Lean declaration, worked
  examples, the method, blind multi-model refereeing, priority timestamps, and Lean and Mathlib pitfalls for proof
  agents.
- **Lean**: `lean/Pitfalls.lean` checks every pitfall that Lean can check, pinned to Lean v4.33.1 and Mathlib v4.33.1;
  the toy problem in `examples/toy/` has a mis-stated statement, a kernel-checked disproof that wins on a
  technicality, a faithful statement, its proof, an unfinished proof and filled-in prompts.
- **CI**: the tests on Python 3.9 and 3.13, shell checks, the Lean build and the axiom audits of the example proofs.
