import Mathlib

/-!
# Toy problem, statement version 2

The question in `source.md`, stated faithfully: every element of `S` is positive.
-/

namespace Toy

/-- If every element of a finite set `S` of natural numbers is positive, then the number of
elements of `S` is at most the sum of its elements. -/
theorem main : ∀ S : Finset ℕ, (∀ x ∈ S, 0 < x) → S.card ≤ ∑ x ∈ S, x := by
  sorry

end Toy
