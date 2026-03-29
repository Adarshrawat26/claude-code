#!/usr/bin/env python3
"""
Convert Excel (.xlsx) chat export → MLX LoRA JSONL (messages format).

Expected columns (header row 1):
  - User / prompt:  user, prompt, question, input, query, message (from user)
  - Assistant:     assistant, response, answer, output, reply, bot, gasha

You can override with --user-col and --assistant-col (exact header names).

If only assistant text exists, the script classifies each row (code / explain / short / general)
and synthesizes a minimal user turn so LoRA still sees (user → assistant) pairs.

Usage:
  cd model && source .venv/bin/activate
  pip install openpyxl
  python xlsx_to_jsonl.py --input ~/Desktop/chats.xlsx --output data/from_xlsx.jsonl
  python xlsx_to_jsonl.py -i chats.xlsx -o data/from_xlsx.jsonl --preview

Then merge into train split or point lora config at a data dir that includes this file
(see mlx_lm data layout — often train.jsonl + val.jsonl in data/).
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

try:
    from openpyxl import load_workbook
except ImportError as e:
    raise SystemExit(
        "Missing openpyxl. Run: pip install openpyxl\n" + str(e)
    ) from e

# Align with app local system prompt (short; full rules live in the app at runtime).
# Vendor-doc rows teach *how* to answer product/support questions, not a new persona.
GASHA_SYSTEM = (
    "You are Gasha, the AI assistant in this app. You are not the human user. "
    "Be accurate, concise, and grounded. Do not invent user names or fake chat history. "
    "Some user questions may be about third-party products; your answers may draw on that product "
    "knowledge when helpful, but you always remain Gasha in this app. "
    "Never impersonate another company's chatbot, say you work for them, or rebrand yourself—only Gasha. "
    "For substantial code, you may use <antArtifact> tags as in the app."
)

USER_HEADER_ALIASES = frozenset(
    {
        "user",
        "prompt",
        "question",
        "input",
        "query",
        "human",
        "from_user",
        "user_message",
        # Box / support-bot style exports
        "visitor_question_prompt",
    }
)
ASSISTANT_HEADER_ALIASES = frozenset(
    {
        "assistant",
        "response",
        "answer",
        "output",
        "reply",
        "bot",
        "gasha",
        "ai",
        "model",
        "completion",
        "chatbot_response",
    }
)

# Skip assistant rows that are explicitly incomplete (bad for training)
DEFAULT_TRUNCATION_MARKERS = (
    "truncated in source",
    "full answer not captured",
    "response appears truncated",
    # Vendor export glitches / regen placeholders (bad for LoRA)
    "couldn't be verified",
    "could not be verified",
    "the previous response couldn't",
    "the agent generated a new response",
    "[system:",
)


def normalize_header(h: str | None) -> str:
    if h is None:
        return ""
    s = str(h).strip().lower()
    s = re.sub(r"[\(\)\[\]]", " ", s)
    s = re.sub(r"[^\w\s]", " ", s)
    return re.sub(r"\s+", "_", s).strip("_")


def pick_columns(headers: list[str]) -> tuple[int | None, int | None]:
    norm = [normalize_header(h) for h in headers]
    ui, ai = None, None
    for i, h in enumerate(norm):
        if h in USER_HEADER_ALIASES and ui is None:
            ui = i
        if h in ASSISTANT_HEADER_ALIASES and ai is None:
            ai = i
    # Prefer assistant column that is not the same as user
    if ui is not None and ai == ui:
        ai = None
        for i, h in enumerate(norm):
            if h in ASSISTANT_HEADER_ALIASES and i != ui:
                ai = i
                break
    # Fuzzy: Box-style "Visitor Question (Prompt)" / "Chatbot Response"
    if ai is None:
        for i, n in enumerate(norm):
            if "chatbot" in n and "response" in n:
                ai = i
                break
    if ui is None:
        for i, n in enumerate(norm):
            if "visitor" in n and "question" in n:
                ui = i
                break
            if "question" in n and "prompt" in n and "response" not in n:
                ui = i
                break
    return ui, ai


def response_looks_truncated(text: str, markers: tuple[str, ...]) -> bool:
    low = text.lower()
    return any(m in low for m in markers)


def classify_intent(text: str) -> tuple[str, str]:
    """
    Returns (intent_label, synthetic_user_message) when real user text is missing.
    """
    t = text.strip()
    low = t.lower()
    code_score = sum(
        1
        for k in (
            "```",
            "def ",
            "import ",
            "function ",
            "class ",
            "const ",
            "interface ",
            "SELECT ",
            "CREATE TABLE",
            "<html",
            "npm ",
        )
        if k in t
    )
    if code_score >= 2 or ("```" in t and len(t) > 80):
        return "code", (
            "Write a helpful technical answer. Include working code or markup where appropriate, "
            "matching the style and depth of a strong coding assistant."
        )
    if len(t) < 120 and "\n" not in t[:80]:
        return "short_chat", "Hi — reply briefly and naturally."
    if any(
        x in low
        for x in (
            "explain",
            "difference between",
            "how does",
            "what is",
            "why ",
            "overview",
            "compared to",
        )
    ):
        return "explain", "Explain this topic clearly for a developer, with structure and examples if useful."
    if re.search(r"^\s*#+\s", t) or "|" in t[:200] and "---" in t[:400]:
        return "doc_style", "Give a clear, well-structured explanation (headings, lists, examples as needed)."
    return "general", "Answer helpfully as Gasha would in a product chat."


def clean_cell(v) -> str:
    if v is None:
        return ""
    s = str(v).strip()
    return s


def row_to_example(
    user_text: str,
    assistant_text: str,
    row_index: int,
    *,
    min_assistant_len: int,
    max_assistant_len: int,
) -> dict | None:
    a = assistant_text.strip()
    if len(a) < min_assistant_len:
        return None
    if len(a) > max_assistant_len:
        a = a[: max_assistant_len - 20] + "\n…[truncated]"
    u = user_text.strip()
    intent = "paired"
    if not u:
        intent, u = classify_intent(a)
    messages = [
        {"role": "system", "content": GASHA_SYSTEM},
        {"role": "user", "content": u},
        {"role": "assistant", "content": a},
    ]
    return {
        "messages": messages,
        "meta": {"source": "xlsx", "intent": intent, "row": row_index},
    }


def main() -> None:
    p = argparse.ArgumentParser(description="XLSX → JSONL for MLX LoRA training")
    p.add_argument("-i", "--input", required=True, help="Path to .xlsx file")
    p.add_argument(
        "-o",
        "--output",
        default=None,
        help="Output .jsonl path (required unless --append-to)",
    )
    p.add_argument("--sheet", default=None, help="Sheet name (default: active sheet)")
    p.add_argument("--user-col", default=None, help="Exact header name for user column")
    p.add_argument("--assistant-col", default=None, help="Exact header name for assistant column")
    p.add_argument("--min-assistant-len", type=int, default=15)
    p.add_argument("--max-assistant-len", type=int, default=12000)
    p.add_argument("--preview", action="store_true", help="Print intent counts and skip writing")
    p.add_argument(
        "--append-to",
        default=None,
        help="Append JSONL lines to this file (e.g. data/train.jsonl) instead of --output",
    )
    p.add_argument(
        "--header-row",
        type=int,
        default=1,
        help="1-based row index of the header row (e.g. 4 for Box docs with title in rows 1–3)",
    )
    p.add_argument(
        "--keep-truncated",
        action="store_true",
        help="Keep rows whose response looks incomplete (default: skip them for cleaner training)",
    )
    args = p.parse_args()

    if not args.output and not args.append_to:
        p.error("Provide --output or --append-to")

    in_path = Path(args.input).expanduser().resolve()
    out_path = Path(args.output).expanduser().resolve() if args.output else None
    write_target = (
        Path(args.append_to).expanduser().resolve()
        if args.append_to
        else out_path
    )
    assert write_target is not None
    if not in_path.is_file():
        raise SystemExit(f"Input not found: {in_path}")

    wb = load_workbook(in_path, read_only=True, data_only=True)
    ws = wb[args.sheet] if args.sheet else wb.active

    rows_iter = ws.iter_rows(values_only=True)
    hr = max(1, args.header_row)
    for _ in range(hr - 1):
        try:
            next(rows_iter)
        except StopIteration:
            raise SystemExit(f"Sheet has fewer than {hr} rows (need header row)")
    try:
        header_cells = next(rows_iter)
    except StopIteration:
        raise SystemExit("Empty sheet (no header row)")

    headers = [clean_cell(c) for c in header_cells]
    data_start_row = hr + 1
    if args.user_col and args.assistant_col:
        try:
            ui = headers.index(args.user_col)
        except ValueError:
            raise SystemExit(f"user-col '{args.user_col}' not in headers: {headers}")
        try:
            ai = headers.index(args.assistant_col)
        except ValueError:
            raise SystemExit(f"assistant-col '{args.assistant_col}' not in headers: {headers}")
    else:
        ui, ai = pick_columns(headers)
        if ai is None:
            raise SystemExit(
                "Could not detect assistant column. Headers:\n  "
                + ", ".join(headers)
                + "\nPass --assistant-col explicitly."
            )

    examples: list[dict] = []
    counts: dict[str, int] = {}
    for ridx, row in enumerate(rows_iter, start=data_start_row):
        cells = list(row)
        if ai >= len(cells):
            continue
        assistant = clean_cell(cells[ai])
        if (
            not args.keep_truncated
            and assistant
            and response_looks_truncated(assistant, DEFAULT_TRUNCATION_MARKERS)
        ):
            continue
        user = clean_cell(cells[ui]) if ui is not None and ui < len(cells) else ""
        ex = row_to_example(
            user,
            assistant,
            ridx,
            min_assistant_len=args.min_assistant_len,
            max_assistant_len=args.max_assistant_len,
        )
        if not ex:
            continue
        intent = ex["meta"]["intent"]
        counts[intent] = counts.get(intent, 0) + 1
        # Training file: mlx_lm typically expects only messages (extra keys may be ignored)
        examples.append({"messages": ex["messages"]})

    print(f"Rows with usable assistant text: {len(examples)}")
    print("Intent breakdown:", json.dumps(counts, indent=2))

    if args.preview:
        print("--preview: not writing file")
        return

    write_target.parent.mkdir(parents=True, exist_ok=True)
    mode = "a" if args.append_to else "w"
    with write_target.open(mode, encoding="utf-8") as f:
        for ex in examples:
            f.write(json.dumps(ex, ensure_ascii=False) + "\n")
    print(f"{'Appended' if args.append_to else 'Wrote'} {len(examples)} lines → {write_target}")
    print(
        "\nNext: append or merge into data/train.jsonl, or run merge script / retrain. "
        "Example:\n  python merge_live_data.py  # if you merge patterns\n"
        "  bash drip_train.sh"
    )


if __name__ == "__main__":
    main()
