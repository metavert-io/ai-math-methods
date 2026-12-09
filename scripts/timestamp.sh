#!/usr/bin/env bash
# Timestamp a manifest with OpenTimestamps, and later show that a file was part of it.
#
#   scripts/timestamp.sh stamp   DIR [--dry-run]   submit SHA-256(MANIFEST.sha256) to the public calendars
#   scripts/timestamp.sh upgrade DIR               fetch the Bitcoin attestation (after a few hours), then show it
#   scripts/timestamp.sh info    DIR               show the proof (offline)
#   scripts/timestamp.sh verify  DIR               verify the proof against Bitcoin (needs a Bitcoin node)
#   scripts/timestamp.sh prove   DIR FILE [PATH]   show that FILE's bytes are in the manifest under the root
#
# DIR is a folder made by scripts/timestamp_manifest.py. The `ots` client comes from
# `pip install opentimestamps-client`; set OTS to use another path. `stamp` sends one digest, and nothing
# else, to the calendars: `ots stamp` hashes the file locally. `upgrade` and `verify` contact the calendars
# or a Bitcoin node; `info` and `prove` work offline.
set -euo pipefail

OTS=${OTS:-ots}
die() { echo "timestamp.sh: $*" >&2; exit 2; }
need_dir() { [ -f "$1/MANIFEST.sha256" ] || die "$1 has no MANIFEST.sha256 (make one with timestamp_manifest.py)"; }
need_ots() { command -v "$OTS" >/dev/null 2>&1 || die "no OpenTimestamps client: pip install opentimestamps-client (or set OTS)"; }
sha() { if command -v shasum >/dev/null 2>&1; then shasum -a 256 "$1" | cut -d' ' -f1; else sha256sum "$1" | cut -d' ' -f1; fi; }

cmd=${1:-}; dir=${2:-}
if [ -z "$cmd" ] || [ -z "$dir" ]; then die "usage: timestamp.sh stamp|upgrade|info|verify|prove DIR [...] (see the header)"; fi
need_dir "$dir"
m="$dir/MANIFEST.sha256"

case "$cmd" in
  stamp)
    [ -e "$m.ots" ] && die "$m.ots exists: this manifest is already stamped"
    root=$(sha "$m")
    echo "root: $root (SHA-256 of $m)"
    if [ "${3:-}" = "--dry-run" ]; then echo "would run: $OTS stamp $m"; exit 0; fi
    need_ots
    "$OTS" stamp "$m"
    date -u +"stamped_utc %Y-%m-%dT%H:%M:%SZ" >> "$dir/ROOT.txt"
    echo "wrote $m.ots; run 'timestamp.sh upgrade $dir' in a few hours"
    ;;
  upgrade)
    need_ots; [ -f "$m.ots" ] || die "no $m.ots: stamp first"
    "$OTS" upgrade "$m.ots" || true
    "$OTS" info "$m.ots"
    ;;
  info)
    need_ots; [ -f "$m.ots" ] || die "no $m.ots"
    "$OTS" info "$m.ots"
    ;;
  verify)
    need_ots; [ -f "$m.ots" ] || die "no $m.ots"
    "$OTS" verify "$m.ots"
    ;;
  prove)
    file=${3:-}; [ -f "$file" ] || die "usage: timestamp.sh prove DIR FILE [PATH-IN-MANIFEST]"
    path=${4:-}
    digest=$(sha "$file")
    if [ -n "$path" ]; then
      line=$(awk -v d="$digest" -v p="$path" 'substr($0, 1, 64) == d && substr($0, 67) == p' "$m")
    else
      line=$(awk -v d="$digest" 'substr($0, 1, 64) == d' "$m")
    fi
    [ -n "$line" ] || { echo "FAIL: SHA-256 $digest of $file is not in $m${path:+ under $path}"; exit 1; }
    root=$(sha "$m")
    saved=$(awk '$1 == "root" {print $2}' "$dir/ROOT.txt")
    echo "file:     $file"
    echo "sha256:   $digest"
    echo "manifest: $(printf '%s\n' "$line" | head -1)"
    echo "root:     $root (SHA-256 of the manifest)"
    [ "$root" = "$saved" ] || { echo "FAIL: the manifest's hash differs from the root in ROOT.txt"; exit 1; }
    if [ -f "$m.ots" ]; then
      echo "proof:    $m.ots timestamps that root; check it with: timestamp.sh info|verify $dir"
    else
      echo "proof:    none yet ($m.ots is missing)"
    fi
    ;;
  *) die "unknown command: $cmd" ;;
esac
