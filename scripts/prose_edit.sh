#!/usr/bin/env bash
# Lightweight prose-edit path — for edits that touch no numbers, tables, or figures.
#
# Usage: scripts/prose_edit.sh ORIGINAL.docx EDITED.docx
#
# ORIGINAL is the fresh Drive download you made your edits on; EDITED is the
# patched copy. The path runs:
#
#   1. prose-check   — asserts (machine-readable) that table cell text, image
#                      parts, and the multiset of numeric tokens are identical
#                      between ORIGINAL and EDITED; reports the changed
#                      paragraphs for a human to eyeball. If any number moved,
#                      stop and use the full gate instead.
#   2. gate --skip-claims — grammar + structure. The claims step is skipped
#                      because step 1 proved no numeric token moved.
#   3. upload        — timestamp guard included (a Drive edit newer than our
#                      last upload aborts, regardless of edit kind).
#   4. round trip    — re-download and verify ALL CHECKS PASS.
#
# If step 1 fails, run scripts/gate_manuscript.sh EDITED.docx (full gate,
# claims included) instead — the edit is not prose-only.
set -uo pipefail

ORIGINAL="${1:?usage: prose_edit.sh ORIGINAL.docx EDITED.docx}"
EDITED="${2:?usage: prose_edit.sh ORIGINAL.docx EDITED.docx}"
REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO"

echo "=== 1. prose-check (numbers/tables/figures unchanged) ==="
if ! python3 scripts/mspipeline/sync.py prose-check "$ORIGINAL" "$EDITED"; then
  echo "PROSE EDIT ABORTED — edit touches numbers, tables, or figures."
  echo "Use: scripts/gate_manuscript.sh $EDITED  (full gate, claims included)"
  exit 1
fi

echo
echo "=== 2. gate (grammar + structure; claims skipped by prose-check) ==="
if ! scripts/gate_manuscript.sh "$EDITED" --skip-claims; then
  echo "PROSE EDIT ABORTED — gate failed."
  exit 1
fi

echo
echo "=== 3. upload ==="
if ! python3 scripts/mspipeline/sync.py upload "$EDITED"; then
  echo "PROSE EDIT ABORTED — upload guard refused (likely a newer Drive edit)."
  exit 1
fi

echo
echo "=== 4. round trip: re-download and verify ==="
RD="$(mktemp --suffix=.docx)"
if ! python3 scripts/mspipeline/sync.py download "$RD"; then
  echo "PROSE EDIT FAILED — re-download failed; check the live doc manually."
  exit 1
fi
if python3 scripts/mspipeline/sync.py verify "$RD"; then
  echo "PROSE EDIT COMPLETE — uploaded and verified on the re-download: $RD"
else
  echo "PROSE EDIT FAILED — verifier did not pass on the re-download."
  exit 1
fi
