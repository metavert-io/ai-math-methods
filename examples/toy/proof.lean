import Mathlib

/-!
# Toy problem: a proof of statement version 2

The statement is copied from `statement.lean`; `scripts/check_axioms.py --guard` checks that the
theorem proved here has exactly that type.
-/

namespace Toy

/-- If every element of a finite set `S` of natural numbers is positive, then the number of
elements of `S` is at most the sum of its elements: each element is at least `1`. -/
theorem main : ∀ S : Finset ℕ, (∀ x ∈ S, 0 < x) → S.card ≤ ∑ x ∈ S, x := by
  intro S hS
  calc S.card = ∑ _x ∈ S, 1 := by simp
    _ ≤ ∑ x ∈ S, x := Finset.sum_le_sum fun x hx => hS x hx

end Toy
