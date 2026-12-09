# Examples

- [`toy/`](toy/): an invented problem for the quick start in the main README.
  - `source.md`: the question. Is the sum of a finite set of positive integers at least its size?
  - `statement-v1.lean`: a formal statement that drops "positive".
  - `disproof-v1.lean`: a kernel-checked disproof of version 1 using the set `{0}`. Correct, and no answer to the
    question: the technicality check calls it DEGENERATE.
  - `statement.lean`, `proof.lean`: the faithful statement and its proof (standard axioms only).
  - `proof-with-sorry.lean`: an unfinished proof that compiles with a warning; `scripts/check_axioms.py` rejects it.
  - `notes.md`: the author's notes, with two planted leaks for the scrub to find. Never send such a file out.
  - `fidelity-prompt.md`, `technicality-prompt.md`: the templates `prompts/statement-fidelity.md` and
    `prompts/technicality-check.md`, filled in for this problem.
- `terms.example.txt`: a sample private-term list for `scripts/scrub_check.py` and `scripts/make_packet.py`. Keep your
  real list outside every repository.
- `fake_reviewer.py`: a stand-in for a model's command-line tool. It prints a canned verdict, so the review scripts
  can be tried without a model or a network.

The README's quick start walks through the toy problem; [`docs/examples.md`](../docs/examples.md) has more worked
examples, all on these files.
