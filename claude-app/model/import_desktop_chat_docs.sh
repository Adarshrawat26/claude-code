#!/usr/bin/env bash
# Import the 10 vendor chat-documentation .xlsx files from Desktop into one JSONL.
# Same layout as Box: header row 4, columns "Visitor Question (Prompt)" + "Chatbot Response".
#
# Usage:
#   cd model && bash import_desktop_chat_docs.sh
#   DESKTOP=~/Desktop bash import_desktop_chat_docs.sh
#   OUT=data/my_merged.jsonl bash import_desktop_chat_docs.sh
#
# Requires: openpyxl (pip install openpyxl) and Python 3.

set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$SCRIPT_DIR"

DESKTOP="${DESKTOP:-$HOME/Desktop}"
OUT="${OUT:-data/vendor_chat_documentation_merged.jsonl}"
# Set APPEND_TO=data/train.jsonl to append into main train file instead of fresh OUT

FILES=(
  "$DESKTOP/docusign_chat_documentation_v2.xlsx"
  "$DESKTOP/fortinet_chat_documentation_v2.xlsx"
  "$DESKTOP/hubspot_chat_documentation.xlsx"
  "$DESKTOP/mongodb_chat_documentation.xlsx"
  "$DESKTOP/oracle_chat_documentation.xlsx"
  "$DESKTOP/peloton_chat_documentation.xlsx"
  "$DESKTOP/rivian_chat_documentation.xlsx"
  "$DESKTOP/toast_chat_documentation.xlsx"
  "$DESKTOP/tripadvisor_chat_documentation.xlsx"
  "$DESKTOP/yeti_chat_documentation_v2.xlsx"
)

# Optional: add Box session export
# FILES+=("$DESKTOP/box_responses_documentation.xlsx")

missing=0
for f in "${FILES[@]}"; do
  if [[ ! -f "$f" ]]; then
    echo "Missing: $f" >&2
    missing=1
  fi
done
if [[ "$missing" -ne 0 ]]; then
  echo "Fix paths or set DESKTOP=... and retry." >&2
  exit 1
fi

PY="${PYTHON:-python3}"
if [[ -x "$SCRIPT_DIR/.venv/bin/python" ]]; then
  PY="$SCRIPT_DIR/.venv/bin/python"
fi

if [[ -n "${APPEND_TO:-}" ]]; then
  exec "$PY" "$SCRIPT_DIR/batch_xlsx_to_jsonl.py" \
    --files "${FILES[@]}" \
    --header-row 4 \
    --append-to "$APPEND_TO"
else
  exec "$PY" "$SCRIPT_DIR/batch_xlsx_to_jsonl.py" \
    --files "${FILES[@]}" \
    --header-row 4 \
    -o "$OUT"
fi
