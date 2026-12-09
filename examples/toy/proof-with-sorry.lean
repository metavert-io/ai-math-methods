import Mathlib

/-!
# Toy problem: an unfinished proof

This file compiles, with a warning. `scripts/check_axioms.py` rejects it, because the theorem
depends on `sorryAx`. A result is claimed only when this check passes.
-/

namespace Toy

/-- The statement of `statement.lean`, with its proof left unfinished (`sorry`). -/
theorem main : ∀ S : Finset ℕ, (∀ x ∈ S, 0 < x) → S.card ≤ ∑ x ∈ S, x := by
  intro S hS
  sorry

end Toy
