import Mathlib

/-!
# Toy problem: a disproof of statement version 1

The Lean kernel accepts this proof, and it uses only the standard axioms. It is still not an answer
to the question in `source.md`: it wins on the missing word "positive", with the set `{0}`.
-/

namespace Toy.V1

/-- Statement version 1 is false: not every finite set of natural numbers has at most as many
elements as the sum of its elements, because `{0}` has one element and its sum is `0`. -/
theorem disproof : ¬ ∀ S : Finset ℕ, S.card ≤ ∑ x ∈ S, x := by
  intro h
  have h0 := h {0}
  simp at h0

end Toy.V1
