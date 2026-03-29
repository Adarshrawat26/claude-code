#!/usr/bin/env python3
"""
Merge many .xlsx files into one JSONL (or append to train.jsonl).

Example (Box documentation exports on Desktop):
  cd model && source .venv/bin/activate
  pip install openpyxl
  python batch_xlsx_to_jsonl.py \\
    --glob "~/Desktop/box*.xlsx" \\
    --header-row 4 \\
    -o data/box_chats_merged.jsonl

  # Append all into training data:
  python batch_xlsx_to_jsonl.py --glob "~/Desktop/box*.xlsx" --header-row 4 --append-to data/train.jsonl

Any extra argument is passed through to xlsx_to_jsonl.py (e.g. --preview).
"""

from __future__ import annotations

import argparse
import glob
import subprocess
import sys
from pathlib import Path


def main() -> None:
    p = argparse.ArgumentParser(description="Batch XLSX → one JSONL for MLX LoRA")
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument(
        "--glob",
        dest="pattern",
        help="Glob for .xlsx paths (quote it), e.g. '~/Desktop/box*.xlsx'",
    )
    g.add_argument(
        "--files",
        nargs="+",
        help="Explicit list of .xlsx files",
    )
    p.add_argument(
        "-o",
        "--output",
        default=None,
        help="Single merged output .jsonl (first file overwrites, rest append)",
    )
    p.add_argument(
        "--append-to",
        default=None,
        help="Append every file's rows to this path (e.g. data/train.jsonl)",
    )
    args, passthrough = p.parse_known_args()

    if not args.output and not args.append_to:
        p.error("Provide --output or --append-to")

    if args.pattern:
        pattern = str(Path(args.pattern).expanduser())
        paths = sorted(Path(p).resolve() for p in glob.glob(pattern))
        paths = [p for p in paths if p.suffix.lower() == ".xlsx" and p.is_file()]
    else:
        paths = [Path(f).expanduser().resolve() for f in args.files]

    if not paths:
        print("No .xlsx files matched.", file=sys.stderr)
        sys.exit(1)

    script = Path(__file__).resolve().parent / "xlsx_to_jsonl.py"
    py = sys.executable

    print(f"Found {len(paths)} file(s)")

    for i, xlsx in enumerate(paths):
        cmd = [
            py,
            str(script),
            "-i",
            str(xlsx),
        ]
        if args.append_to:
            cmd.extend(["--append-to", str(Path(args.append_to).expanduser().resolve())])
        else:
            out = Path(args.output).expanduser().resolve()
            if i == 0:
                cmd.extend(["-o", str(out)])
            else:
                cmd.extend(["--append-to", str(out)])
        cmd.extend(passthrough)
        print(f"\n=== {xlsx.name} ===")
        r = subprocess.run(cmd, check=False)
        if r.returncode != 0:
            print(f"Failed on {xlsx}", file=sys.stderr)
            sys.exit(r.returncode)

    print("\nDone.")


if __name__ == "__main__":
    main()
