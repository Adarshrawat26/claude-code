#!/usr/bin/env python3
"""
Download pre-made datasets from Hugging Face and convert to Gasha training format.

Usage:
    cd model && source .venv/bin/activate
    pip install datasets
    python download_dataset.py                    # default: 500 examples
    python download_dataset.py --count 1000       # more examples
    python download_dataset.py --dataset all      # all datasets
    python download_dataset.py --list             # show available datasets
"""

import argparse
import json
import random
from pathlib import Path

SYSTEM_PROMPT = """You are Gasha, a helpful AI assistant. You are helpful, harmless, and honest.
When producing code or components, wrap them in artifact tags:
<antArtifact identifier="unique-id" type="TYPE" title="TITLE">
CONTENT
</antArtifact>
Be concise, structured, and accurate."""

DATASETS = {
    "openhermes": {
        "name": "teknium/OpenHermes-2.5",
        "description": "High-quality GPT-4 generated instructions (1M examples)",
        "size": "~1M",
        "good_for": "General reasoning, coding, creative writing",
    },
    "slimorca": {
        "name": "Open-Orca/SlimOrca",
        "description": "Curated subset of OpenOrca — clean, diverse (518K)",
        "size": "~518K",
        "good_for": "Reasoning, step-by-step explanations",
    },
    "code-feedback": {
        "name": "m-a-p/Code-Feedback",
        "description": "Code instruction pairs with corrections (66K)",
        "size": "~66K",
        "good_for": "Coding, debugging, code review",
    },
    "capybara": {
        "name": "LDJnr/Capybara",
        "description": "Multi-turn conversations, high quality (16K)",
        "size": "~16K",
        "good_for": "Multi-turn chat, nuanced responses",
    },
    "no-robots": {
        "name": "HuggingFaceH4/no_robots",
        "description": "Human-written instructions, no GPT (10K)",
        "size": "~10K",
        "good_for": "Human-quality baseline, diverse tasks",
    },
}


def list_datasets():
    print("Available datasets:\n")
    for key, info in DATASETS.items():
        print(f"  {key}")
        print(f"    Source: {info['name']}")
        print(f"    Size: {info['size']}")
        print(f"    Good for: {info['good_for']}")
        print()


def download_and_convert(dataset_key: str, max_count: int) -> list[dict]:
    try:
        from datasets import load_dataset
    except ImportError:
        print("Installing 'datasets' library...")
        import subprocess
        subprocess.check_call(["pip", "install", "-q", "datasets"])
        from datasets import load_dataset

    info = DATASETS[dataset_key]
    print(f"Downloading {info['name']}...")

    examples = []

    if dataset_key == "openhermes":
        ds = load_dataset(info["name"], split=f"train[:{max_count}]")
        for row in ds:
            convos = row.get("conversations", [])
            if len(convos) < 2:
                continue
            messages = [{"role": "system", "content": SYSTEM_PROMPT}]
            for msg in convos:
                role = msg.get("from", "")
                if role == "human":
                    messages.append({"role": "user", "content": msg["value"]})
                elif role == "gpt":
                    messages.append({"role": "assistant", "content": msg["value"]})
            if any(m["role"] == "assistant" for m in messages):
                examples.append({"messages": messages})

    elif dataset_key == "slimorca":
        ds = load_dataset(info["name"], split=f"train[:{max_count}]")
        for row in ds:
            convos = row.get("conversations", [])
            if len(convos) < 2:
                continue
            messages = [{"role": "system", "content": SYSTEM_PROMPT}]
            for msg in convos:
                role = msg.get("from", "")
                if role == "human":
                    messages.append({"role": "user", "content": msg["value"]})
                elif role == "gpt":
                    messages.append({"role": "assistant", "content": msg["value"]})
            if any(m["role"] == "assistant" for m in messages):
                examples.append({"messages": messages})

    elif dataset_key == "code-feedback":
        ds = load_dataset(info["name"], split=f"train[:{max_count}]")
        for row in ds:
            query = row.get("query", "")
            answer = row.get("answer", "")
            if query and answer and len(answer) > 50:
                examples.append({
                    "messages": [
                        {"role": "system", "content": SYSTEM_PROMPT},
                        {"role": "user", "content": query},
                        {"role": "assistant", "content": answer},
                    ]
                })

    elif dataset_key == "capybara":
        ds = load_dataset(info["name"], split=f"train[:{max_count}]")
        for row in ds:
            convos = row.get("conversation", [])
            if len(convos) < 2:
                continue
            messages = [{"role": "system", "content": SYSTEM_PROMPT}]
            for msg in convos:
                role = msg.get("role", msg.get("input", ""))
                content = msg.get("content", msg.get("output", ""))
                if "human" in str(role).lower() or "user" in str(role).lower():
                    messages.append({"role": "user", "content": content})
                elif "gpt" in str(role).lower() or "assistant" in str(role).lower():
                    messages.append({"role": "assistant", "content": content})
            if any(m["role"] == "assistant" for m in messages):
                examples.append({"messages": messages})

    elif dataset_key == "no-robots":
        ds = load_dataset(info["name"], split=f"train[:{max_count}]")
        for row in ds:
            messages_raw = row.get("messages", [])
            if len(messages_raw) < 2:
                continue
            messages = [{"role": "system", "content": SYSTEM_PROMPT}]
            for msg in messages_raw:
                if msg["role"] in ("user", "assistant"):
                    messages.append({"role": msg["role"], "content": msg["content"]})
            if any(m["role"] == "assistant" for m in messages):
                examples.append({"messages": messages})

    return examples


