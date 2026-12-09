import Mathlib

/-!
# Lean and Mathlib pitfalls, checked

Each entry of `docs/lean-mathlib-pitfalls.md` that can be checked by Lean is checked here, against
Lean v4.33.1 and Mathlib v4.33.1 (commit `0df444a360`). `lake build` compiles this file: every
`example` must elaborate, and every `#guard_msgs` must see exactly the message written above it.
Built against a newer Mathlib, the entries that no longer hold stop compiling, which shows what to
update in the notes.

The section numbers match the notes.
-/

namespace Pitfalls

/-! ## 1. Junk values: total functions return something where mathematics says "undefined" -/

-- Natural-number subtraction is truncated, and division rounds down.
example : (5 : ℕ) - 7 = 0 := by decide
example : (7 : ℕ) / 2 = 3 := by decide
-- Where the cast happens matters.
example : ((3 : ℕ) : ℤ) - 5 = -2 := by norm_num
example : ((3 - 5 : ℕ) : ℤ) = 0 := by norm_num
-- Integer `/` and `%` round so that the remainder is never negative.
example : (-7 : ℤ) / 2 = -4 := by decide
example : (-7 : ℤ) % 2 = 1 := by decide
example : (7 : ℤ) / (-2) = -3 := by decide
-- Division by zero, the inverse of zero, square roots and logarithms of nonpositive numbers.
example : (1 : ℝ) / 0 = 0 := div_zero 1
example : (0 : ℝ)⁻¹ = 0 := inv_zero
example : Real.sqrt (-1) = 0 := Real.sqrt_eq_zero_of_nonpos (by norm_num)
example : Real.log 0 = 0 := Real.log_zero
example : Real.log (-2) = Real.log 2 := Real.log_neg_eq_log 2
-- Suprema of sets with no supremum are `0` in `ℝ`.
example : sSup (∅ : Set ℝ) = 0 := Real.sSup_empty
example : sSup (Set.univ : Set ℝ) = 0 := Real.sSup_univ
-- Cardinalities of infinite sets and types are `0` for `ncard` and `Nat.card`; `encard` gives `⊤`.
example : (Set.univ : Set ℕ).ncard = 0 := Set.Infinite.ncard Set.infinite_univ
example : (Set.univ : Set ℕ).encard = ⊤ := Set.encard_eq_top_iff.2 Set.infinite_univ
example : Nat.card ℕ = 0 := Nat.card_eq_zero_of_infinite
-- Arithmetic in `Fin n` wraps around.
example : (3 : Fin 4) + 1 = 0 := by decide

/-! ## 2. How far a binder reaches -/

-- The body of `∑` and `∏` is parsed at precedence 67: a trailing `+ c` stays outside the sum,
-- but a trailing `* c` goes inside.
example (f : ℕ → ℕ) (c : ℕ) :
    (∑ i ∈ Finset.range 3, f i + c) = (∑ i ∈ Finset.range 3, f i) + c := rfl
example (f : ℕ → ℕ) (c : ℕ) :
    (∑ i ∈ Finset.range 3, f i * c) = ∑ i ∈ Finset.range 3, (f i * c) := rfl
example (f : ℕ → ℕ) (c : ℕ) :
    (∏ i ∈ Finset.range 3, f i * c) = ∏ i ∈ Finset.range 3, (f i * c) := rfl
-- The body of an integral, of `⨆` and of `∀` reaches further: a trailing `+ c` goes inside.
example (f : ℝ → ℝ) (c : ℝ) : (∫ x, f x + c) = ∫ x, (f x + c) := rfl
example (f : ℝ → ℝ) (c : ℝ) : (∫ x in (0 : ℝ)..1, f x + c) = ∫ x in (0 : ℝ)..1, (f x + c) := rfl
example (s : Set ℝ) (c : ℝ) : (⨆ x ∈ s, x + c) = ⨆ x ∈ s, (x + c) := rfl
example (p : ℕ → Prop) (q : Prop) : (∀ x, p x ∧ q) = ∀ x, (p x ∧ q) := rfl

/-! ## 3. Elaboration defaults -/

-- A binder without a type, fixed only by numerals, becomes a natural number: this "ray" only
-- steps by whole multiples of `d`.
example (X d : EuclideanSpace ℝ (Fin 3)) (S : Set (EuclideanSpace ℝ (Fin 3))) :
    (∃ t, 0 ≤ t ∧ X + t • d ∈ S) ↔ (∃ t : ℕ, 0 ≤ t ∧ X + t • d ∈ S) := Iff.rfl

/-! ## 4. Norms -/

-- `Fin n → ℝ` carries the sup norm, so its "unit sphere" is the surface of a cube.
example : ‖(fun _ : Fin 2 => (1 : ℝ))‖ = 1 := by rw [pi_norm_const]; simp
example : (fun i : Fin 3 => if i = 0 then (1 : ℝ) else 1 / 2) ∈ Metric.sphere (0 : Fin 3 → ℝ) 1 := by
  rw [mem_sphere_zero_iff_norm]
  apply le_antisymm
  · refine (pi_norm_le_iff_of_nonneg zero_le_one).2 fun i => ?_
    fin_cases i <;> norm_num
  · simpa using norm_le_pi_norm (fun i : Fin 3 => if i = 0 then (1 : ℝ) else 1 / 2) 0
