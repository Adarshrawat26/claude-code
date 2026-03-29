#!/usr/bin/env python3
"""
Merge live-captured chat training samples into train/val JSONL files.

Usage:
  python merge_live_data.py
  python merge_live_data.py --consume
  python merge_live_data.py --live data/live_train.jsonl --train data/train.jsonl --val data/val.jsonl
"""

import argparse
import json
import random
from pathlib import Path


def read_jsonl(path: Path):
  if not path.exists():
    return []

  rows = []
  with path.open("r", encoding="utf-8") as f:
    for line in f:
      line = line.strip()
      if not line:
        continue
      try:
        rows.append(json.loads(line))
      except json.JSONDecodeError:
        continue
  return rows


def write_jsonl(path: Path, rows):
  path.parent.mkdir(parents=True, exist_ok=True)
  with path.open("w", encoding="utf-8") as f:
    for row in rows:
      f.write(json.dumps(row, ensure_ascii=False) + "\n")


def signature(example: dict) -> str:
  messages = example.get("messages", [])
  user = ""
  assistant = ""
  for msg in messages:
    if msg.get("role") == "user" and not user:
      user = (msg.get("content") or "").strip()
    if msg.get("role") == "assistant" and not assistant:
      assistant = (msg.get("content") or "").strip()
  return f"{user}\n---\n{assistant}"


def is_valid(example: dict) -> bool:
  messages = example.get("messages")
  if not isinstance(messages, list) or len(messages) < 2:
    return False
  roles = {m.get("role") for m in messages if isinstance(m, dict)}
  return "user" in roles and "assistant" in roles


def main():
  parser = argparse.ArgumentParser(description="Merge live chat data into train/val JSONL")
  parser.add_argument("--live", default="data/live_train.jsonl", help="Path to live dataset")
  parser.add_argument("--train", default="data/train.jsonl", help="Path to train dataset")
  parser.add_argument("--val", default="data/val.jsonl", help="Path to validation dataset")
  parser.add_argument("--val-ratio", type=float, default=0.1, help="Validation split ratio")
  parser.add_argument("--seed", type=int, default=42, help="Shuffle seed")
  parser.add_argument("--consume", action="store_true", help="Clear live file after successful merge")
  args = parser.parse_args()

  live_path = Path(args.live)
  train_path = Path(args.train)
  val_path = Path(args.val)

  live_rows = [row for row in read_jsonl(live_path) if is_valid(row)]
  if not live_rows:
    print("No valid live examples found. Nothing to merge.")
    return

  train_rows = [row for row in read_jsonl(train_path) if is_valid(row)]
  val_rows = [row for row in read_jsonl(val_path) if is_valid(row)]

  existing = {signature(row) for row in train_rows}
  existing.update(signature(row) for row in val_rows)

  new_rows = []
  for row in live_rows:
    sig = signature(row)
    if sig and sig not in existing:
      new_rows.append(row)
      existing.add(sig)

  if not new_rows:
    print("No new examples after deduplication.")
    return

  random.seed(args.seed)
  random.shuffle(new_rows)

  val_count = max(1, int(len(new_rows) * args.val_ratio)) if len(new_rows) > 1 else 0
  add_val = new_rows[:val_count]
  add_train = new_rows[val_count:]

  train_rows.extend(add_train)
  val_rows.extend(add_val)

  write_jsonl(train_path, train_rows)
  write_jsonl(val_path, val_rows)

  if args.consume:
    live_path.parent.mkdir(parents=True, exist_ok=True)
    live_path.write_text("", encoding="utf-8")

  print(f"Merged {len(new_rows)} new examples")
  print(f"  Added to train: {len(add_train)}")
  print(f"  Added to val:   {len(add_val)}")
  print(f"  Train total:    {len(train_rows)}")
  print(f"  Val total:      {len(val_rows)}")


if __name__ == "__main__":
  main()
