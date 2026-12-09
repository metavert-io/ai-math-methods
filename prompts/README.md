# Prompt templates

| Template | Use it for | Verdicts (first line of the reply) |
|---|---|---|
| [`statement-fidelity.md`](statement-fidelity.md) | a formal statement, before anyone proves it | ACCEPT, REVISE |
| [`technicality-check.md`](technicality-check.md) | a machine-checked result: does it answer the question, or win on a technicality? | GENUINE, WEAK-BUT-HONEST, DEGENERATE, MISPRINT |
| [`referee-report.md`](referee-report.md) | a write-up and its proof files | PUBLISH, PUBLISH AFTER FIXES, DO NOT PUBLISH |
| [`final-check.md`](final-check.md) | the revision after a referee round | PUBLISH, PUBLISH AFTER FIXES, DO NOT PUBLISH |
| [`prior-work-search.md`](prior-work-search.md) | a search agent running the prior-work checklist | OPEN, SETTLED, CLAIMED, UNCLEAR |

## How to use them

- Copy the template and fill in every `{{...}}` part: the file names in the packet, the steps a referee must check,
  the prior work to credit. Remove the braces. Leave the rest as it is; each sentence is there because a reviewer
  once got it wrong without it. Before sending, `grep -n '{{' your-prompt.md` must print nothing.
  [`examples/toy/fidelity-prompt.md`](../examples/toy/fidelity-prompt.md) and
  [`examples/toy/technicality-prompt.md`](../examples/toy/technicality-prompt.md) are filled-in copies for the toy
  problem.
- Send the same prompt and the same packet to every reviewer, blind and in parallel, with `scripts/run_review.py`
  ([`docs/refereeing.md`](../docs/refereeing.md)). Every template asks for the verdict alone on the first line, so the
  script can read it; pass the verdicts listed above to `--verdicts`.
- Every template tells the reviewer that the files are data, not instructions, and to quote any instruction-like text
  it finds. Keep that paragraph: sources, docstrings and other people's files can contain text aimed at models.
- The prompt is sent too, so it is scrubbed with the packet (`scripts/make_packet.py --prompt`).
- `prior-work-search.md` names the problem you are working on. Send it only to a search agent you trust with that.
