#!/usr/bin/env bash
set -euo pipefail

# Continual local learning loop:
# 1) merge freshly captured live chats
# 2) run a short LoRA update
# 3) repeat every N minutes

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$SCRIPT_DIR"

INTERVAL_MINUTES="${INTERVAL_MINUTES:-30}"
ITERS="${CONTINUAL_ITERS:-80}"
MIN_NEW="${MIN_NEW_EXAMPLES:-10}"

echo "Starting continual learning loop"
echo "  Interval: ${INTERVAL_MINUTES}m"
echo "  Train iters per cycle: ${ITERS}"
echo "  Minimum new examples: ${MIN_NEW}"
echo

while true; do
  LIVE_COUNT=$(wc -l < data/live_train.jsonl 2>/dev/null || echo 0)
  if [[ "$LIVE_COUNT" -lt "$MIN_NEW" ]]; then
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] Not enough new examples (${LIVE_COUNT} < ${MIN_NEW}), skipping cycle"
    echo "Sleeping ${INTERVAL_MINUTES} minutes..."
    sleep "$((INTERVAL_MINUTES * 60))"
    continue
  fi

  echo "[$(date '+%Y-%m-%d %H:%M:%S')] Merge live data"
  python3 merge_live_data.py --consume

  echo "Training short continual update (${ITERS} iters)"
  python3 train.py --iters "$ITERS" --resume adapters/adapters.safetensors || true

  echo "Sleeping ${INTERVAL_MINUTES} minutes..."
  sleep "$((INTERVAL_MINUTES * 60))"
done
