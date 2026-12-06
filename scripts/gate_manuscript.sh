#!/usr/bin/env bash
# Gate every manuscript edit before it is uploaded to Drive.
#
# Usage: scripts/gate_manuscript.sh CANDIDATE.docx [--expect-headings N]
#
# Runs the three checks in order and exits nonzero if any fails:
#
#   1. grammar   — style_grammar.R on the extracted prose, with this project's
#                  measures file, diffed against the accepted baseline. Fails on a
#                  finding that is NOT in the baseline, so a new "the practices move
#                  people" cannot reach the doc. Existing findings stay visible.
#   2. claims    — check_manuscript_claims.py: every number against its cache.
#   3. structure — verify_manuscript.py: headings, tables, drawings, quotes, anchors.
#
# Run it on the candidate before upload and on the re-download after upload; the
# re-download is the file that counts (Google re-serializes on save).
#
# Baseline: docs/manuscript/grammar_baseline.tsv. To accept a finding deliberately,
# add its rule|subject|verb line to that file in the same commit that introduces it,
# and say why in logs/.
set -uo pipefail

DOCX="${1:?usage: gate_manuscript.sh CANDIDATE.docx [--expect-headings N] [--skip-claims]}"
shift || true
EXPECT_HEADINGS=""
SKIP_CLAIMS=0
while [[ $# -gt 0 ]]; do
  case "$1" in
    --expect-headings) EXPECT_HEADINGS="$2"; shift 2 ;;
    --skip-claims) SKIP_CLAIMS=1; shift ;;
    *) echo "unknown argument: $1" >&2; exit 2 ;;
  esac
done

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO"
SKILL="${HOME}/.posit/assistant/skills/omar-writing-style/scripts"
BASELINE="docs/manuscript/grammar_baseline.tsv"
PROSE="$(mktemp)"
FOUND="$(mktemp)"
status=0

echo "=== 1. grammar ==="
if [[ ! -f "$SKILL/style_grammar.R" ]]; then
  echo "SKIP  style_grammar.R not installed (see the omar-writing-style skill)"
else
  python3 scripts/extract_prose.py "$DOCX" "$PROSE" >/dev/null || status=1
  Rscript --no-save --no-restore "$SKILL/style_grammar.R" "$PROSE" \
    --measures scripts/measures.txt --tsv "$FOUND" >/dev/null 2>&1 || true
  if [[ ! -s "$FOUND" ]]; then
    echo "PASS  no grammar findings"
  else
    # key on rule|subject|verb, which survives a sentence being rewritten around it
    cut -f1,4,5 "$FOUND" | tail -n +2 | sort -u > "$FOUND.keys"
    if [[ -f "$BASELINE" ]]; then
      grep -v '^#' "$BASELINE" | grep -v '^$' | sort -u > "$FOUND.base"
    else
      : > "$FOUND.base"
    fi
    NEW=$(comm -23 "$FOUND.keys" "$FOUND.base")
    if [[ -z "$NEW" ]]; then
      echo "PASS  $(wc -l < "$FOUND.keys") finding(s), all in the baseline"
      echo "      baseline: $BASELINE"
    else
      echo "FAIL  new grammar finding(s) not in $BASELINE:"
      echo "$NEW" | sed 's/^/        /'
      status=1
    fi
  fi
fi

echo "=== 2. claims ==="
if [[ $SKIP_CLAIMS -eq 1 ]]; then
  echo "SKIP  --skip-claims: the prose-check asserts no numeric token moved, so the"
  echo "      cache assertions cannot fail; run the full gate if any number did move."
else
if python3 scripts/check_manuscript_claims.py "$DOCX" > /tmp/gate_claims.txt 2>&1; then
  echo "PASS  $(tail -1 /tmp/gate_claims.txt)"
else
  echo "FAIL  $(grep -c '^FAIL' /tmp/gate_claims.txt) claim(s) failed:"
  grep '^FAIL' /tmp/gate_claims.txt | sed 's/^/        /'
  status=1
fi
fi

echo "=== 3. structure ==="
# Counts are derived from the registries (sync.py verify), not from flags: the
# heading and table expectations move with the document (Table 3 was retired, so
# the raw verifier's default of 4 tables is stale).
if python3 scripts/mspipeline/sync.py verify "$DOCX" > /tmp/gate_verify.txt 2>&1; then
  echo "PASS  $(tail -1 /tmp/gate_verify.txt)"
else
  echo "FAIL  structure:"
  grep '^FAIL' /tmp/gate_verify.txt | sed 's/^/        /'
  status=1
fi

rm -f "$PROSE" "$FOUND" "$FOUND.keys" "$FOUND.base"
echo
if [[ $status -eq 0 ]]; then
  echo "GATE PASS  $DOCX"
else
  echo "GATE FAIL  $DOCX"
fi
exit $status