def main():
    parser = argparse.ArgumentParser(description="Download pre-made training datasets")
    parser.add_argument("--dataset", default="openhermes",
                        help="Dataset to download (or 'all')")
    parser.add_argument("--count", type=int, default=500,
                        help="Max examples to download per dataset")
    parser.add_argument("--output", default="data/",
                        help="Output directory")
    parser.add_argument("--merge", action="store_true",
                        help="Merge into existing train.jsonl")
    parser.add_argument("--list", action="store_true",
                        help="List available datasets")
    args = parser.parse_args()

    if args.list:
        list_datasets()
        return

    output_dir = Path(args.output)
    output_dir.mkdir(parents=True, exist_ok=True)

    datasets_to_download = list(DATASETS.keys()) if args.dataset == "all" else [args.dataset]

    all_examples = []
    for ds_key in datasets_to_download:
        if ds_key not in DATASETS:
            print(f"Unknown dataset: {ds_key}. Use --list to see options.")
            continue
        examples = download_and_convert(ds_key, args.count)
        print(f"  Got {len(examples)} examples from {ds_key}")
        all_examples.extend(examples)

    if not all_examples:
        print("No examples downloaded.")
        return

    # Save standalone file
    out_file = output_dir / f"pretrained_{args.dataset}.jsonl"
    with open(out_file, "w") as f:
        for ex in all_examples:
            f.write(json.dumps(ex, ensure_ascii=False) + "\n")
    print(f"\nSaved {len(all_examples)} examples to {out_file}")

    # Optionally merge into train.jsonl
    if args.merge:
        train_file = output_dir / "train.jsonl"
        existing = set()
        existing_count = 0
        if train_file.exists():
            with open(train_file) as f:
                for line in f:
                    existing.add(line.strip()[:200])
                    existing_count += 1

        new_count = 0
        with open(train_file, "a") as f:
            for ex in all_examples:
                sig = json.dumps(ex, ensure_ascii=False)[:200]
                if sig not in existing:
                    f.write(json.dumps(ex, ensure_ascii=False) + "\n")
                    existing.add(sig)
                    new_count += 1

        print(f"Merged into {train_file}: +{new_count} new (total: {existing_count + new_count})")

    print(f"File size: {out_file.stat().st_size / 1024:.1f} KB")


if __name__ == "__main__":
    main()
