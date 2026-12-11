#!/usr/bin/env bash
# Guide card-news harness — render, gate, contact sheet, caption.
#   bash harness/run.sh deck.json out [--only 1,3]
# Exit codes: 0 PASS, 1 gate FAIL, 2 render/validation error.
set -euo pipefail

if [ $# -lt 2 ]; then
  echo "usage: run.sh <deck.json> <outdir> [--only 1,3]" >&2
  exit 2
fi

DECK="$1"; OUT="$2"; shift 2
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PY="${PYTHON:-python3}"

mkdir -p "$OUT"

echo "== 1/3 render =============================================="
"$PY" "$HERE/scripts/render_guide_carousel.py" "$DECK" --outdir "$OUT" --caption "$OUT/captions.md" "$@"

echo
echo "== 2/3 quality gate ========================================"
set +e
"$PY" "$HERE/scripts/check_guide_carousel.py" "$DECK" --outdir "$OUT" --contact-sheet
STATUS=$?
set -e

echo
echo "== 3/3 artifacts ==========================================="
ls -1 "$OUT"/slides/*.png 2>/dev/null | wc -l | xargs echo "slides:"
for f in contact_sheet.jpg gate_report.md captions.md; do
  [ -f "$OUT/$f" ] && echo "  $OUT/$f"
done

exit "$STATUS"
