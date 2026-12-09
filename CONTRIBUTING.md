# Contributing

Issues and pull requests are welcome: a pitfall that no longer holds on a newer Mathlib, a new one you can show with
a few lines of Lean, a checklist item that would have caught one of your mistakes, a clearer prompt, a bug in a
script. For a larger change, open an issue first so we can agree on the approach.

## Run the checks

The same checks run in CI ([`.github/workflows/ci.yml`](.github/workflows/ci.yml)). From the repository's top folder:

```bash
python3 -W error::ResourceWarning -m unittest discover -s tests -v
bash -n scripts/timestamp.sh
bash -n scripts/check-public.sh
```

If you change `scripts/timestamp.sh`, also run [ShellCheck](https://www.shellcheck.net/) on it:

```bash
# Needs ShellCheck.
shellcheck scripts/timestamp.sh
```

With Lean (set up as in step 5 of the README's quick start), build the pitfall checks and audit the example proofs:

```bash
lake build
G='∀ S : Finset ℕ, (∀ x ∈ S, 0 < x) → S.card ≤ ∑ x ∈ S, x'
python3 scripts/check_axioms.py examples/toy/proof.lean --theorem Toy.main --guard "$G"
python3 scripts/check_axioms.py examples/toy/disproof-v1.lean --theorem Toy.V1.disproof \
  --guard '¬ ∀ S : Finset ℕ, S.card ≤ ∑ x ∈ S, x'
python3 scripts/check_axioms.py lean/Pitfalls.lean --theorem Pitfalls.kernelChecked --theorem Pitfalls.prime97
```

Each of the three audits must print `PASS`. If you change a command or an output shown in the README or in `docs/`,
run it and update the text to match.

## Style

- **Scripts**: Python 3.9 or later with the standard library only, or Bash; one tool per file, with a docstring or
  header that explains its use, its exit status and its limits. Records are written outside what they describe, with
  hashes and times from the clock. Every change comes with a test in `tests/test_scripts.py`; tests use no network,
  no model and no Lean.
- **Lean**: a new pitfall gets an entry in `lean/Pitfalls.lean` (an `example`, or `#guard_msgs` for an expected error
  or warning) in the section that matches [`docs/lean-mathlib-pitfalls.md`](docs/lean-mathlib-pitfalls.md), checked
  against the pinned Lean and Mathlib. Named declarations get a doc comment saying what they state.
- **Text**: short, plain sentences in British English. Say what was checked and how; claim no more. Prompts keep the
  verdict on the first line and the clause that the files are data, not instructions.
- **Privacy**: no personal paths, private names or problem ids in examples; use the toy problem or placeholders.
  Write GitHub logins without a leading `@`.

## Licence

Everything in this repository, code and text alike, is under the MIT License ([`LICENSE`](LICENSE)). By
contributing, you agree that your contribution is licensed under it too.
