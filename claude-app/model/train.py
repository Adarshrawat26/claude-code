#!/usr/bin/env python3
"""
LoRA fine-tuning script for MLX on Apple Silicon.

Trains a LoRA adapter on synthetic Claude-like conversation data
to teach a base model artifact creation, code generation, and
markdown formatting behavior.

Usage:
    pip install mlx mlx-lm
    python train.py                           # Uses lora_config.yaml defaults
    python train.py --iters 500 --lr 2e-5     # Override specific params
    python train.py --config lora_config_1gb.yaml --max-memory-gb 1   # ~1GB RAM, ~3–5 min
"""

import argparse
import json
import math
import sys
import time
import types
from pathlib import Path

import yaml

try:
    import mlx.core as mx
    import mlx.nn as nn
    from mlx.utils import tree_flatten
    import mlx.optimizers as optim
    from mlx_lm import load, generate
    from mlx_lm.tuner.lora import LoRALinear
    from mlx_lm.tuner.trainer import TrainingArgs, train as mlx_train
    from mlx_lm.tuner.datasets import load_dataset, CacheDataset
except ImportError:
    print("Install MLX: pip install mlx mlx-lm")
    print("Requires Apple Silicon (M1/M2/M3)")
    sys.exit(1)


def load_config(config_path: str = "lora_config.yaml") -> dict:
    """Load training configuration from YAML file."""
    with open(config_path) as f:
        config = yaml.safe_load(f)
    return config


def apply_lora(model, config: dict):
    """Apply LoRA adapters to the specified target modules."""
    lora_params = config.get("lora_parameters", {})
    rank = lora_params.get("rank", 8)
    alpha = lora_params.get("alpha", 16)
    scale = lora_params.get("scale", alpha)
    dropout = lora_params.get("dropout", 0.05)
    num_lora_layers = config.get("lora_layers", 16)
    targets = set(config.get("lora_targets", ["q_proj", "v_proj"]))

    # Only apply LoRA to the last N layers to save memory
    total_layers = len(model.model.layers)
    start_layer = max(0, total_layers - num_lora_layers)

    lora_modules = 0
    for i in range(start_layer, total_layers):
        layer = model.model.layers[i]
        attn = layer.self_attn

        for target in targets:
            if hasattr(attn, target):
                original = getattr(attn, target)
                lora_layer = LoRALinear.from_base(
                    original,
                    r=rank,
                    dropout=dropout,
                    scale=scale,
                )
                setattr(attn, target, lora_layer)
                lora_modules += 1

    model.freeze()
    # Unfreeze only LoRA parameters (unfreeze the module, not the arrays)
    for i in range(start_layer, total_layers):
        layer = model.model.layers[i]
        attn = layer.self_attn
        for target in targets:
            if hasattr(attn, target):
                mod = getattr(attn, target)
                if isinstance(mod, LoRALinear):
                    mod.unfreeze()

    trainable = sum(v.size for _, v in tree_flatten(model.trainable_parameters())) if hasattr(model, 'trainable_parameters') else 0
    total = sum(p.size for _, p in tree_flatten(model.parameters()))

    print(f"Applied LoRA to {lora_modules} modules (layers {start_layer}-{total_layers - 1})")
    print(f"  Rank: {rank}, Alpha: {alpha}, Dropout: {dropout}")
    print(f"  Total parameters: {total:,}")
    if trainable > 0:
        print(f"  Trainable parameters: {trainable:,} ({100 * trainable / total:.2f}%)")

    return model


def validate_data(data_dir: str):
    """Check that training data exists and is valid."""
    data_path = Path(data_dir)
    train_file = data_path / "train.jsonl"
    val_file = data_path / "val.jsonl"

    if not train_file.exists():
        print(f"Error: Training data not found at {train_file}")
        print("Run generate_data.py first to create the dataset.")
        sys.exit(1)

    train_count = sum(1 for _ in open(train_file))
    val_count = sum(1 for _ in open(val_file)) if val_file.exists() else 0

    print(f"Dataset: {train_count} training, {val_count} validation examples")

    # Validate format
    with open(train_file) as f:
        sample = json.loads(f.readline())
        assert "messages" in sample, "Data must have 'messages' field"
        assert len(sample["messages"]) >= 2, "Need at least 2 messages per example"
        roles = [m["role"] for m in sample["messages"]]
        assert "user" in roles and "assistant" in roles, "Need user and assistant roles"

    print("Data format validated.")
    return train_count, val_count


def estimate_training_time(num_iters: int, batch_size: int, model_name: str = "") -> str:
    """Rough estimate for Apple Silicon. 1B 4bit ~1s/iter, 3B ~3.5s/iter."""
    if "1B" in model_name or "1b" in model_name:
        secs_per_iter = 1.0
    else:
        secs_per_iter = 3.5
    total_secs = num_iters * secs_per_iter
    hours = total_secs / 3600
    if hours >= 1:
        return f"~{hours:.1f} hours"
    return f"~{total_secs / 60:.0f} minutes"


