# The method, step by step

How the pieces of this kit fit together, from choosing a problem to claiming a result. Each step names its
checklist, prompt or script. The one rule underneath everything: **nothing is called proved until a kernel or a
verified checker accepts it**, and nothing is claimed beyond what was checked.

## Roles

- **Lead**: one agent (or person) per problem. Owns the plan, the statement, the skeleton and the records.
- **Workers**: agents that fill one stub, run one experiment or answer one narrow question each.
- **Reviewers**: models from at least two families, not only the lead's, run blind (none sees another's report) on
  a scrubbed packet. Used for statement fidelity, technicality checks and refereeing.
- **Skeptic**: an agent that re-derives the computational claims with its own code, from the definitions.
- **Owner**: the person who decides what is filed, published or sent, and who resolves disagreements.

## Steps

| # | Step | Use | Gate to the next step |
|---|---|---|---|
| 1 | Screen the problem | `checklists/prior-work.md`, `prompts/prior-work-search.md` | open as far as the searches show, recorded with dates |
| 2 | State it formally | `checklists/statement-fidelity.md`, `prompts/statement-fidelity.md` | two blind ACCEPTs, then the owner's |
| 3 | Experiment | your own code; exact arithmetic for anything you will rely on | a plan the numbers support |
| 4 | Prove | a compiling skeleton, workers on stubs (`docs/lean-mathlib-pitfalls.md`, section 13) | the whole file compiles cold |
| 5 | Audit the proof | `scripts/check_axioms.py` | standard axioms only, statement guard passes |
| 6 | Check for technicalities | `prompts/technicality-check.md` | GENUINE, or WEAK-BUT-HONEST and claimed "as stated" |
| 7 | Write it up and referee it | `docs/refereeing.md`, `prompts/referee-report.md`, `prompts/final-check.md` | fixes made, final check PUBLISH |
| 8 | Re-check prior work | `checklists/prior-work.md` again | still open, or prior work credited |
| 9 | Timestamp (optional) | `scripts/timestamp_manifest.py`, `scripts/timestamp.sh`, `docs/timestamps.md` | root hash stamped |
| 10 | Claim | `checklists/claim-gate.md` | every box ticked; the owner's decision |

Steps 2 and 6 matter most when you prove a statement someone else wrote: a correct proof of a mis-stated problem is
the commonest way for an AI-assisted result to be right and still worthless.

## Habits that keep the records honest

- **Times come from the clock.** Every time written in a record is read from `date -u` (or the system clock in a
  script) at the moment of writing, never typed from memory.
- **Hashes tie claims to bytes.** A verdict, a compile log or a referee report counts only for the files it names by
  SHA-256 (`scripts/run_review.py` refuses a verdict if its inputs changed during the review).
- **One run per folder.** Reviews and checks write into their own new folders; a second run never overwrites the
  first.
- **Serialise with locks, not process searches.** When runs must not overlap, take a lock (a `mkdir` lock with the
  owner's process id, cleared when the owner has gone). Loops that wait on `pgrep -f <pattern>` can match each other's
  command lines and wait forever.
- **Failures are results.** Record dead ends (what was tried, what blocked it, the exact goal left open) next to
  successes; they stop the next agent from repeating them.
- **Unrefereed is labelled.** Anything an agent produced that no reviewer has checked carries that label until one
  has.

## What the models are for, and what they are not

Models propose, search, formalise, prove and criticise. They do not decide that something is true: the kernel or a
verified checker does that for formal claims, and blind referees plus the owner do it, provisionally, for claims on
paper. Agreement between models is evidence, not proof; two models can share a blind spot, which is why reviewers
come from different families and a skeptic recomputes the numbers with independent code.
