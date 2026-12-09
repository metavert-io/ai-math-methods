# Priority timestamps with OpenTimestamps

A cheap way to be able to show, later, that your work existed by a certain time, without publishing it now. You
publish one hash; the work itself stays on your machine.

## How it works

1. `scripts/timestamp_manifest.py` hashes every file of the work (SHA-256) into a manifest, `MANIFEST.sha256`. The
   **root** of the commitment is the SHA-256 of that manifest.
2. `scripts/timestamp.sh stamp` submits the manifest to OpenTimestamps: the `ots` client hashes it locally and sends
   one digest derived from that hash (salted with a random nonce) to public calendar servers, which aggregate many
   digests and commit them to the Bitcoin blockchain. You get a proof file, `MANIFEST.sha256.ots`.
3. A few hours later, `scripts/timestamp.sh upgrade` fetches the completed proof: a path from your root to a Bitcoin
   block header. From then on anyone can check it without trusting the calendars.
4. Later, to show that a file existed by that block's time: its SHA-256 is a line of the manifest, the manifest hashes
   to the root, and the proof timestamps the root (`scripts/timestamp.sh prove`, `verify`).

## Commands

The OpenTimestamps client comes from the Python package `opentimestamps-client`, which provides the `ots` command.
Many systems refuse a plain `pip install` into their own Python; a virtual environment avoids that, and
`timestamp.sh` finds the client through `OTS`:

```bash
# Needs a network connection (it downloads the package).
python3 -m venv ~/.venvs/ots && ~/.venvs/ots/bin/pip install opentimestamps-client
export OTS=~/.venvs/ots/bin/ots
```

(`pipx install opentimestamps-client` also works, and puts `ots` on your `PATH`.) Then, for a commitment to the work
in some folders, here this repository's `docs/`, `lean/` and `examples/`:

```bash
# 1. the manifest; --archive also keeps the exact bytes, which you will need later.
#    In real use, write it to a durable folder, such as commitments/2026-01-15.
c=$(mktemp -d)/commitment
python3 scripts/timestamp_manifest.py --out "$c" --archive --ext md,lean,py,tex,json,txt docs/ lean/ examples/

# 2. stamp: one salted digest of the manifest is all that leaves your machine.
#    --dry-run shows the root and the command, and sends nothing.
scripts/timestamp.sh stamp "$c" --dry-run
```

```bash
# Needs the OpenTimestamps client and a network connection.
scripts/timestamp.sh stamp "$c"

# 3. a few hours later: fetch the Bitcoin attestation and show it
scripts/timestamp.sh upgrade "$c"
```

```bash
# 4. later: show that one file was committed (offline)
scripts/timestamp.sh prove "$c" lean/Pitfalls.lean
python3 scripts/timestamp_manifest.py --check "$c" --archive
```

```bash
# Needs the OpenTimestamps client and a Bitcoin node (see `ots --help`).
scripts/timestamp.sh verify "$c"
```

`timestamp_manifest.py` skips `.git`, `.lake`, `node_modules`, `__pycache__`, `.venv` and hidden files; `--ext`,
`--since YYYY-MM-DD`, `--max-bytes` and `--exclude` narrow it further. Paths in the manifest are relative to
`--base` (default: the current folder). Every folder you list must exist: a missing one stops the build before
anything is written.

## Rules that make it worth something

- **Keep the archive.** Working copies change. A later claim must produce the exact committed bytes; `--archive`
  writes them to `archive.tar`, read once with the hashes so the two cannot differ. Store it somewhere durable.
- **Keep the manifest private** until you need it: it lists your paths and file names. Publish only the root and,
  once upgraded, the Bitcoin block height.
- **Stamp before anything leaves.** If you will send the work to outside reviewers or post a partial result, stamp
  first.
- **Stamp again for new work.** A commitment covers what was hashed then. Make a new one for later work rather than
  editing an old folder (the scripts refuse to overwrite a manifest or a proof).

## What a timestamp shows, and what it does not

It shows that the committed bytes existed no later than the attested block. It does not show who wrote them, that
they are correct, or that nobody had the same idea earlier; and it carries no weight with a venue that credits
whoever files first. Use it as a record, alongside the claim gate, not instead of filing.

OpenTimestamps (opentimestamps.org) is a free, open protocol; its public calendars are run by independent operators.
