#!/usr/bin/env python3
"""
Export fine-tuned model for Ollama deployment.

Steps:
  1. Fuse LoRA adapter weights into the base model
  2. Convert fused model to GGUF format (Q4_K_M quantization)
  3. Print instructions for Ollama registration

Usage:
    python export.py
    python export.py --adapter adapters/ --output exported/
    python export.py --quantize Q4_K_M
"""

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

import yaml

try:
    from mlx_lm import load
    from mlx_lm.tuner.lora import LoRALinear
    import mlx.core as mx
    import mlx.nn as nn
except ImportError:
    print("Install MLX: pip install mlx mlx-lm")
    sys.exit(1)


def fuse_lora(model_name: str, adapter_path: str, output_path: str):
    """Fuse LoRA adapter into base model weights."""
    print(f"Loading base model: {model_name}")
    model, tokenizer = load(model_name)

    print(f"Loading adapter: {adapter_path}")
    adapter_weights = mx.load(str(Path(adapter_path) / "adapters.safetensors"))

    # Apply adapter weights
    model.load_weights(list(adapter_weights.items()), strict=False)

    # De-LoRA: fuse the A and B matrices into the original weight
    fused_count = 0
    for name, module in model.named_modules():
        if isinstance(module, LoRALinear):
            fused_weight = module.weight + (module.lora_b @ module.lora_a) * module.scale
            module.weight = fused_weight
            fused_count += 1

    print(f"Fused {fused_count} LoRA modules")

    # Save fused model
    output = Path(output_path)
    output.mkdir(parents=True, exist_ok=True)

    print(f"Saving fused model to {output}")
    weights = dict(mx.utils.tree_flatten(model.parameters()))
    mx.savez(str(output / "model.npz"), **weights)

    # Save tokenizer
    tokenizer.save_pretrained(str(output))

    # Save config
    config_src = Path(model_name) if Path(model_name).exists() else None
    if config_src and (config_src / "config.json").exists():
        shutil.copy(config_src / "config.json", output / "config.json")

    print(f"Fused model saved to {output}")
    return output


def convert_to_gguf(model_path: str, output_path: str, quantize: str = "Q4_K_M"):
    """Convert MLX model to GGUF format using llama.cpp tools."""
    gguf_path = Path(output_path) / f"claude-local-{quantize.lower()}.gguf"

    # Check if llama-cpp conversion tool is available
    convert_script = shutil.which("convert_hf_to_gguf.py") or shutil.which("python3")

    print(f"\nConverting to GGUF ({quantize})...")
    print(f"Output: {gguf_path}")

    # Method 1: Try mlx_lm's built-in conversion
    try:
        from mlx_lm.gguf import convert
        convert(model_path, str(gguf_path), quantize=quantize)
        print(f"GGUF file created: {gguf_path}")
        return str(gguf_path)
    except (ImportError, Exception):
        pass

    # Method 2: Use llama.cpp convert script
    llama_cpp_path = Path.home() / "llama.cpp"
    if (llama_cpp_path / "convert_hf_to_gguf.py").exists():
        cmd = [
            sys.executable,
            str(llama_cpp_path / "convert_hf_to_gguf.py"),
            model_path,
            "--outfile", str(gguf_path),
            "--outtype", quantize.lower(),
        ]
        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode == 0:
            print(f"GGUF file created: {gguf_path}")
            return str(gguf_path)
        print(f"Conversion error: {result.stderr}")

    # Method 3: Fall back to manual instructions
    print("\n" + "=" * 60)
    print("Automatic GGUF conversion not available.")
    print("Install llama.cpp and convert manually:")
    print()
    print("  git clone https://github.com/ggerganov/llama.cpp ~/llama.cpp")
    print("  cd ~/llama.cpp && make")
    print(f"  python convert_hf_to_gguf.py {model_path} \\")
    print(f"    --outfile {gguf_path} --outtype {quantize.lower()}")
    print()
    print("Or use Ollama's built-in import (no GGUF needed):")
    print(f"  ollama create claude-local -f {Path(output_path).parent / 'Modelfile'}")
    print("=" * 60)
    return None


