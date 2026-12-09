import Mathlib

/-!
# Toy problem, statement version 1

A formal statement of the question in `source.md`. It drops the word "positive", so it says
something the question does not. The quick start uses it to show what a technicality check is for.
-/

namespace Toy.V1

/-- Every finite set `S` of natural numbers has at most as many elements as the sum of its
elements. (Mis-stated: the source asks this only for sets of positive integers.) -/
theorem main : ∀ S : Finset ℕ, S.card ≤ ∑ x ∈ S, x := by
  sorry

end Toy.V1
