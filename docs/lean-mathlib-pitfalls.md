# Lean and Mathlib pitfalls for proof agents

Things that cost AI provers (and people) time, or that make a formal statement say something other than what
its author meant. Paste the relevant entries into a prover's or a statement reviewer's prompt.

Sections 1 to 11 are checked by [`lean/Pitfalls.lean`](../lean/Pitfalls.lean), which `lake build` compiles
against **Lean v4.33.1 and Mathlib v4.33.1 (commit `0df444a360`)**: every example there must elaborate, and every
`#guard_msgs` must see exactly the error or warning written above it. Names move fast in Mathlib; build the file
against your own pin to see which entries still hold. Sections 12 and 13 are observations and working habits that a
build cannot check; treat their numbers as rough.

## 1. Junk values

Lean's functions are total, so they return something where mathematics would say "undefined". A statement that
reaches one of these values usually says something its author did not mean.

| Expression | Value | Note |
|---|---|---|
| `(5 : ℕ) - 7` | `0` | truncated subtraction: `n - 1` with `n = 0` is `0` |
| `(7 : ℕ) / 2` | `3` | division rounds down |
| `((3 - 5 : ℕ) : ℤ)` vs `((3 : ℕ) : ℤ) - 5` | `0` vs `-2` | where the cast happens matters |
| `(-7 : ℤ) / 2`, `(-7 : ℤ) % 2` | `-4`, `1` | integer division keeps the remainder nonnegative |
| `(1 : ℝ) / 0`, `(0 : ℝ)⁻¹` | `0` | |
| `Real.sqrt (-1)` | `0` | |
| `Real.log 0`, `Real.log (-2)` | `0`, `Real.log 2` | |
| `sSup (∅ : Set ℝ)`, `sSup (Set.univ : Set ℝ)` | `0` | also for any set that is not bounded above |
| `(Set.univ : Set ℕ).ncard`, `Nat.card ℕ` | `0` | `ncard` and `Nat.card` are `0` on infinite sets; `encard` gives `⊤` |
| `(3 : Fin 4) + 1` | `0` | arithmetic in `Fin n` wraps around |

A cardinality condition written with `ncard` (for example `S.ncard ≤ k`) is satisfied by every infinite set. Use
`encard`, or require `S.Finite`.

## 2. How far a binder reaches

| You write | Lean reads |
|---|---|
| `∑ i ∈ s, f i + c` | `(∑ i ∈ s, f i) + c` |
| `∑ i ∈ s, f i * c`, `∏ i ∈ s, f i * c` | `∑ i ∈ s, (f i * c)`, `∏ i ∈ s, (f i * c)` |
| `∫ x, f x + c`, `∫ x in a..b, f x + c` | `∫ x, (f x + c)`, `∫ x in a..b, (f x + c)` |
| `⨆ x ∈ s, x + c` | `⨆ x ∈ s, (x + c)` |
| `∀ x, p x ∧ q` | `∀ x, (p x ∧ q)` |

The body of a big sum or product is parsed at precedence 67, so `+` (precedence 65) ends it and `*` (70) does not.
The bodies of integrals, suprema and quantifiers take in a trailing `+ c`. Bracket the body whenever something follows
it, above all in skeleton lemmas that workers will prove: a misparsed stub is a false lemma, and every worker given it
wastes its time.

## 3. Elaboration defaults

A binder without a type, whose type is fixed only by numerals, becomes `ℕ`. `∃ t, 0 ≤ t ∧ X + t • d ∈ S` therefore
quantifies over natural numbers (ℕ acts on every additive group), and this "ray" only visits whole multiples of `d`.
Write `∃ t : ℝ` and `∀ s : ℝ` in every statement about rays, segments and scalings.

## 4. Norms

- `Fin n → ℝ` carries the **sup norm**: its `Metric.sphere 0 1` is the surface of a cube, and `‖x - y‖` is not the
  Euclidean distance. Use `EuclideanSpace ℝ (Fin n)` (with `EuclideanSpace.norm_eq`) when distances or angles
  matter, or work in `Fin n → ℝ` with dot products (`x ⬝ᵥ x = 1` for the unit sphere).
- `pi_norm_const`: the sup norm of a constant function is the norm of the constant.