-- `EuclideanSpace ℝ (Fin n)` carries the Euclidean norm.
example (x : EuclideanSpace ℝ (Fin 3)) : ‖x‖ = Real.sqrt (∑ i, ‖x.ofLp i‖ ^ 2) :=
  EuclideanSpace.norm_eq x

/-! ## 5. Definitions that degenerate objects satisfy -/

-- `IsExposed 𝕜 A B` allows the zero functional, so every set is an exposed subset of itself.
example (A : Set (EuclideanSpace ℝ (Fin 2))) : IsExposed ℝ A A := IsExposed.refl A

/-! ## 6. Instances, notation and computability -/

-- Sums of sets need `open scoped Pointwise`.
open scoped Pointwise in
example (A B : Set ℝ) : A + B = Set.image2 (· + ·) A B := rfl

-- The cross product `⨯₃` is notation scoped in `Matrix`.
open Matrix in
example (a b : Fin 3 → ℝ) : a ⨯₃ b = crossProduct a b := rfl

-- `SimpleGraph`'s `symm` and `loopless` fields are classes (`Std.Symm`, `Std.Irrefl`): give them
-- with anonymous constructors. Plain lambdas do not elaborate.
/-- The triangle: the complete graph on three vertices. -/
def triangle : SimpleGraph (Fin 3) where
  Adj a b := a ≠ b
  symm := ⟨fun _ _ h => h.symm⟩
  loopless := ⟨fun _ h => h rfl⟩

-- A definition that branches on equality of real numbers must be `noncomputable`.
/--
error: failed to compile definition, consider marking it as 'noncomputable' because it depends on 'Real.decidableEq', which is 'noncomputable'
-/
#guard_msgs in
def signish (x : ℝ) : ℝ := if x = 0 then 0 else 1

/-- `0` at `0` and `1` everywhere else; marked `noncomputable` because it tests a real number for
equality. -/
noncomputable def signish' (x : ℝ) : ℝ := if x = 0 then 0 else 1

/-! ## 7. Options and doc comments -/

-- `set_option … in` goes before the doc comment, which must sit directly on its declaration.
-- (The other order, doc comment first, is a parse error.)
set_option maxHeartbeats 400000 in
/-- A theorem with its own heartbeat limit. -/
theorem withOption : (2 : ℕ) + 2 = 4 := rfl

/-! ## 8. Computing in the kernel -/

-- `decide +kernel` evaluates in the kernel; it adds no axiom beyond the standard ones
-- (here `propext`). `native_decide` would add an axiom of its own.
/-- `2 ^ 61 - 1` leaves remainder `1` on division by `7`, computed by the kernel. -/
theorem kernelChecked : (2 ^ 61 - 1) % 7 = 1 := by decide +kernel
/-- `97` is a prime number, checked by the kernel. -/
theorem prime97 : Nat.Prime 97 := by decide +kernel

-- Equality of two long lists by `decide` overflows the kernel's recursion ...
/--
error: (kernel) deep recursion detected, use `set_option maxRecDepth <num>` to increase the limit
-/
#guard_msgs in
example : List.range 12000 = (List.range 12000).map id := by decide +kernel

-- ... while `==` is checked element by element.
example : List.range 12000 = (List.range 12000).map id := by
  have h : (List.range 12000 == (List.range 12000).map id) = true := by decide +kernel
  exact eq_of_beq h

-- One nested proposition with many implications and bounded quantifiers can defeat instance
-- search for `Decidable`. One definition per level, each with its own instance, works.
/-- A sample condition on two numbers: `a + c` does not leave remainder `3` on division by `7`. -/
def Q (a c : ℕ) : Prop := (a + c) % 7 ≠ 3
instance (a c : ℕ) : Decidable (Q a c) := inferInstanceAs (Decidable ((a + c) % 7 ≠ 3))

/-- The innermost level of the search: `a + b + c ≠ 100` for every `c < 6` above `b` with
`Q a c` and `Q b c`. -/
def L3 (a b : ℕ) : Prop := ∀ c, c < 6 → b < c → Q a c → Q b c → a + b + c ≠ 100
instance (a b : ℕ) : Decidable (L3 a b) :=
  inferInstanceAs (Decidable (∀ c, c < 6 → b < c → Q a c → Q b c → a + b + c ≠ 100))

/-- The middle level of the search: `L3 a b` for every `b < 6` above `a` with `Q a b`. -/
def L2 (a : ℕ) : Prop := ∀ b, b < 6 → a < b → Q a b → L3 a b
instance (a : ℕ) : Decidable (L2 a) :=
  inferInstanceAs (Decidable (∀ b, b < 6 → a < b → Q a b → L3 a b))

example : ∀ a, a < 6 → ∀ b, b < 6 → a < b → Q a b →
    ∀ c, c < 6 → b < c → Q a c → Q b c → a + b + c ≠ 100 := by
  fail_if_success decide +kernel
  exact (by decide +kernel : ∀ a, a < 6 → L2 a)

