# Scripts

Python 3.9 or later (standard library only) and Bash. The Python scripts print their options with `--help`, and
the header of each file explains it in full (for `timestamp.sh` and `check-public.sh`, see their headers). Exit
status 0 means success, 1 means a check failed, 2 means a usage error, unless noted otherwise. This page is a
summary; [`docs/reference.md`](../docs/reference.md) has every option, record format and exit status, and
[`docs/examples.md`](../docs/examples.md) shows the scripts at work.

| Script | Purpose |
|---|---|
| [`scrub_check.py`](scrub_check.py) | find private terms, paths, addresses, mentions and secrets in files, as-is and with line breaks removed |
| [`make_packet.py`](make_packet.py) | build a review packet from listed files, scrub it and its prompt, and write a record outside it |
| [`run_review.py`](run_review.py) | run one reviewer on a packet; record its verdict with the hashes of what it saw |
| [`merge_verdicts.py`](merge_verdicts.py) | compare the verdicts of several reviews of the same packet |
| [`check_axioms.py`](check_axioms.py) | audit a Lean file: red-flag scan, compile, statement guard, `#print axioms` |
| [`timestamp_manifest.py`](timestamp_manifest.py) | build or check a SHA-256 manifest (and archive) for a priority commitment |
| [`timestamp.sh`](timestamp.sh) | stamp, upgrade, show, verify and prove with OpenTimestamps |
| [`check-public.sh`](check-public.sh) | pre-publication check of a git repository (files, history, author emails) |

## scrub_check.py

```text
python3 scripts/scrub_check.py [--terms FILE ...] [--allow-email ADDR ...] [--no-builtin] [--squash] \
                               [--allow-binary] [--json] PATH [PATH ...]
```

- `PATH`: files or folders (recursive, hidden files included).
- `--terms FILE`: one case-insensitive term per line, `#` for comments; repeatable. `SCRUB_TERMS` may list more term
  files, separated by `:`. Keep these files outside every packet and repository.
- Built-in checks (off with `--no-builtin`): home folders (`/Users/NAME`, `/home/NAME`, `C:\Users\NAME`), `~/` and
  `$HOME` paths, `/Volumes/`, `/private/`, `/var/folders/`, `/mnt/`, `/media/`, `file://` URLs, email addresses
  (placeholders such as `example.com` excepted, `--allow-email` for more), `@`-mentions outside `.lean` files, and
  common secret formats.
- Every file is checked line by line and again with line breaks removed (`--squash` also removes all whitespace).
  Files that are not UTF-8 text count as hits unless `--allow-binary`.
- Output: one `HIT path:line [rule] 'match': context` line per hit, then a summary; `--json` gives
  `{files, checked, terms, hits: [{file, mode, line, rule, match, context}], ok}`.

## make_packet.py

```text
python3 scripts/make_packet.py --out DIR [--prompt FILE] [--terms FILE ...] [--record FILE] \
                               [--allow-email ADDR ...] [--squash] SRC[=NAME] [SRC[=NAME] ...]
```

