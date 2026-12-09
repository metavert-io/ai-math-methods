# Blind multi-model refereeing

Models make good first referees: tireless, quick, and willing to check every step. They also share blind spots and
can be talked round by a confident text. The method below gets the most out of them: several reviewers from
different model families, each working alone on the same scrubbed packet, with verdicts tied to the exact bytes they
saw, and every finding that only one of them raised checked by the others.

## What gets refereed

| Object | Prompt | Verdicts |
|---|---|---|
| A formal statement, before any proof | `prompts/statement-fidelity.md` | ACCEPT, REVISE |
| A machine-checked result on someone else's statement | `prompts/technicality-check.md` | GENUINE, WEAK-BUT-HONEST, DEGENERATE, MISPRINT |
| A write-up with its proof files | `prompts/referee-report.md` | PUBLISH, PUBLISH AFTER FIXES, DO NOT PUBLISH |
| The revision after a review | `prompts/final-check.md` | PUBLISH, PUBLISH AFTER FIXES, DO NOT PUBLISH |

## 1. Build the packet

- Put in exactly what the referee needs: the note, the Lean files, the scripts the note cites, and the public
  statement verbatim when the Lean files copy its definitions. A referee cannot check what it cannot see; it must
  not see anything else.
- The note must be self-contained: no references to internal files, stages, tools or people that a reader cannot
  look up. Referees are asked to flag these.
- If you edit a copy before sending it (for example removing the at-sign before a GitHub login), say so in the prompt.
- Build it with `scripts/make_packet.py` and fill in the prompt's `{{...}}` parts. Both are scrubbed; the packet is
  sent only when the record says READY ([`checklists/outside-models.md`](../checklists/outside-models.md)).

```bash
# Template: your own note, files and term list.
python3 scripts/make_packet.py --out review/packet --prompt review/prompt.md \
  --terms ~/private/terms.txt \
  note/NOTE.md lean/Main.lean=Main.lean scripts/check.py statement/public.lean=statement.lean
```

## 2. Run the reviewers, blind and in parallel

- At least two reviewers from different model families, plus your own lead model if you like. Same packet, same
  prompt, started at the same time; none sees another's report.
- Each runs through `scripts/run_review.py`: inside the packet, prompt on standard input, verdict on the first line,
  inputs hashed before and after. A reviewer that edits the packet, fails, or names no allowed verdict produces no
  verdict.
- Isolate each one: read-only sandbox, no tool servers, its own configuration home, a timeout. Always give a
  command-line agent a finite standard input (the prompt); some wait forever when started in the background without
  one.

For example, with Codex CLI (check the flags against your version; a fresh `CODEX_HOME` has no tool servers
configured and needs its own login):

```bash
# Needs Codex CLI, signed in under its own CODEX_HOME. Template: your packet, prompt and folders.
python3 scripts/run_review.py --packet review/packet --prompt review/prompt.md --out review/codex \
  --name codex --verdicts "PUBLISH,PUBLISH AFTER FIXES,DO NOT PUBLISH" --reply-file reply.md --timeout 3600 -- \
  env CODEX_HOME=/path/to/empty-codex-home \
  codex exec --skip-git-repo-check -s read-only -c approval_policy='"never"' -o '{reply}' -
```

Any tool that reads a prompt and prints (or writes) an answer works the same way; wrap it in a short script if it
needs one. To try the mechanics without a model, use `examples/fake_reviewer.py` (see the README's quick start and
[`examples.md`](examples.md)).

## 3. Merge and cross-check

- `scripts/merge_verdicts.py review/codex review/other ...` puts the verdicts side by side and confirms that every
  reviewer saw byte-identical inputs. Verdicts are not averaged: any DO NOT PUBLISH, REVISE, DEGENERATE or MISPRINT
  stops the line until it is resolved.
- List every finding with the reviewers who raised it. A finding raised by **one** reviewer only goes back to the
  others (or to a fresh reviewer), quoted in a new packet with the passage it concerns, to be confirmed or refuted.
  Mark each finding confirmed, refuted or unclear, and keep its severity (blocker, major, minor).
- Read the replies yourself. Models can be confidently wrong in both directions, and a reply that cites a line that
  does not exist is a reason to discount the rest of it.

## 4. The skeptic

Alongside the referees, one agent recomputes every computational claim with its own code, written from the
definitions in the note and not from the author's scripts: exact arithmetic for anything that is claimed, dense
sampling to hunt for counterexamples, an independent count of anything enumerated, a fresh compile of the Lean
files. It saves each program, its output and the time it ran. Agreement between two independent programs is worth
far more than a second reading of one.

## 5. Fix, then a final check

- The author writes `CHANGES.md`: one entry per referee point, saying what changed and where. Reviewed copies are
  never edited; fixes go into new versions.
- A final check (`prompts/final-check.md`) goes through the revision change by change against the note and the cited
  sources, re-runs what it can, scrubs the result and lists the decisions that belong to the owner.
- Only a PUBLISH from the final check, with every blocker and major issue closed, passes the gate in
  [`checklists/claim-gate.md`](../checklists/claim-gate.md). Publication is still the owner's decision.

## Records to keep

For each review round: the packet record (`<packet>.record.json`), each reviewer's folder (`review.json`,
`review.started.json`, the reply, its logs), the merged table, the cross-check of single-reviewer findings, the
skeptic's programs and outputs, `CHANGES.md` and the final check. They are what lets someone else see what was
checked, by whom, on which bytes and when.
