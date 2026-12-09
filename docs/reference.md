# Reference

Everything in the kit, module by module: what each script does, its options, the files and records it writes and
its exit status; the Lean project and its declarations; the prompt templates and the checklists. The
[usage guide](usage.md) shows the same tools in the order you use them, and the [worked examples](examples.md) show
their output.

- [How the parts fit together](#how-the-parts-fit-together)
- [Conventions shared by the scripts](#conventions-shared-by-the-scripts)
- Scripts: [`scrub_check.py`](#scrub_checkpy) · [`make_packet.py`](#make_packetpy) · [`run_review.py`](#run_reviewpy) ·
  [`merge_verdicts.py`](#merge_verdictspy) · [`check_axioms.py`](#check_axiomspy) ·
  [`timestamp_manifest.py`](#timestamp_manifestpy) · [`timestamp.sh`](#timestampsh) ·
  [`check-public.sh`](#check-publicsh)
- [Lean: the Lake project and its declarations](#lean-the-lake-project-and-its-declarations)
- [Prompt templates](#prompt-templates)
- [Checklists](#checklists)
- [Records each step leaves](#records-each-step-leaves)

## How the parts fit together

```text
                           checklists/ (what to check)       prompts/ (what to ask)
                                     │                               │
your files ── scrub_check.py ◀── make_packet.py ──▶ packet/ + packet.record.json
                                                          │
                                 run_review.py (one per reviewer, blind, in parallel)
                                                          │
                                 review-*/review.json ── merge_verdicts.py ──▶ AGREE or not
Lean proof ── check_axioms.py ──▶ PASS / FAIL
your work ── timestamp_manifest.py ──▶ MANIFEST.sha256, ROOT.txt ── timestamp.sh ──▶ MANIFEST.sha256.ots
any git repository ── check-public.sh ──▶ findings before publishing
```

`make_packet.py` calls `scrub_check.py`; `run_review.py` reads what `make_packet.py` built; `merge_verdicts.py` reads
what `run_review.py` wrote; `timestamp.sh` reads what `timestamp_manifest.py` wrote. `check_axioms.py` and
`check-public.sh` stand alone.

## Conventions shared by the scripts

- **Requirements.** Python 3.9 or later, standard library only; Bash for the two shell scripts. Each script runs on
  its own (`python3 scripts/NAME.py`, `bash scripts/NAME.sh`) and paths are relative to the folder you run it from.
- **Help.** The Python scripts print their options with `--help`; the header of each file (its docstring) explains it
  in full. `timestamp.sh` and `check-public.sh` are explained in their headers.
- **Exit status.** 0: success. 1: a check failed, or a review produced no verdict. 2: a usage error (a missing file,
  a folder that already exists, a bad option). `merge_verdicts.py` also uses 3: the verdicts disagree.
- **Hashes and times.** Hashes are SHA-256 in lower-case hex. Times are UTC, written `YYYY-MM-DDTHH:MM:SSZ`, read
  from the system clock when the record is written.
- **Records stay outside what they describe.** A packet's record is written next to the packet, a review's record
  in its own folder outside the packet. JSON records are written to a temporary file and renamed, so a record is
  either complete or absent.
- **Nothing is overwritten.** A packet is always a new folder, a review folder holds one `review.json`, a commitment
  folder one manifest: start a new folder for a new run.
- **The functions listed below** are there to help you read and adapt the code. The scripts are command-line tools,
  not a library; their internals may change between versions.

## scrub_check.py

Checks files for private terms and personal details before they leave your machine.

```text
python3 scripts/scrub_check.py [--terms FILE ...] [--allow-email ADDR ...] [--no-builtin] [--squash]
                               [--allow-binary] [--json] PATH [PATH ...]
```

| Option | Meaning |
|---|---|
| `PATH` | files or folders; folders are searched recursively, hidden files included (everything in a packet is sent) |
| `--terms FILE` | a file of private terms, one per line, `#` for comments; repeatable. `SCRUB_TERMS` may name more files, separated by `:` |
| `--allow-email ADDR` | an address that may appear; repeatable |
| `--no-builtin` | check only the terms |
| `--squash` | also check with all whitespace removed |
| `--allow-binary` | skip files that are not UTF-8 text instead of counting them as hits |
| `--json` | print the result as JSON |

**Modes.** Every file is checked *as-is*, line by line (hits come with line numbers), and *joined*, with every line
break removed, which catches a name or path split across two lines. `--squash` adds a third mode with all whitespace
removed, which also catches words split by indentation. The joined and squash modes skip a match (same rule, same
text) already reported for the file, so a split occurrence of a term that also appears intact is reported only after
the intact one is fixed: fix the files and run the scrub again until it finds nothing.

**Rules** (the name appears in brackets in each hit):

| Rule | What it matches |
|---|---|
| `term` | any line of a term file, as a case-insensitive substring |
| `home-path` | home folders on macOS, Linux and Windows, `~/` paths, `$HOME` and `${HOME}` |
| `system-path` | mounted volumes, macOS's private and temporary folders, `/mnt/` and `/media/` |
| `file-url` | `file://` |
| `email` | email addresses, except placeholders (`example.com`, `example.org`, `example.net` and the `.example`, `.test`, `.invalid` and `.localhost` domains) and `--allow-email` addresses |
| `secret` | private-key headers, GitHub tokens, OpenAI-style `sk-` keys, AWS access key ids, Slack tokens |
| `mention` | a GitHub-style `@login` at the start of a word (not in `.lean` files, where `@` is syntax) |
| `binary` | a file that is not UTF-8 text (unless `--allow-binary`) |

The exact patterns are in `BUILTIN` and `MENTION` at the top of the script, and listed in
[`scripts/README.md`](../scripts/README.md).

**Output.** One line per hit, then a summary:

```text
HIT examples/toy/notes.md:9 [term] 'Bluebird': - Drafts for the Bluebird write-up are in /home/you/work/drafts/toy.md.
HIT examples/toy/notes.md:9 [home-path] '/home/you': - Drafts for the Bluebird write-up are in /home/you/work/drafts/toy.md.
2 hit(s) in 9 file(s) (as-is, joined; 2 private term(s)).
```

With `--json`: `{"files": N, "checked": N, "terms": N, "hits": [{"file", "mode", "line", "rule", "match",
"context"}], "ok": true|false}`; `line` is `null` for the joined and squash modes, and `checked` counts the files
not reported as binary. A hit found only with the line breaks removed is shown as `path (joined)` instead of
`path:line`.

**Exit status.** 0 when nothing is found, 1 when anything is, 2 on a usage error (a missing path or term file).

**Functions.** `read_terms(paths)`: the terms of the given files, lower-cased, longest first. `files_under(paths)`:
every file under the given files and folders, in sorted order. `rules_for(path, builtin)`: the built-in rules that
apply to a file. `find(text, terms, rules, allow_email)`: every hit in a text, as `(rule, match, offset)`.
`check_file(path, terms, builtin, allow_email, squash, allow_binary)`: the hits in one file, in every mode.

## make_packet.py

Builds a review packet: a new folder holding only the files a reviewer should see, scrubbed, with a record written
next to it.

```text
python3 scripts/make_packet.py --out DIR [--prompt FILE] [--terms FILE ...] [--record FILE]
                               [--allow-email ADDR ...] [--squash] SRC[=NAME] [SRC[=NAME] ...]
```

| Option | Meaning |
|---|---|
| `SRC[=NAME]` | a file to copy into the packet, as `NAME` if given (`drafts/v3.md=NOTE.md`). `NAME` may contain subfolders (`lean/Main.lean`) |
| `--out DIR` | the packet folder; it must not exist |
| `--prompt FILE` | the prompt that will be sent with the packet: scrubbed and hashed, not copied |
| `--terms FILE` | private terms for the scrub; repeatable, or `SCRUB_TERMS` |
| `--record FILE` | where to write the record (default `DIR.record.json`); never inside `DIR` |
| `--allow-email`, `--squash` | passed to `scrub_check.py` |

**What it refuses** (exit 2, nothing written): an existing `DIR`; a source that is a folder, a link or missing;
a name that is absolute, hidden, empty, `.` or `..` in any part, or used twice; a missing prompt or term file; a
record path inside `DIR`.

**What it does.** Copies each file, makes the copies read-only, scrubs the packet and the prompt with
`scrub_check.py`, and writes the record. The packet is **READY** only if the scrub finds nothing *and* a term list
was given (`--terms` or `SCRUB_TERMS`); otherwise it is **NOT READY**.

**Output.** One line per file (the first 12 hex digits of its SHA-256, its size, its name), one line per hit, then
the status:

```text
776c39694dd6        220  source.md
READY: 3 file(s) in …/packet; record: …/packet.record.json
```

**The record** (`DIR.record.json`):

```json
{
  "packet": "<absolute path of DIR>",
  "created_utc": "2026-01-15T09:30:00Z",
  "files": [{"name": "source.md", "source": "<absolute source path>", "bytes": 220, "sha256": "…"}],
  "prompt": {"source": "<absolute path>", "sha256": "…"},
  "scrub": {"hits": [], "terms": 2, "squash": false, "files_checked": 4},
  "status": "READY"
}
```

`prompt` is `null` without `--prompt`; `scrub.hits` has the same fields as `scrub_check.py --json`. The record holds
your local paths: keep it, and never send it.

**Exit status.** 0 READY, 1 NOT READY, 2 usage error.

**Functions.** `sha256(path)`, `utc_now()`.

## run_review.py

Runs one reviewer on a packet and keeps a record that ties its verdict to the exact files it saw.

```text
python3 scripts/run_review.py --packet DIR --prompt FILE --out DIR --verdicts V1,V2,...
                              [--verdict-line first|last] [--reply-file NAME] [--timeout S]
                              [--name NAME] -- COMMAND [ARG ...]
```

| Option | Meaning |
|---|---|
| `--packet DIR` | the packet; `COMMAND` runs with it as its working folder |
| `--prompt FILE` | given to `COMMAND` on standard input |
| `--out DIR` | this review's folder: outside the packet, without a `review.json` (created if missing) |
| `--verdicts V1,V2,...` | the allowed verdicts, comma-separated (the template's list) |
| `--verdict-line first\|last` | which non-empty line of the reply holds the verdict (default `first`) |
| `--reply-file NAME` | the reviewer writes its answer to `OUT/NAME`; write `{reply}` in the command's arguments where that path goes |
| `--timeout S` | seconds before the reviewer's whole process group is stopped (SIGTERM, then SIGKILL after 30 s) |
| `--name NAME` | the reviewer's name in the record (default: the program's name) |
| `-- COMMAND [ARG ...]` | the reviewer: any program that reads the prompt on standard input and prints (or writes) its answer |

**Files in `OUT`.**

| File | Contents |
|---|---|
| `review.started.json` | before the run: `{"packet": {name: sha256}, "prompt": sha256, "started_utc": …}` |
| `reply.md` | the reviewer's standard output (or `NAME`, with `--reply-file`) |
| `stdout.log` | the standard output, with `--reply-file` |
| `stderr.log` | the standard error |
| `review.json` | the record, written only when there is a verdict |
| `.lock/` | present only while a run holds the folder |

**When a verdict counts.** The command exited 0; the packet files and the prompt have the same SHA-256 after the run
as before it; and the chosen line of the reply starts with an allowed verdict. Before matching, Markdown marks
(asterisks, underscores, backticks, `#`, `>` and `|`) are removed, a leading `Verdict:` or `Final verdict:` label
is dropped and case is ignored. The verdict must end the word (`GENUINELY` is not `GENUINE`), and the longest
allowed verdict that matches wins, so `PUBLISH` and `PUBLISH AFTER FIXES` can both be allowed. Verdicts are words of
letters, digits, spaces and hyphens.

**The record** (`review.json`):

```json
{
  "reviewer": "reviewer-a",
  "verdict": "DEGENERATE",
  "verdict_line": "DEGENERATE",
  "allowed_verdicts": ["GENUINE", "WEAK-BUT-HONEST", "DEGENERATE", "MISPRINT"],
  "inputs": {"packet": {"proof.lean": "a523534c…", "source.md": "776c3969…", "statement.lean": "ebe29cc5…"},
             "prompt": "5b98ae5f…"},
  "reply_file": "reply.md",
  "reply_sha256": "…",
  "started_utc": "2026-01-15T09:31:00Z",
  "finished_utc": "2026-01-15T09:33:12Z",
  "exit_code": 0
}
```

A link inside the packet is recorded as `"link:<target>"` instead of a hash.

**Locking.** One run per `OUT` at a time: the run creates `OUT/.lock` with its process id, a second run waits for it,
and a lock whose owner has gone is cleared.

**Output and exit status.** Prints the verdict and exits 0; otherwise prints `no verdict: <reason>` on standard error
and exits 1 (the reviewer could not start, timed out, exited non-zero, changed its inputs, wrote no reply, or named no
allowed verdict). Exits 2 on a usage error, including an `OUT` inside the packet or one that already holds a
`review.json`.

**Functions.** `hash_tree(root)`: `{relative path: sha256}` for every file under a folder. `parse_verdict(text,
verdicts, where)`: `(verdict or None, the line read)`. `take_lock(lock)`, `release_lock(lock)`: the `mkdir` lock.
`write_json(path, data)`: write and rename. `sha256_file(path)`, `utc_now()`.

## merge_verdicts.py

Puts the verdicts of several blind reviews of one packet side by side, and checks that every reviewer saw the same
bytes.

```text
python3 scripts/merge_verdicts.py [--json] OUT [OUT ...]
```

**Output.** One row per review (reviewer, verdict, a 12-digit fingerprint of its inputs, finish time, folder), then
the status:

```text
reviewer-a       GENUINE                inputs ac5c3418b861  2026-01-15T09:33:12Z  (…/tech-a)
reviewer-b       DEGENERATE             inputs ac5c3418b861  2026-01-15T09:33:40Z  (…/tech-b)
DISAGREE: 2 verdict(s): DEGENERATE, GENUINE
```

| Status | Meaning | Exit |
|---|---|---|
| `AGREE` | every review has a verdict, the inputs match, and all verdicts are the same | 0 |
| `DISAGREE` | the inputs match, the verdicts differ | 3 |
| `DIFFERENT INPUTS` | the reviewers did not see byte-identical packets and prompts: their verdicts cannot be compared | 1 |
| `INCOMPLETE` | a folder has no `review.json` (checked first) | 1 |

`AGREE` compares verdicts only: two REVISE verdicts agree, and the line still stops there. With `--json`:
`{"status", "reviews": [{"folder", "reviewer", "verdict", "inputs", "finished_utc"}], "missing": [folders],
"same_inputs": true|false, "verdicts": [sorted]}`. The script does not read the replies; merging the findings is a
person's job ([`refereeing.md`](refereeing.md), section 3).

**Functions.** `fingerprint(inputs)`: the first 12 hex digits of the SHA-256 of the record's `inputs`, serialised as
JSON with sorted keys.

## check_axioms.py

Checks that a Lean file proves what it should, using only the standard axioms.

```text
python3 scripts/check_axioms.py FILE.lean --theorem NAME [--theorem NAME ...]
                                [--guard TYPE | --guard-file FILE] [--allow AXIOM ...]
                                [--lean "lake env lean"] [--project DIR] [--timeout S] [--scan-only] [--json]
```

| Option | Meaning |
|---|---|
| `--theorem NAME` | a theorem to audit, by its full name (`Toy.main`, not `main`); repeatable |
| `--guard TYPE` | the type the first theorem must have, copied from the statement you trust |
| `--guard-file FILE` | the same, read from a file |
| `--allow AXIOM` | accept another axiom as well; repeatable |
| `--lean CMD` | the command that compiles a file (default `lake env lean`) |
| `--project DIR` | the Lake project to run it in (default: the nearest folder above `FILE` with a `lakefile.toml` or `lakefile.lean`, else the current folder) |
| `--timeout S` | seconds before the compile is stopped |
| `--scan-only` | only scan the source; do not compile |
| `--json` | print the result as JSON |

**1. The scan**, on the source with comments and strings removed. These fail the check:

| Pattern | Message |
|---|---|
| `debug.skipKernelTC` | disables kernel type checking |
| `set_option debug.…` | sets a debug option |

These are listed as `note` lines for a person to read: `sorry`, `admit`, `native_decide`, `axiom` declarations,
`implemented_by`, `extern`, `unsafe`, `elab`, `macro`, `syntax`, `macro_rules` and `elab_rules` definitions,
`run_cmd`, `run_tac`, `run_elab`, `#eval`, `addDecl`.

**2. The compile.** A temporary copy of `FILE` is compiled with, appended at its end, `example : TYPE :=
@_root_.NAME` for the guard (first theorem only) and `#print axioms NAME` for each theorem. Errors are reported with
the temporary file's path shown as `<file>`.

**3. The verdict.** PASS when the scan found nothing that fails, the file compiled, the guard type-checked, and every
theorem depends only on `propext`, `Classical.choice` and `Quot.sound` (and any `--allow`ed axiom). `sorryAx` and the
axiom that `native_decide` adds (`<theorem>._native.native_decide.ax_…` in Lean v4.33.1) show up in that report and
fail it.

**Output.**

```text
note examples/toy/proof-with-sorry.lean:15: uses sorry
FAIL Toy.main: [propext, sorryAx, Classical.choice, Quot.sound]  not allowed: sorryAx
ok   guard: Toy.main has the expected type
FAIL
```

With `--json`: `{"file", "scan": [{"line", "severity": "fail"|"warn", "message"}], "theorems": [{"theorem",
"axioms", "not_allowed", "ok"}], "compiled": true|false|null, "ok"}`, plus `"guard"` when the file compiled and
`"error"` (the compiler's first 40 lines) when it did not. `compiled` is `null` with `--scan-only`.

**Exit status.** 0 when every check passes, 1 when one fails, 2 on a usage error (a missing file or guard file, no
`--theorem` without `--scan-only`).

**Limits.** Names are resolved at the end of `FILE`, so it must end outside any namespace or section. The guard is
elaborated in `FILE`'s context: a file that redefines notation or shadows names can make a guard mean something
else. This is an audit for files you trust to be honest about those; for adversarial files, replay the environment
with an independent checker such as lean4checker.

**Functions.** `strip_comments_and_strings(src)`: the source with comments (nested ones too) and strings blanked,
line breaks kept. `scan(src)`: the scan's findings. `find_project(path)`: the Lake project for a file.
`run_lean(src, theorems, guard, lean_cmd, project, timeout)`: compile the copy; returns the log or an error.
`axioms_of(log, marker, theorem)`: the axioms one theorem depends on. `STANDARD` and `SCAN` hold the standard axioms
and the scan patterns.

## timestamp_manifest.py

Builds, or checks, a manifest of SHA-256 hashes for a priority commitment ([`timestamps.md`](timestamps.md)).

```text
python3 scripts/timestamp_manifest.py --out DIR [--base DIR] [--since YYYY-MM-DD] [--ext md,lean,...]
                                      [--max-bytes N] [--exclude NAME ...] [--include-hidden] [--archive]
                                      ROOT [ROOT ...]
python3 scripts/timestamp_manifest.py --check DIR [--archive]
```

| Option | Meaning |
|---|---|
| `ROOT` | files or folders to commit to; each must exist |
| `--out DIR` | the commitment folder (created; refused if it already holds a manifest) |
| `--base DIR` | paths in the manifest are relative to it (default: the current folder); every file must be inside it |
| `--since YYYY-MM-DD` | only files modified since that day (local time) |
| `--ext LIST` | only these extensions, comma-separated, without dots, any case |
| `--max-bytes N` | skip files larger than `N` bytes |
| `--exclude NAME` | skip folders and files with this exact name; repeatable |
| `--include-hidden` | include hidden files and folders |
| `--archive` | also write the hashed bytes to `archive.tar` |
| `--check DIR` | recompute the root of an existing commitment; with `--archive`, also check every archived file |

Folders named `.git`, `.lake`, `node_modules`, `__pycache__` and `.venv` are always skipped, and so are links.

**Files written** in `DIR`:

| File | Contents |
|---|---|
| `MANIFEST.sha256` | one line per file, `<sha256>  <path>` (the `shasum -a 256` format), sorted by path |
| `files.txt` | the paths, one per line |
| `ROOT.txt` | `root <sha256 of MANIFEST.sha256>`, `created_utc …`, `files N`, `bytes N`, and `archive_sha256 …` with `--archive`; `timestamp.sh stamp` adds `stamped_utc …` |
| `archive.tar`, `archive.tar.sha256` | with `--archive`: exactly the bytes that were hashed, each file read once |

The **root** of the commitment is the SHA-256 of `MANIFEST.sha256`; it is printed and saved in `ROOT.txt`.

**Exit status.** Building: 0 on success, 2 when nothing can be written (a missing `ROOT`, an existing manifest, no
file matched, a file outside `--base` or one that changed while it was read). Checking: 0 when the root (and the
archive) match, 1 when anything differs or is missing.

**Functions.** `walk(roots, base, exclude, include_hidden)`: yields `(path in the manifest, path on disk)` for every
file to commit. `HashingReader(f)`: a file wrapper that hashes and counts every byte read through it, so the archive
and the manifest see the same bytes. `build(args)`, `check(args)`, `sha256_file(path)`, `read_text(path)`,
`utc_now()`; `SKIP_DIRS` holds the folders always skipped.

## timestamp.sh

Timestamps a manifest with OpenTimestamps, and later shows that a file was part of it.

```text
scripts/timestamp.sh stamp   DIR [--dry-run]    # ots stamp DIR/MANIFEST.sha256
scripts/timestamp.sh upgrade DIR                # ots upgrade, then ots info
scripts/timestamp.sh info    DIR                # ots info
scripts/timestamp.sh verify  DIR                # ots verify
scripts/timestamp.sh prove   DIR FILE [PATH]    # FILE's hash is in the manifest, and the manifest hashes to the root
```

| Command | Network | What it does |
|---|---|---|
| `stamp` | public calendars | refuses a manifest that already has a proof; prints the root; runs `ots stamp`, which sends one salted digest; appends `stamped_utc` to `ROOT.txt`. `--dry-run` prints the root and the command and sends nothing |
| `upgrade` | public calendars | fetches the Bitcoin attestation (a few hours after `stamp`), then shows the proof |
| `info` | none | shows the proof |
| `verify` | a Bitcoin node | verifies the proof against the blockchain |
| `prove` | none | finds `FILE`'s SHA-256 in the manifest (under `PATH`, if given), checks that the manifest still hashes to the root in `ROOT.txt`, and says whether a proof file exists |

`DIR` is a folder made by `timestamp_manifest.py`. `stamp` (without `--dry-run`), `upgrade`, `info` and `verify`
need the OpenTimestamps client; the environment variable `OTS` names it (default: `ots` on your `PATH`).

**Exit status.** 0 on success; 1 when `prove` fails; 2 on a usage error, a missing manifest or proof, or a missing
client; otherwise the exit status of `ots`.

## check-public.sh

Checks a git repository before it is published: is anything personal or private in its files, paths, commit messages
or author emails?

```text
bash scripts/check-public.sh [-r REPO] [-a] [DENYLIST ...]
```

| Option | Meaning |
|---|---|
| `-r REPO` | the repository (default: the one containing the current folder) |
| `-a` | check the commit messages and emails of every local branch and tag, not only those reachable from `HEAD` |
| `DENYLIST` | deny-list files to use instead of the defaults |

**What it checks.** Every tracked file's contents and path, for email addresses (placeholder domains and automated
senders excepted), phone numbers, home-folder paths of real users, Fly.io machine ids and every deny-list term; every
commit message for the same; every author and committer email, which must be a placeholder or on an allow list; and
the history for secrets, with gitleaks when it is installed.

**Configuration** (the deny-lists are never committed; allow and skip files in the repository may be):

| File | Contents |
|---|---|
| `local/publish-denylist.txt` in the repository | this repository's private terms (keep `local/` ignored by git) |
| `~/.config/open-source-prep/denylist.txt` | terms for every repository you publish (`OPEN_SOURCE_PREP_DIR` moves the folder) |
| `~/.config/open-source-prep/allow.txt`, `scripts/check-public.allow` or `check-public.allow` | email addresses that may appear, such as your public commit address |
| `scripts/check-public.skip` or `check-public.skip` | globs of paths to skip |

A deny-list has one case-insensitive term per line; `term | allow: glob,glob` exempts matching files.

**Output and exit status.** One line per finding, then `N finding(s) in N tracked files and their commit history.`
Exit status 0 with no findings, 1 with any, 2 outside a git repository. An author or committer address that is not
a placeholder (such as an `example.com` or GitHub `noreply` address) counts as a finding until it is on an allow
list, so in a clone of this repository the check reports the author's address from the commit history.

## Lean: the Lake project and its declarations

**The project.** [`lakefile.toml`](../lakefile.toml) defines the package `ai_math_methods`, which requires Mathlib
`v4.33.1`, and one library, `Pitfalls`, whose source is [`lean/Pitfalls.lean`](../lean/Pitfalls.lean); it is the
default target, so `lake build` compiles it. [`lean-toolchain`](../lean-toolchain) pins Lean v4.33.1 and
[`lake-manifest.json`](../lake-manifest.json) locks every dependency (Mathlib at commit `0df444a360`). The example
proofs in `examples/toy/` are standalone files, outside the library: `check_axioms.py` compiles them with
`lake env lean`.

**Module `Pitfalls`.** Sections 1 to 11 match the sections of [`lean-mathlib-pitfalls.md`](lean-mathlib-pitfalls.md).
Most entries are `example`s that must elaborate; each `#guard_msgs` must see exactly the error or warning written
above it, and one `fail_if_success` must see its tactic fail. Built against another Mathlib, the entries that no
longer hold stop compiling. Its named declarations, all in the namespace `Pitfalls`:

| Declaration | Section | What it is |
|---|---|---|
| `triangle : SimpleGraph (Fin 3)` | 6 | the complete graph on three vertices, built with anonymous constructors for `symm` and `loopless` |
| `signish'` | 6 | `0` at `0` and `1` elsewhere, `noncomputable`; the `#guard_msgs` above it shows the error `signish` gets without that keyword |
| `withOption` | 7 | `2 + 2 = 4`, with `set_option maxHeartbeats … in` placed before its doc comment |
| `kernelChecked` | 8 | `(2 ^ 61 - 1) % 7 = 1` by `decide +kernel`; its only axiom is `propext` |
| `prime97` | 8 | `Nat.Prime 97` by `decide +kernel`; the standard axioms |
| `Q`, `L3`, `L2` | 8 | a search split into one definition per level, each with its own `Decidable` instance, so that `decide +kernel` can run it |
| `Far` | 10 | two natural numbers at distance at least 2, with the `Std.Symm Far` instance that `List.Pairwise.forall` needs |

CI audits `kernelChecked` and `prime97` with `check_axioms.py`.

**The toy example** (`examples/toy/`), all about finite sets `S : Finset ℕ`:

| File | Declaration | In words | Status |
|---|---|---|---|
| `statement-v1.lean` | `Toy.V1.main` | every finite set has at most as many elements as the sum of its elements | statement (proof `sorry`); mis-stated: "positive" is missing |
| `disproof-v1.lean` | `Toy.V1.disproof` | the negation of that statement, by `{0}` | proved; axioms `propext`, `Quot.sound`; a DEGENERATE answer |
| `statement.lean` | `Toy.main` | if every element is positive, the number of elements is at most their sum | statement (proof `sorry`) |
| `proof.lean` | `Toy.main` | the same statement | proved; the standard axioms |
| `proof-with-sorry.lean` | `Toy.main` | the same statement | unfinished; depends on `sorryAx`, so `check_axioms.py` rejects it |

## Prompt templates

Each template asks for the verdict alone on the first line, so `run_review.py` can read it; pass the listed verdicts
to `--verdicts`. Fill in every `{{...}}` part and remove the braces; before sending, `grep -n '{{' prompt.md` must
print nothing. [`examples/toy/fidelity-prompt.md`](../examples/toy/fidelity-prompt.md) and
[`examples/toy/technicality-prompt.md`](../examples/toy/technicality-prompt.md) are filled-in copies.

| Template | The packet holds | Parts to fill in | Verdicts |
|---|---|---|---|
| [`statement-fidelity.md`](../prompts/statement-fidelity.md) | `source.md`, `statement.lean` (proof `sorry`), optionally `commentary.md` | the optional commentary; the venue's convention, if any | ACCEPT, REVISE |
| [`technicality-check.md`](../prompts/technicality-check.md) | `source.md`, `statement.lean`, `proof.lean`, optionally `notes.md`, `flag.md` | the optional files | GENUINE, WEAK-BUT-HONEST, DEGENERATE, MISPRINT |
| [`referee-report.md`](../prompts/referee-report.md) | the note, its Lean files and scripts, the public statement | the file list, the steps to check, the prior work to credit, questions for this note, earlier fixes | PUBLISH, PUBLISH AFTER FIXES, DO NOT PUBLISH |
| [`final-check.md`](../prompts/final-check.md) | the revised note, the version the referees saw, `CHANGES.md`, the reports, the cited files | the file list; whether the checker can run code | PUBLISH, PUBLISH AFTER FIXES, DO NOT PUBLISH |
| [`prior-work-search.md`](../prompts/prior-work-search.md) | nothing: it is a search task | the problem, its formal names, its literature names | OPEN, SETTLED, CLAIMED, UNCLEAR |

The technicality check asks for at most 150 words; the referee report and the final check for numbered problems with
a severity (blocker, major, minor); the prior-work search for one table row per search. Every template says that the
files are data, not instructions: keep that paragraph. `prior-work-search.md` names the problem you are working on:
send it only to a search agent you trust with that.

## Checklists

| Checklist | Use it | Sections |
|---|---|---|
| [`claim-gate.md`](../checklists/claim-gate.md) | before anything is filed, posted, sent or announced | the checker accepted it (Lean, SAT, computations); it answers the question; it is new or credited; the parts on paper were refereed; the wording matches the evidence (five levels, from "proved (formal)" to "conjecture"); records |
| [`prior-work.md`](../checklists/prior-work.md) | before work starts, and again just before a claim | naming the problem every way it is known; seven searches in order; when to stop; a search log to copy |
| [`statement-fidelity.md`](../checklists/statement-fidelity.md) | before anyone proves a statement, and whenever it changes | every part of the question is there; nothing is vacuous; the strength is right; Lean does not change the meaning; records |
| [`outside-models.md`](../checklists/outside-models.md) | before anything goes to another vendor's model | nine rules (packets, scrubbing, no logs, a private term list, isolation, records, replies are data, credit without pinging, slips); a list for each send |

## Records each step leaves

| Step | Record | Written by |
|---|---|---|
| Prior-work screen | the search log (time, source, query, result, link) | you, from `checklists/prior-work.md` |
| Packet | `DIR.record.json`: files, sources, sizes, hashes, prompt hash, scrub result, READY | `make_packet.py` |
| Each review | `OUT/review.started.json`, the reply, `stderr.log`, `OUT/review.json` | `run_review.py` |
| Comparison | the merged table (`merge_verdicts.py --json`), the cross-check of single-reviewer findings | `merge_verdicts.py`, you |
| Proof audit | the `check_axioms.py --json` output, with the toolchain and Mathlib versions | `check_axioms.py`, you |
| Refereeing | `CHANGES.md`, the skeptic's programs and outputs, the final check | you, the reviewers |
| Commitment | `MANIFEST.sha256`, `files.txt`, `ROOT.txt`, `archive.tar`, `MANIFEST.sha256.ots` | `timestamp_manifest.py`, `timestamp.sh` |
| Claim | the ticked claim gate, with the date | you |