- Copies each `SRC` into the new folder `DIR` (which must not exist) as `NAME` (default: the file's own name) and
  makes the copies read-only. Folders, links, hidden names, absolute names, `..` and duplicates are refused, and so
  is a missing prompt or term file, before anything is written.
- Scrubs the packet and the prompt with `scrub_check.py`. The packet is READY only if the scrub finds nothing **and**
  a term list was given (`--terms` or `SCRUB_TERMS`); otherwise NOT READY, exit 1.
- Writes the record (default `DIR.record.json`, never inside `DIR`): `{packet, created_utc, files: [{name, source,
  bytes, sha256}], prompt: {source, sha256}, scrub: {hits, terms, squash, files_checked}, status}`.

## run_review.py

```text
python3 scripts/run_review.py --packet DIR --prompt FILE --out DIR --verdicts V1,V2,... \
                              [--verdict-line first|last] [--reply-file NAME] [--timeout S] [--name NAME] \
                              -- COMMAND [ARG ...]
```

- Runs `COMMAND` with the packet as its working folder and the prompt on standard input. Its standard output becomes
  `OUT/reply.md`; with `--reply-file NAME`, the reviewer writes its answer to `OUT/NAME` (put `{reply}` in the
  arguments where that path goes) and standard output goes to `OUT/stdout.log`. Standard error goes to
  `OUT/stderr.log`.
- Before the run it writes `OUT/review.started.json` (SHA-256 of every packet file and of the prompt, start time).
- A verdict counts only if the command exits 0, the packet and prompt hashes are unchanged, and the first (or last)
  non-empty line of the reply starts with an allowed verdict. Markdown emphasis and a leading `Verdict:` are ignored;
  the longest allowed verdict that matches wins.
- Then it writes `OUT/review.json` atomically: `{reviewer, verdict, verdict_line, allowed_verdicts, inputs: {packet,
  prompt}, reply_file, reply_sha256, started_utc, finished_utc, exit_code}`, and prints the verdict.
- `OUT` must be outside the packet and must not already hold a `review.json`. One run per `OUT` at a time (lock folder
  `OUT/.lock` with the owner's process id). `--timeout` stops the reviewer's whole process group.
- Exit status: 0 with a verdict, 1 without one, 2 on a usage error.

## merge_verdicts.py

```text
python3 scripts/merge_verdicts.py [--json] OUT [OUT ...]
```

Reads each `OUT/review.json`, prints one row per reviewer (name, verdict, a fingerprint of its inputs, finish time)
and a status: AGREE (exit 0), DISAGREE (exit 3), DIFFERENT INPUTS or INCOMPLETE (exit 1). It compares verdicts only;
merging the findings is described in [`docs/refereeing.md`](../docs/refereeing.md).

## check_axioms.py

```text
python3 scripts/check_axioms.py FILE.lean --theorem NAME [--theorem NAME ...] \
                                [--guard TYPE | --guard-file FILE] [--allow AXIOM ...] \
                                [--lean "lake env lean"] [--project DIR] [--timeout S] [--scan-only] [--json]
```

- Scans the source (comments and strings removed): `debug.skipKernelTC` or any `set_option debug.` fails; `sorry`,
  `admit`, `native_decide`, `axiom` declarations, `implemented_by`, `extern`, `unsafe`, syntax and elaborator
  definitions, `run_cmd`, `#eval` and `addDecl` are listed for a person to read.
- Compiles a temporary copy with `example : TYPE := @_root_.NAME` (for `--guard`, first theorem) and
  `#print axioms NAME` appended, running `lake env lean` in the Lake project found above `FILE`.
- Passes when the file compiles, the guard type-checks, and every theorem uses only `propext`, `Classical.choice`
  and `Quot.sound` (plus `--allow`). `--json` gives `{file, scan, theorems: [{theorem, axioms, not_allowed, ok}],
  compiled, guard, ok}`.
- `FILE` must end outside any namespace or section. Not an adversarial checker: see its header.

## timestamp_manifest.py

```text
python3 scripts/timestamp_manifest.py --out DIR [--base DIR] [--since YYYY-MM-DD] [--ext md,lean,...] \
                                      [--max-bytes N] [--exclude NAME ...] [--include-hidden] [--archive] ROOT ...
python3 scripts/timestamp_manifest.py --check DIR [--archive]
```

- Writes `DIR/MANIFEST.sha256` (`shasum -a 256` format, sorted, paths relative to `--base`), `DIR/files.txt` and
  `DIR/ROOT.txt` (`root`, `created_utc`, `files`, `bytes`, and `archive_sha256` with `--archive`). The root is
  SHA-256 of `MANIFEST.sha256`. `--archive` also writes `DIR/archive.tar` with exactly the hashed bytes, and
  `DIR/archive.tar.sha256`.
- Skips `.git`, `.lake`, `node_modules`, `__pycache__`, `.venv`, and hidden files unless `--include-hidden`. Refuses
  to overwrite an existing manifest, and refuses a `ROOT` that does not exist, so a typo cannot drop work from a
  commitment.
- `--check DIR` recomputes the root; with `--archive` it also checks every archived file against the manifest.

## timestamp.sh

```text
scripts/timestamp.sh stamp   DIR [--dry-run]    # ots stamp DIR/MANIFEST.sha256 (one salted digest leaves)
scripts/timestamp.sh upgrade DIR                # ots upgrade, then ots info
scripts/timestamp.sh info    DIR                # ots info (offline)
scripts/timestamp.sh verify  DIR                # ots verify (needs a Bitcoin node)
scripts/timestamp.sh prove   DIR FILE [PATH]    # FILE's SHA-256 is in the manifest, and the manifest hashes to the root
```

Needs the OpenTimestamps client (the Python package `opentimestamps-client`;
[`docs/timestamps.md`](../docs/timestamps.md) shows how to install it); `OTS=/path/to/ots` selects another binary.
`stamp` refuses a manifest that already has a proof and records the time in `ROOT.txt`.

## check-public.sh

```text
bash scripts/check-public.sh [-r REPO] [-a] [DENYLIST ...]
```

Checks a git repository before it is published: every tracked file and path, every commit message (with `-a`, on
every branch and tag) and every author and committer email, for email addresses, phone numbers, home-folder paths
and the terms of a deny-list kept outside the repository (`local/publish-denylist.txt`, gitignored, and a personal
list in `~/.config/open-source-prep/denylist.txt`); runs gitleaks when it is installed. Run it before every push.
See its header for the file formats.
