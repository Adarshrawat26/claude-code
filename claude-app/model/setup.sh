#!/usr/bin/env bash
set -euo pipefail

# One-command setup: install dependencies, build model, register with Ollama
# Usage: bash setup.sh [--skip-training] [--count 500]

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$SCRIPT_DIR"

SKIP_TRAINING=false
DATA_COUNT=500

while [[ $# -gt 0 ]]; do
    case $1 in
        --skip-training) SKIP_TRAINING=true; shift ;;
        --count) DATA_COUNT="$2"; shift 2 ;;
        *) echo "Unknown arg: $1"; exit 1 ;;
    esac
done

echo "=================================================="
echo "  Claude Local Model Setup"
echo "=================================================="
echo

# 1. Check Python
if ! command -v python3 &>/dev/null; then
    echo "Error: python3 not found. Install Python 3.10+."
    exit 1
fi

# 2. Check Apple Silicon
if [[ "$(uname -m)" != "arm64" ]]; then
    echo "Warning: MLX requires Apple Silicon (M1/M2/M3)."
    echo "Training will only work on Apple Silicon Macs."
fi

# 3. Install Python dependencies
echo "[1/6] Installing Python dependencies..."
pip3 install -q anthropic mlx mlx-lm pyyaml numpy huggingface-hub 2>/dev/null || {
    echo "Failed to install packages. Try: pip3 install anthropic mlx mlx-lm pyyaml"
    exit 1
}

# 4. Check Anthropic API key
if [[ -z "${ANTHROPIC_API_KEY:-}" ]]; then
    if [[ -f ../.env ]]; then
        export "$(grep ANTHROPIC_API_KEY ../.env | xargs)"
    fi
fi

if [[ -z "${ANTHROPIC_API_KEY:-}" ]]; then
    echo "Error: ANTHROPIC_API_KEY not set."
    echo "  export ANTHROPIC_API_KEY=sk-ant-..."
    exit 1
fi

# 5. Generate training data
if [[ ! -f data/train.jsonl ]]; then
    echo
    echo "[2/6] Generating training data ($DATA_COUNT conversations)..."
    echo "  This calls the Anthropic API (costs ~\$2-5)"
    python3 generate_data.py --count "$DATA_COUNT" --output data/
else
    echo "[2/6] Training data already exists. Skipping generation."
    echo "  $(wc -l < data/train.jsonl) training examples"
fi

# 6. Train the model
if [[ "$SKIP_TRAINING" == "false" ]]; then
    echo
    echo "[3/6] Fine-tuning with MLX LoRA..."
    echo "  This takes 2-4 hours on M2 8GB"
    echo "  Memory usage: ~5.5GB peak"
    python3 train.py --test
else
    echo "[3/6] Skipping training (--skip-training flag)"
fi

# 7. Export model
if [[ -d adapters/ ]] && ls adapters/*.safetensors &>/dev/null 2>&1; then
    echo
    echo "[4/6] Exporting model..."
    python3 export.py --skip-gguf
else
    echo "[4/6] No adapter found. Skipping export."
    echo "  (Run training first, or use base model with Ollama)"
fi

# 8. Install Ollama
echo
echo "[5/6] Setting up Ollama..."
if command -v ollama &>/dev/null; then
    echo "  Ollama already installed: $(ollama --version)"
else
    echo "  Installing Ollama..."
    if [[ "$(uname)" == "Darwin" ]]; then
        brew install ollama 2>/dev/null || {
            echo "  Download Ollama from https://ollama.com/download"
            echo "  Or: curl -fsSL https://ollama.com/install.sh | sh"
        }
    else
        curl -fsSL https://ollama.com/install.sh | sh
    fi
fi

# 9. Register with Ollama
echo
echo "[6/6] Registering model with Ollama..."
if command -v ollama &>/dev/null; then
    # Start Ollama if not running
    if ! pgrep -x ollama &>/dev/null; then
        echo "  Starting Ollama server..."
        ollama serve &>/dev/null &
        sleep 3
    fi

    # If we have a fused GGUF, update Modelfile to point to it
    GGUF_FILE=$(find exported/ -name "*.gguf" 2>/dev/null | head -1)
    if [[ -n "$GGUF_FILE" ]]; then
        sed "s|^FROM .*|FROM $GGUF_FILE|" Modelfile > /tmp/claude-local-modelfile
        ollama create claude-local -f /tmp/claude-local-modelfile
    else
        # Use base model from Ollama registry
        echo "  No GGUF found. Pulling base model from Ollama..."
        ollama pull llama3.2:3b
        sed "s|^FROM .*|FROM llama3.2:3b|" Modelfile > /tmp/claude-local-modelfile
        ollama create claude-local -f /tmp/claude-local-modelfile
    fi

    echo
    echo "=================================================="
    echo "  Setup complete!"
    echo "=================================================="
    echo
    echo "  Test: ollama run claude-local"
    echo "  API:  curl http://localhost:11434/v1/chat/completions"
    echo
    echo "  The model is now available in the chat app"
    echo "  under the model selector as 'Local Claude'"
    echo
else
    echo "  Ollama not installed. Install from https://ollama.com"
fi