def main():
    parser = argparse.ArgumentParser(description="Fine-tune with MLX LoRA")
    parser.add_argument("--config", default="lora_config.yaml", help="Config file path")
    parser.add_argument("--model", type=str, help="Override model name/path")
    parser.add_argument("--iters", type=int, help="Override number of iterations")
    parser.add_argument("--lr", type=float, help="Override learning rate")
    parser.add_argument("--batch-size", type=int, help="Override batch size")
    parser.add_argument("--data", type=str, help="Override data directory")
    parser.add_argument("--resume", type=str, help="Resume from adapter checkpoint")
    parser.add_argument("--test", action="store_true", help="Run a test generation after training")
    parser.add_argument("--max-memory-gb", type=float, default=None, help="Cap GPU/RAM usage to N GB (e.g. 1 for 1GB)")
    args = parser.parse_args()

    # Cap memory before any model loading (trainer will try to raise it; we keep the cap)
    if args.max_memory_gb is not None:
        limit_bytes = int(args.max_memory_gb * 1024 * 1024 * 1024)
        _original_set_wired = mx.set_wired_limit
        def _capped_set_wired(limit):
            return _original_set_wired(min(limit, limit_bytes))
        mx.set_wired_limit = _capped_set_wired
        mx.set_wired_limit(limit_bytes)
        print(f"Memory capped at {args.max_memory_gb} GB")

    # Load config
    config = load_config(args.config)

    # Apply CLI overrides
    if args.model:
        config["model"] = args.model
    if args.iters:
        config["num_iters"] = args.iters
    if args.lr:
        config["learning_rate"] = args.lr
    if args.batch_size:
        config["batch_size"] = args.batch_size
    if args.data:
        config["data"] = args.data

    model_name = config["model"]
    data_dir = config["data"]
    adapter_path = config["adapter_path"]
    num_iters = config["num_iters"]
    batch_size = config["batch_size"]
    lr = config["learning_rate"]

    print("=" * 60)
    print("MLX LoRA Fine-Tuning")
    print("=" * 60)
    print(f"Model:          {model_name}")
    print(f"Data:           {data_dir}")
    print(f"Adapter output: {adapter_path}")
    print(f"Iterations:     {num_iters}")
    print(f"Batch size:     {batch_size}")
    print(f"Learning rate:  {lr}")
    print(f"Estimated time: {estimate_training_time(num_iters, batch_size, model_name)}")
    print()

    # Validate data
    train_count, val_count = validate_data(data_dir)

    # Create output dir
    Path(adapter_path).mkdir(parents=True, exist_ok=True)

    # Load model and tokenizer
    print(f"\nLoading {model_name}...")
    model, tokenizer = load(model_name)
    print(f"Model loaded. Memory: {mx.metal.get_active_memory() / 1e9:.2f} GB")

    # Apply LoRA
    print("\nApplying LoRA adapters...")
    model = apply_lora(model, config)
    print(f"Memory after LoRA: {mx.metal.get_active_memory() / 1e9:.2f} GB")

    # Resume from checkpoint if specified
    if args.resume:
        print(f"\nResuming from {args.resume}...")
        model.load_weights(args.resume, strict=False)

    # Load dataset (mlx_lm expects args with .data, .train, .hf_dataset)
    print("\nLoading dataset...")
    dataset_args = types.SimpleNamespace(
        data=data_dir,
        train=True,
        hf_dataset=False,
        test=False,
    )
    train_raw, val_raw, _ = load_dataset(dataset_args, tokenizer)
    train_set = CacheDataset(train_raw) if train_raw else train_raw
    val_set = CacheDataset(val_raw) if val_raw else None

    # Training args (adapter_file = path to adapters.safetensors, steps_per_save = save_every)
    adapter_file = str(Path(adapter_path) / "adapters.safetensors")
    training_args = TrainingArgs(
        batch_size=batch_size,
        iters=num_iters,
        val_batches=25,
        steps_per_report=config.get("steps_per_report", 10),
        steps_per_eval=config.get("steps_per_eval", 100),
        steps_per_save=config.get("save_every", 200),
        adapter_file=adapter_file,
        max_seq_length=config.get("max_seq_length", 2048),
        grad_checkpoint=config.get("grad_checkpoint", True),
        grad_accumulation_steps=config.get("gradient_accumulation_steps", 1),
    )

    # Optimizer
    num_warmup = config.get("warmup_steps", 100)
    schedule = optim.cosine_decay(lr, num_iters - num_warmup, 1e-7)
    warmup = optim.linear_schedule(1e-7, lr, num_warmup)

    cos_with_warmup = optim.join_schedules([warmup, schedule], [num_warmup])
    optimizer = optim.AdamW(learning_rate=cos_with_warmup, weight_decay=config.get("weight_decay", 0.01))

    # Train
    print("\n" + "=" * 60)
    print("Starting training...")
    print("=" * 60 + "\n")

    start_time = time.time()

    mlx_train(
        model=model,
        optimizer=optimizer,
        train_dataset=train_set,
        val_dataset=val_set,
        args=training_args,
    )

    elapsed = time.time() - start_time
    print(f"\nTraining complete in {elapsed / 60:.1f} minutes")
    print(f"Adapter saved to {adapter_path}")

    # Save config alongside adapter
    with open(Path(adapter_path) / "training_config.yaml", "w") as f:
        yaml.dump(config, f)

    # Test generation
    if args.test:
        print("\n" + "=" * 60)
        print("Test generation:")
        print("=" * 60)
        test_prompt = "Create a simple React counter component"
        print(f"Prompt: {test_prompt}\n")

        response = generate(
            model,
            tokenizer,
            prompt=f"<|begin_of_text|><|start_header_id|>system<|end_header_id|>\n\nYou are Claude, a helpful AI assistant.<|eot_id|><|start_header_id|>user<|end_header_id|>\n\n{test_prompt}<|eot_id|><|start_header_id|>assistant<|end_header_id|>\n\n",
            max_tokens=1024,
        )
        print(response)


if __name__ == "__main__":
    main()
