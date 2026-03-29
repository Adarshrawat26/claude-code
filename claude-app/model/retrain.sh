#!/usr/bin/env bash
set -euo pipefail

# ─── Gasha Auto-Retrain Pipeline (v2 — Quality Gate) ──────────────────────
#
# The Quality Gate in lib/quality-gate.ts already pre-filters every response.
# By the time data reaches live_train.jsonl it is CLEAN (scored >= 55/100).
# Rejected responses go to rejected.jsonl for debugging.
#
# This script:
#   1. Merges clean live data into the main training set
#   2. Retrains LoRA adapter
#   3. Hot-swaps the running MLX server
#
# Usage:
#   ./retrain.sh              # Full pipeline
#   ./retrain.sh --merge-only # Just merge data, skip training
# ───────────────────────────────────────────────────────────────────────────

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$SCRIPT_DIR"

VENV_DIR=".venv"
DATA_DIR="data"
ADAPTER_DIR="adapters"
CONFIG="lora_mlx_config.yaml"
MLX_PORT="${MLX_PORT:-8080}"
MERGE_ONLY="${1:-}"

echo "═══════════════════════════════════════════"
echo "  Gasha Auto-Retrain Pipeline v2"
echo "  (Quality Gate — no human feedback needed)"
echo "═══════════════════════════════════════════"
echo ""

# Activate venv
if [ -d "$VENV_DIR" ]; then
  source "$VENV_DIR/bin/activate"
else
  echo "Creating venv..."
  python3 -m venv "$VENV_DIR"
  source "$VENV_DIR/bin/activate"
  pip install -q mlx mlx-lm pyyaml
fi

# Step 1: Merge quality-gated clean data into training set
echo "Step 1: Merging quality-gated clean data..."

LIVE_FILE="$DATA_DIR/live_train.jsonl"
REJECTED_FILE="$DATA_DIR/rejected.jsonl"
TRAIN_FILE="$DATA_DIR/train.jsonl"

CLEAN_COUNT=0
REJECTED_COUNT=0
if [ -f "$LIVE_FILE" ]; then
  CLEAN_COUNT=$(wc -l < "$LIVE_FILE" | tr -d ' ')
fi
if [ -f "$REJECTED_FILE" ]; then
  REJECTED_COUNT=$(wc -l < "$REJECTED_FILE" | tr -d ' ')
fi

echo "  Clean examples waiting: $CLEAN_COUNT"
echo "  Rejected (garbage):     $REJECTED_COUNT"

if [ "$CLEAN_COUNT" -gt 0 ]; then
  python merge_live_data.py --consume
else
  echo "  No new clean data to merge."
fi

TRAIN_COUNT=$(wc -l < "$TRAIN_FILE" 2>/dev/null | tr -d ' ' || echo "0")
echo "  Total training examples: $TRAIN_COUNT"

# Show quality distribution
if [ -f "$REJECTED_FILE" ] && [ "$REJECTED_COUNT" -gt 0 ]; then
  echo ""
  echo "  Quality Gate Stats:"
  TOTAL=$((CLEAN_COUNT + REJECTED_COUNT))
  if [ "$TOTAL" -gt 0 ]; then
    PASS_RATE=$((CLEAN_COUNT * 100 / TOTAL))
    echo "    Pass rate: ${PASS_RATE}% ($CLEAN_COUNT / $TOTAL)"
  fi
  echo "    (rejected saved to rejected.jsonl for debugging)"
fi

if [ "$MERGE_ONLY" = "--merge-only" ]; then
  echo ""
  echo "Done (merge only)."
  exit 0
fi

# Step 2: Retrain LoRA adapter
echo ""
echo "Step 2: Training LoRA adapter..."
echo "  Config: $CONFIG"

python -m mlx_lm.lora --config "$CONFIG" 2>&1 | tail -20

echo ""
echo "  Adapter saved to: $ADAPTER_DIR/"

# Step 3: Hot-swap the model by restarting MLX server
echo ""
echo "Step 3: Hot-swapping model..."

MLX_PID=$(lsof -ti:"$MLX_PORT" 2>/dev/null || true)
if [ -n "$MLX_PID" ]; then
  echo "  Stopping MLX server (pid $MLX_PID)..."
  kill "$MLX_PID" 2>/dev/null || true
  sleep 2
fi

MODEL=$(grep '^model:' "$CONFIG" | awk '{print $2}')
echo "  Starting MLX server with new adapter..."
nohup python -m mlx_lm server \
  --model "$MODEL" \
  --adapter-path "$ADAPTER_DIR" \
  --port "$MLX_PORT" \
  > /tmp/mlx_server.log 2>&1 &

sleep 3
if curl -s "http://localhost:$MLX_PORT/health" | grep -q "ok"; then
  echo "  MLX server running on port $MLX_PORT with updated adapter"
else
  echo "  Warning: MLX server may not have started. Check /tmp/mlx_server.log"
fi

echo ""
echo "═══════════════════════════════════════════"
echo "  Retrain complete!"
echo "═══════════════════════════════════════════"