## 5. Definitions that degenerate objects satisfy

- `IsExposed 𝕜 A B` allows the zero functional, so every set is an exposed subset of itself (`IsExposed.refl`).
  A statement that wants a proper exposed face must say so.
- More generally, ask of every definition in a statement: does the empty set, a single point, the zero map, a
  constant function or `n = 0` satisfy it? If so, check that the statement still means what its source means
  ([`checklists/statement-fidelity.md`](../checklists/statement-fidelity.md)).

## 6. Instances, notation and computability

- Sums of sets (`A + B`, `A + segment ℝ 0 w`) need `open scoped Pointwise`.
- The cross product `a ⨯₃ b` is notation scoped in `Matrix` (`open Matrix`, which also gives `⬝ᵥ`).
- `SimpleGraph`'s `symm` and `loopless` fields are classes (`Std.Symm`, `Std.Irrefl`): write
  `symm := ⟨fun _ _ h => ...⟩` and `loopless := ⟨fun _ h => ...⟩`. Plain lambdas do not elaborate.
- A `def` that branches on equality of real numbers (`if x = 0 then ...`) must be `noncomputable`.

## 7. Options and doc comments

`set_option maxHeartbeats N in` goes before the doc comment; the doc comment must sit directly on its declaration.
The other order is a parse error.

## 8. Computing in the kernel

- `decide +kernel` evaluates in the kernel and adds no axiom beyond the standard ones. `native_decide` trusts
  compiled code and adds an axiom of its own (in Lean v4.33.1 one named `<theorem>._native.native_decide.ax_…`;
  older versions show `Lean.ofReduceBool`); many venues reject it. `decide +kernel` proves, for example,
  `Nat.Prime 97`.
- `decide +kernel` on the equality of two lists of about 12,000 elements fails with "(kernel) deep recursion
  detected". Prove `(a == b) = true := by decide +kernel` and conclude with `eq_of_beq`, which compares element by
  element.
- Instance search for `Decidable` can fail on one nested proposition with many implications and bounded
  quantifiers (it does for a chain of eight hypotheses over three bounded variables). Write one definition per
  level of the search, give each its own instance with `inferInstanceAs`, and prove the unfolded statement; or
  quantify over `Fin n` instead of `∀ c, c < n → ...`.

## 9. Renamed and deprecated names (Mathlib v4.33.1)

| Old name | Use instead | Status |
|---|---|---|
| `Set.mem_setOf_eq` | `Set.mem_ofPred_eq` | deprecated |
| `Set.setOf_and` | `Set.ofPred_and` | deprecated |
| `le_or_lt` | `le_or_gt` | removed |
| `Finset.not_mem_empty` | `Finset.notMem_empty` | removed |
| `push_neg` | `push Not` | deprecated |
| `EuclideanSpace.single_apply` | `PiLp.single_apply` (takes `p` and `𝕜` explicitly) | deprecated |
| `MeasureTheory.integral_finset_sum` | `MeasureTheory.integral_finsetSum` | deprecated |
| `linearIndependent_fin_snoc` | `linearIndependent_finSnoc`, or `LinearIndependent.finSnoc` | deprecated |
| `ContinuousLinearMap.zero_apply` | `zero_apply` | deprecated |
| `Basis.sumCoords_self_apply` | `Module.Basis.sumCoords_self_apply` (`Basis` is `Module.Basis`) | removed |
| `Matrix.toEuclideanLin_eq_toLin` | `Matrix.toLpLin_eq_toLin` | deprecated |
| `Relation.ReflTransGen.symmetric` | `Relation.ReflTransGen.stdSymm` (uses a `Std.Symm` instance) | deprecated |

Deprecated names still compile with a warning, which a venue's checker may or may not accept. Ask agents to fix
every deprecation warning.

## 10. Lemmas whose shape changed

- `ENNReal.mul_lt_mul_left : a ≠ 0 → a ≠ ⊤ → b < c → b * a < c * a`: an implication, multiplying on the right.
- `csInf_le_csSup` takes `s.Nonempty` first; `BddBelow s` and `BddAbove s` are filled automatically when they can be.
- `List.Pairwise.forall` needs a `Std.Symm R` instance. Mathlib has one for `Disjoint`; for a relation of your own,
  declare `instance : Std.Symm R := ⟨fun _ _ h => ...⟩`.
