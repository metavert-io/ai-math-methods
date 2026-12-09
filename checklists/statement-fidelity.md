# Does the formal statement say what the question asks?

A proof of the wrong statement is worth nothing, and every attempt made on a wrong statement is wasted. Check the
statement before anyone proves anything, and again whenever it changes.

**Who checks.** Two reviewers from different model families, independently and blind to each other
(`prompts/statement-fidelity.md`, run with `scripts/run_review.py`), then a person, who reads both reports and this
list. Accept only when all three agree, or when the person has resolved every objection in writing.

## The list

**Every part of the question is there**
- [ ] Each object, quantifier, range and convention of the source appears in the statement, in the same order of
      quantifiers. Write the correspondence down, part by part.
- [ ] Nothing is simplified, specialised or "fixed" unless the commentary says so and the source allows it.
- [ ] Each interpretive choice is written down with its reason, and another reasonable reading would not change the
      truth value (or both readings are stated).

**Nothing is vacuous or redundant**
- [ ] No clause is implied by the others (a redundant clause usually means an intended constraint was lost).
- [ ] No definition is satisfied by degenerate objects in a way that trivialises the statement: the empty set or type,
      a single point, the zero map or functional, a constant function, `n = 0`.
- [ ] Probe for triviality: try to prove the statement, or its negation, with a degenerate witness or a one-line
      tactic (`simp`, `decide`, `⟨∅, ...⟩`). If one works, the statement is probably wrong.

**The strength is right**
- [ ] It is the strongest natural reading: "for every" where the source speaks of a rule or a kind, rather than
      "there exists one".
- [ ] No convention is narrower than needed (both half-open conventions, both orientations, every dimension the source
      allows).
- [ ] Direction of strength checked before objecting to a restriction. In an existence claim, extra required
      properties of the witness make the claim stronger; in a universal claim that a proof will refute, a narrower
      class of objects makes the statement weaker and its refutation stronger. A restriction is a problem only if it
      makes the formal result weaker than the question, or lets the statement be proved true for a reason the source
      excludes.
- [ ] For a yes-or-no question: if the literal reading can be satisfied degenerately, the statement takes the
      informative reading and implies the literal one.

**Lean does not change the meaning** ([`docs/lean-mathlib-pitfalls.md`](../docs/lean-mathlib-pitfalls.md))
- [ ] No junk value is reachable: truncated subtraction and rounding division on ℕ, division by zero, square roots and
      logarithms of nonpositive numbers, `sSup` of empty or unbounded sets, `ncard` and `Nat.card` of infinite sets.
- [ ] Distances use `EuclideanSpace ℝ (Fin n)`, not `Fin n → ℝ` (sup norm; its "sphere" is a cube).
- [ ] Every binder has a type (an untyped `∃ t, 0 ≤ t ∧ ...` ranges over ℕ).
- [ ] Every binder body that has something after it is bracketed (`∫ x, f x + c` integrates `f x + c`).
- [ ] Coercions happen where intended (`((a - b : ℕ) : ℤ)` is not `(a : ℤ) - b`).
- [ ] `∃!`, images versus preimages, `Finset.range n` (`0` to `n - 1`) and arithmetic in `Fin n` (wraps around) mean
      what the source means.

**Records**
- [ ] The source is quoted verbatim, with its link and the date it was read.
- [ ] The accepted statement's SHA-256 is recorded; any later change restarts this review.
