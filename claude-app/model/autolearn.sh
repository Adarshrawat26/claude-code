#!/usr/bin/env bash
# ─── Gasha Auto-Learn Daemon v2 (Quality Gate) ────────────────────────────
#
# The Quality Gate layer (lib/quality-gate.ts) scores every response in
# real-time as users chat. Only clean data lands in live_train.jsonl.
#
# This daemon periodically merges that clean data and retrains.
#
# Usage:
#   ./autolearn.sh              # Run once (check + retrain if needed)
#   ./autolearn.sh --watch      # Loop forever, check every 6 hours
#   ./autolearn.sh --watch 2    # Loop, check every 2 hours
# ───────────────────────────────────────────────────────────────────────────
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$SCRIPT_DIR"

DATA_DIR="data"
LIVE_FILE="$DATA_DIR/live_train.jsonl"
REJECTED_FILE="$DATA_DIR/rejected.jsonl"
TRAIN_FILE="$DATA_DIR/train.jsonl"
MIN_NEW_EXAMPLES=20
LOG_FILE="autolearn.log"

log() { echo "[$(date '+%Y-%m-%d %H:%M')] $1" | tee -a "$LOG_FILE"; }

count_lines() { wc -l < "$1" 2>/dev/null | tr -d ' ' || echo "0"; }

check_and_learn() {
    CLEAN_COUNT=$(count_lines "$LIVE_FILE")
    REJECTED_COUNT=$(count_lines "$REJECTED_FILE")

    log "Quality Gate: $CLEAN_COUNT clean + $REJECTED_COUNT rejected"

    if [ "$CLEAN_COUNT" -lt "$MIN_NEW_EXAMPLES" ]; then
        log "Not enough clean data ($CLEAN_COUNT < $MIN_NEW_EXAMPLES). Skipping."
        return 0
    fi

    TOTAL=$((CLEAN_COUNT + REJECTED_COUNT))
    if [ "$TOTAL" -gt 0 ]; then
        PASS_RATE=$((CLEAN_COUNT * 100 / TOTAL))
        log "Quality Gate pass rate: ${PASS_RATE}%"
    fi

    log "Enough clean data! Starting retrain..."

    # Activate venv
    if [ -d ".venv" ]; then
        source .venv/bin/activate
    fi

    # Step 1: Merge clean live data
    log "Merging clean data..."
    python merge_live_data.py --consume 2>&1 | tee -a "$LOG_FILE"

    TRAIN_COUNT=$(count_lines "$TRAIN_FILE")
    log "Training set: $TRAIN_COUNT examples"

    # Step 2: Retrain LoRA
    log "Training LoRA adapter..."
    python -m mlx_lm.lora --config lora_mlx_config.yaml 2>&1 | tail -5 | tee -a "$LOG_FILE"

    # Step 3: Restart MLX server with new adapter
    MLX_PID=$(lsof -ti:8080 2>/dev/null || true)
    if [ -n "$MLX_PID" ]; then
        log "Restarting MLX server..."
        kill "$MLX_PID" 2>/dev/null || true
        sleep 2
    fi

    MODEL=$(grep '^model:' lora_mlx_config.yaml | awk '{print $2}')
    nohup python -m mlx_lm server \
        --model "$MODEL" \
        --adapter-path adapters \
        --port 8080 \
        > /tmp/mlx_server.log 2>&1 &

    sleep 3
    if curl -s http://localhost:8080/health | grep -q "ok"; then
        log "Model updated and serving!"
    else
        log "Warning: MLX server may not have started"
    fi

    # Step 4: Clear the rejected file (already logged, no longer needed)
    if [ -f "$REJECTED_FILE" ]; then
        REJECT_ARCHIVE="$DATA_DIR/rejected_$(date '+%Y%m%d_%H%M').jsonl"
        mv "$REJECTED_FILE" "$REJECT_ARCHIVE"
        log "Archived rejected data to $REJECT_ARCHIVE"
    fi

    log "Auto-learn cycle complete."
}

# ─── Main ────────────────────────────────────────────────────────────

if [ "${1:-}" = "--watch" ]; then
    HOURS="${2:-6}"
    SECS=$((HOURS * 3600))
    log "Auto-learn daemon started (Quality Gate v2). Checking every ${HOURS}h."
    log "Min clean examples to trigger retrain: $MIN_NEW_EXAMPLES"
    while true; do
        check_and_learn || log "Error during auto-learn cycle"
        log "Sleeping ${HOURS}h..."
        sleep "$SECS"
    done
else
    check_and_learn
fi