- `Bool.and_eq_true a b : ((a && b) = true) = (a = true ∧ b = true)` is an equation between propositions, not an
  `Iff`, so `(Bool.and_eq_true _ _).1 h` fails. Use `simp only [Bool.and_eq_true] at h`.

## 11. Names that are easy to miss

- Orthogonal projection as an endomorphism: `Submodule.starProjection`.
- A supporting functional at a point that is not interior: `geometric_hahn_banach_of_nonempty_interior_point`.
- A subspace with nonempty interior is everything: `Submodule.eq_top_of_nonempty_interior'`.
- Extending a bijection between two subtypes of a finite type to a permutation: `Equiv.extendSubtype`.
- Graph invariants under isomorphism: `SimpleGraph.chromaticNumber_congr` and `SimpleGraph.colorable_congr` take
  `G ≃g H`; `SimpleGraph.cliqueFree_compl` takes `G` explicitly.
- Right neighbourhoods `𝓝[>] a`: `nhdsGT_basis`, `Ioo_mem_nhdsGT`.

## 12. Observed limits (not checked by the build)

Measured with Lean v4.33.1 on a desktop machine; your numbers will differ, but the shapes have held.

- **Many heavy kernel checks in one file.** The memory of separate theorems adds up: a file with several hundred
  theorems, each closing a heavy `decide +kernel` goal, peaked near 20 GB. Chaining the same checks inside one
  theorem (`have c₂ := step c₁ (by decide +kernel)`, ...) peaked near 7 GB. To use several cores, split the work
  into modules that import a common base and build them as separate processes, within your memory budget.
- **Recursion depth.** A flat `Nat.rec` loop of more than about 2^18 steps hit "deep recursion"; nest the loop (a loop
  over `a` whose body loops over `b`). One long loop also slows down more than linearly; chunks of a few thousand
  steps kept the cost per step flat. `set_option maxRecDepth N in` on the theorem gets past some deep-recursion errors.
- **Heartbeats.** Long kernel computations hit "(kernel) deterministic timeout": put `set_option maxHeartbeats 0 in`
  before each heavy theorem.
- **Big data.** List literals of more than about 2,000 entries strain the elaborator; from about 10,000 entries, pack
  the data into a few large numbers read with `%` and `/` (several times smaller than list literals). Keep any single
  kernel check over a list to about 10,000 entries, splitting larger checks into separate declarations.
- **Huge numbers.** Never let the kernel meet an expression such as `2 ^ (N - 1)` for a literal `N` with hundreds of
  digits: prove the step for a variable and substitute `N` at the end.
- **Small finite structures.** Facts about graphs on about ten vertices (adjacency, neighbourhoods, an isomorphism
  given as a table) go through `decide` in seconds.
- **Venue linters.** Some venues lint proof files and reject words such as `sorry`, `axiom`, `partial`, `meta` or
  `IO` even inside identifiers (a helper named `partialSum` can be refused), as well as double quotes, `attribute`
  and `#` commands. Read your venue's rules and name helpers accordingly.

## 13. Working habits that made agents fast

- **A compiling skeleton.** Write the whole proof with every lemma stated and its proof left as `sorry`, compile it,
  then give each worker one stub. Workers may use the other stubs as black boxes, so dependent lemmas are proved in
  parallel. Merge by applying each worker's diff against the frozen skeleton; non-overlapping hunks merge cleanly.
- **The plan in the prompt.** Give workers the mathematical argument and the Mathlib lemma names you expect them to
  need. State lemmas with explicit hypotheses rather than concrete constructions, so workers do not depend on each
  other's choices.
- **General first.** Develop a construction once in general (any dimension, any parameter), then specialise.
- **Model odd definitions first.** When a Mathlib definition has a convention you are not sure of (for example
  whether a count includes an endpoint), model it exactly in a few lines of Python and test your claim there before
  stating a lemma.
- **Check before spending.** Elaboration-check an assembled file with its heavy computations stubbed before sending
  it to a large machine.
- **Whole files, cold.** Record a result only from a cold compile of the whole file, never from an excerpt or a
  cached snapshot. A tool that sliced files once cut a proof in the wrong place and reported a false failure.