/-! ## 9. Renamed and deprecated names (Mathlib v4.33.1) -/

/-- warning: `Set.mem_setOf_eq` has been deprecated: Use `Set.mem_ofPred_eq` instead -/
#guard_msgs in
example {α : Type} (p : α → Prop) (x : α) : (x ∈ {y | p y}) = p x := Set.mem_setOf_eq
example {α : Type} (p : α → Prop) (x : α) : (x ∈ {y | p y}) = p x := Set.mem_ofPred_eq

/-- warning: `Set.setOf_and` has been deprecated: Use `Set.ofPred_and` instead -/
#guard_msgs in
example {α : Type} (p q : α → Prop) : {a | p a ∧ q a} = {a | p a} ∩ {a | q a} := Set.setOf_and
example {α : Type} (p q : α → Prop) : {a | p a ∧ q a} = {a | p a} ∩ {a | q a} := Set.ofPred_and

/-- error: Unknown identifier `le_or_lt` -/
#guard_msgs in
example (a b : ℕ) : a ≤ b ∨ b < a := le_or_lt a b
example (a b : ℕ) : a ≤ b ∨ b < a := le_or_gt a b

/-- error: Unknown constant `Finset.not_mem_empty` -/
#guard_msgs in
example (a : ℕ) : a ∉ (∅ : Finset ℕ) := Finset.not_mem_empty a
example (a : ℕ) : a ∉ (∅ : Finset ℕ) := Finset.notMem_empty a

example (x : ℕ) (h : ¬ ∀ y : ℕ, y < x) : ∃ y, x ≤ y := by
  push Not at h
  exact h

example := @PiLp.single_apply                    -- was `EuclideanSpace.single_apply`
example := @MeasureTheory.integral_finsetSum     -- was `integral_finset_sum`
example := @linearIndependent_finSnoc            -- was `linearIndependent_fin_snoc`
example := @LinearIndependent.finSnoc
example := @Module.Basis.sumCoords_self_apply    -- `Basis` is `Module.Basis`
example := @Matrix.toLpLin_eq_toLin              -- was `Matrix.toEuclideanLin_eq_toLin`
example := @Relation.ReflTransGen.stdSymm        -- was `Relation.ReflTransGen.symmetric`

/-! ## 10. Lemmas whose shape changed -/

-- `ENNReal.mul_lt_mul_left` is an implication, and it multiplies on the right.
example (a b c : ENNReal) (h0 : a ≠ 0) (ht : a ≠ ⊤) (h : b < c) : b * a < c * a :=
  ENNReal.mul_lt_mul_left h0 ht h

-- `csInf_le_csSup` takes the nonemptiness proof first; the bounds are found automatically when
-- they can be.
example (s : Set ℝ) (hne : s.Nonempty) (hb : BddBelow s) (ha : BddAbove s) : sInf s ≤ sSup s :=
  csInf_le_csSup hne hb ha

-- `List.Pairwise.forall` needs a `Std.Symm` instance for the relation. Mathlib has one for
-- `Disjoint`; a relation of your own needs its own instance.
/-- Two natural numbers at distance at least `2`. -/
def Far (x y : ℕ) : Prop := x + 2 ≤ y ∨ y + 2 ≤ x

/--
error: failed to synthesize instance of type class
  Std.Symm Far

Hint: Type class instance resolution failures can be inspected with the `set_option trace.Meta.synthInstance true` command.
-/
#guard_msgs in
example (l : List ℕ) (h : l.Pairwise Far) (a b : ℕ) (ha : a ∈ l) (hb : b ∈ l) (hab : a ≠ b) :
    Far a b :=
  h.forall ha hb hab

instance : Std.Symm Far := ⟨fun _ _ h => h.symm⟩

example (l : List ℕ) (h : l.Pairwise Far) (a b : ℕ) (ha : a ∈ l) (hb : b ∈ l) (hab : a ≠ b) :
    Far a b :=
  h.forall ha hb hab

-- `Bool.and_eq_true` is an equation between propositions, not an `Iff`: rewrite with it.
example (a b : Bool) (h : (a && b) = true) : a = true := by
  simp only [Bool.and_eq_true] at h
  exact h.1

/-! ## 11. Names that are easy to miss -/

noncomputable example := @Submodule.starProjection        -- orthogonal projection as a continuous linear map `E →L[𝕜] E`
example := @geometric_hahn_banach_of_nonempty_interior_point   -- supporting functional at a non-interior point
example := @Submodule.eq_top_of_nonempty_interior'              -- a subspace with nonempty interior is `⊤`
noncomputable example := @Equiv.extendSubtype             -- extend a bijection between subtypes to a permutation
example := @SimpleGraph.chromaticNumber_congr   -- takes `G ≃g H`
example := @SimpleGraph.colorable_congr
example := @SimpleGraph.cliqueFree_compl    -- `G` is explicit
example := @nhdsGT_basis                    -- right neighbourhoods `𝓝[>] a`
example := @Ioo_mem_nhdsGT
example := @pi_norm_const                   -- the sup norm of a constant function

end Pitfalls
