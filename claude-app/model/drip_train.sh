#!/usr/bin/env bash
# ─── Drip Training ─────────────────────────────────────────────────────
#
# Trains your model in tiny bursts (20 steps at a time), then pauses
# to let your laptop breathe. Won't crash your M2 8GB.
#
# Usage:
#   ./drip_train.sh           # 5 rounds (= 100 total steps)
#   ./drip_train.sh 10        # 10 rounds (= 200 total steps)
#   ./drip_train.sh 20 60     # 20 rounds, 60s cooldown between each
# ───────────────────────────────────────────────────────────────────────
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$SCRIPT_DIR"

ROUNDS="${1:-5}"
COOLDOWN="${2:-30}"
CONFIG="lora_micro_config.yaml"
VENV_DIR=".venv"

echo "╔═══════════════════════════════════════════╗"
echo "║        DRIP TRAINING (gentle mode)        ║"
echo "╠═══════════════════════════════════════════╣"
echo "║  Rounds:     $ROUNDS x 20 steps = $((ROUNDS * 20)) total       ║"
echo "║  Cooldown:   ${COOLDOWN}s between rounds            ║"
echo "║  RAM usage:  ~2GB peak                    ║"
echo "╚═══════════════════════════════════════════╝"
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

for i in $(seq 1 "$ROUNDS"); do
    echo ""
    echo "── Round $i / $ROUNDS ──────────────────────────────"
    echo "   Training 20 steps..."
    echo ""

    python -m mlx_lm.lora --config "$CONFIG" 2>&1 | tail -8

    echo ""
    echo "   Round $i done. Adapter saved."

    if [ "$i" -lt "$ROUNDS" ]; then
        echo "   Cooling down ${COOLDOWN}s (letting RAM free up)..."
        sleep "$COOLDOWN"
    fi
done

echo ""
echo "╔═══════════════════════════════════════════╗"
echo "║  Drip training complete!                  ║"
echo "║  Total steps: $((ROUNDS * 20))                          ║"
echo "║  Adapter at:  adapters/                   ║"
echo "╚═══════════════════════════════════════════╝"
echo ""
echo "To serve: python -m mlx_lm server --model mlx-community/Llama-3.2-1B-Instruct-4bit --adapter-path adapters --port 8080"
