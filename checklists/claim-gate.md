# Before you say "proved"

The claim gate. A result is claimed only when a kernel or a verified checker accepts it, and only in words that
match what was checked. Run this list before anything is filed, posted, sent or announced.

## 1. The checker accepted it

**Lean**
- [ ] The whole file compiles cold, from a clean checkout, with the pinned toolchain and Mathlib (record both).
- [ ] No errors; every warning read (deprecations fixed if the venue rejects them).
- [ ] `#print axioms` of every claimed theorem lists only `propext`, `Classical.choice` and `Quot.sound`. No
      `sorryAx`, no axiom added by `native_decide`, no axiom of your own (`scripts/check_axioms.py`).
- [ ] No `set_option debug.skipKernelTC` or other `debug.` options; anything that defines syntax, elaborators or runs
      metaprograms has been read by a person (the scan in `scripts/check_axioms.py` lists them).
- [ ] The theorem has exactly the type of the trusted statement: a guard (`example : <statement> := <theorem>`)
      compiles, with the statement copied from the file you trust, not from the proof file.
- [ ] Where the stakes are high or the file comes from someone else: replay the environment with an independent
      checker such as lean4checker.

**SAT and other solver results**
- [ ] The solver's answer comes with a certificate (an LRAT, DRAT or FRAT proof for UNSAT; the assignment for SAT).
- [ ] The certificate was checked by a verified checker (for example cake_lpr) or replayed in a proof assistant's
      kernel, not only by the solver or an unverified checker.
- [ ] The encoding is part of what you trust: the formula is bound to the mathematical statement, by a verified
      encoder or by a reviewed generator plus an independent re-encoding that gives the same formula.

**Computations**
- [ ] Exact arithmetic (integers, rationals) or interval arithmetic with rigorous rounding; no floating point in
      anything claimed.
- [ ] An independent re-implementation, written from the definitions and not from the first program, gives the same
      answer.

## 2. It answers the question

- [ ] The formal statement passed a fidelity review: two independent reviews from different model families, then a
      person ([`statement-fidelity.md`](statement-fidelity.md), `prompts/statement-fidelity.md`).
- [ ] If you proved someone else's statement: the technicality check (`prompts/technicality-check.md`) says GENUINE,
      or WEAK-BUT-HONEST and your claim says "as stated". DEGENERATE and MISPRINT results are not claimed as answers.

## 3. It is new, or credited

- [ ] The prior-work check ([`prior-work.md`](prior-work.md)) was run before the work started **and again just
      before this claim**, with the date of every search recorded.
- [ ] Everyone whose work you build on is credited: the statement's author, earlier partial results, tools and data.

## 4. The parts on paper were refereed

- [ ] Every step that is not machine-checked is marked as on paper.
- [ ] Blind referee reports from at least two model families ([`docs/refereeing.md`](../docs/refereeing.md)), the
      fixes made, and a final check of the revision.
- [ ] Any numerical claim in the text was recomputed by someone other than its author.

## 5. The claim says exactly what was checked

Use one of these levels, and never a higher one in a summary, a title or a post than in the body:

| Level | Wording | Requires |
|---|---|---|
| Proved (formal) | "proved in Lean; the kernel accepts it with the standard axioms" | section 1, Lean |
| Certified computation | "verified by <checker> from a certificate" | section 1, SAT or computations |
| Proved on paper | "proof on paper, refereed by ...; not machine-checked" | section 4 |
| Evidence | "checked numerically up to ...; no proof" | the computation, recorded |
| Conjecture | "we conjecture ..." | nothing; say why you believe it |

A result proved "as stated" for a statement narrower than the question is reported with those words.

## 6. Records

- [ ] The SHA-256 of every file the claim rests on, and the toolchain versions, are recorded.
- [ ] Every time in a record was read from the clock (`date -u`), never typed by hand.
- [ ] Optional, before anything leaves your machine: a priority timestamp of the work
      ([`docs/timestamps.md`](../docs/timestamps.md)).
- [ ] Anything sent to an outside model went through [`outside-models.md`](outside-models.md).