def create_modelfile(gguf_path: str | None, model_path: str, output_dir: str):
    """Create an Ollama Modelfile."""
    modelfile_path = Path(output_dir) / "Modelfile"

    if gguf_path and Path(gguf_path).exists():
        from_line = f"FROM {gguf_path}"
    else:
        from_line = f"FROM {model_path}"

    system_prompt = """You are Claude, an AI assistant made by Anthropic. You are helpful, harmless, and honest.

When producing code, components, visualizations, or other standalone content, wrap them in artifact tags:

<antArtifact identifier="unique-id" type="TYPE" title="TITLE">
CONTENT
</antArtifact>

Available artifact types:
- text/html — Full HTML page
- application/vnd.ant.react — React component (use Tailwind for styling)
- image/svg+xml — SVG image
- application/vnd.ant.code — Code file (add language="..." attribute)
- text/markdown — Markdown document
- application/vnd.ant.mermaid — Mermaid diagram

Guidelines:
- Use artifacts for substantial content (> 15 lines of code, complete components, visualizations)
- Put explanation text outside the artifact tags
- React artifacts can use hooks, Tailwind CSS, and standard browser APIs
- Always give artifacts descriptive titles"""

    content = f"""{from_line}

TEMPLATE \"\"\"<|begin_of_text|><|start_header_id|>system<|end_header_id|>

{{{{ .System }}}}<|eot_id|><|start_header_id|>user<|end_header_id|>

{{{{ .Prompt }}}}<|eot_id|><|start_header_id|>assistant<|end_header_id|>

\"\"\"

SYSTEM \"\"\"{system_prompt}\"\"\"

PARAMETER temperature 0.7
PARAMETER top_p 0.9
PARAMETER top_k 40
PARAMETER num_ctx 8192
PARAMETER stop "<|eot_id|>"
PARAMETER stop "<|end_of_text|>"
"""

    with open(modelfile_path, "w") as f:
        f.write(content)

    print(f"Modelfile written to {modelfile_path}")
    return str(modelfile_path)


def main():
    parser = argparse.ArgumentParser(description="Export fine-tuned model for Ollama")
    parser.add_argument("--config", default="lora_config.yaml", help="Training config")
    parser.add_argument("--adapter", type=str, help="Adapter directory (overrides config)")
    parser.add_argument("--output", default="exported/", help="Output directory for fused model")
    parser.add_argument("--quantize", default="Q4_K_M", help="GGUF quantization level")
    parser.add_argument("--skip-fuse", action="store_true", help="Skip fusion, just convert/package")
    parser.add_argument("--skip-gguf", action="store_true", help="Skip GGUF conversion")
    args = parser.parse_args()

    config = {}
    if Path(args.config).exists():
        with open(args.config) as f:
            config = yaml.safe_load(f)

    model_name = config.get("model", "mlx-community/Llama-3.2-3B-Instruct-4bit")
    adapter_path = args.adapter or config.get("adapter_path", "adapters/")
    output_path = args.output

    print("=" * 60)
    print("Model Export Pipeline")
    print("=" * 60)
    print(f"Base model:  {model_name}")
    print(f"Adapter:     {adapter_path}")
    print(f"Output:      {output_path}")
    print(f"Quantize:    {args.quantize}")
    print()

    # Step 1: Fuse LoRA
    if not args.skip_fuse:
        if not Path(adapter_path).exists():
            print(f"Error: Adapter not found at {adapter_path}")
            print("Run train.py first.")
            sys.exit(1)
        fuse_lora(model_name, adapter_path, output_path)
    else:
        print("Skipping LoRA fusion.")

    # Step 2: Convert to GGUF
    gguf_path = None
    if not args.skip_gguf:
        gguf_path = convert_to_gguf(output_path, output_path, args.quantize)
    else:
        print("Skipping GGUF conversion.")

    # Step 3: Create Modelfile
    modelfile = create_modelfile(gguf_path, output_path, str(Path(output_path).parent))

    # Print final instructions
    print("\n" + "=" * 60)
    print("NEXT STEPS")
    print("=" * 60)
    print()
    print("1. Install Ollama (if not already):")
    print("   curl -fsSL https://ollama.com/install.sh | sh")
    print()
    print("2. Register the model:")
    print(f"   ollama create claude-local -f {modelfile}")
    print()
    print("3. Test it:")
    print("   ollama run claude-local")
    print()
    print("4. The model will be available in the chat app under 'Local Models'")
    print()


if __name__ == "__main__":
    main()
