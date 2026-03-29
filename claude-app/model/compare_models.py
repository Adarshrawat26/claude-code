#!/usr/bin/env python3
"""
Compare your Gasha model against bigger models side-by-side.

Usage:
  python compare_models.py                          # Your model vs Ollama 3B
  python compare_models.py --vs ollama:llama3.2:3b  # vs specific Ollama model
  python compare_models.py --vs anthropic            # vs Claude (needs API key)
  python compare_models.py --vs openai               # vs GPT (needs API key)
  python compare_models.py --prompt "your question"  # custom single question
"""
import json
import urllib.request
import os
import sys
import time
import textwrap

# ─── Config ───────────────────────────────────────────────────────────────

YOUR_MODEL_URL = "http://localhost:8080/v1/chat/completions"
YOUR_MODEL_NAME = "Gasha 1B (fine-tuned)"
YOUR_MODEL_ID = "mlx-community/Llama-3.2-1B-Instruct-4bit"

OLLAMA_URL = "http://localhost:11434/v1/chat/completions"

SYSTEM = "You are a helpful AI assistant. Be structured, concise, and accurate."

BENCHMARK_PROMPTS = [
    {"cat": "Math", "q": "If x + 1/x = 5, find x^2 + 1/x^2. Show your work."},
    {"cat": "Logic", "q": "You have 3 switches outside a room and 1 bulb inside. You can enter the room only once. How do you identify which switch controls the bulb?"},
    {"cat": "Code", "q": "Write a Python function to find the longest substring without repeating characters."},
    {"cat": "Design", "q": "How would you design a URL shortener? Keep it to 5-6 bullet points."},
    {"cat": "Creative", "q": "Explain quantum computing to a 10-year-old in 3 sentences."},
    {"cat": "Real-world", "q": "I have eggs, bread, onion, and tomato. Suggest a quick meal with steps."},
]

# ─── Model Callers ────────────────────────────────────────────────────────

def call_local(prompt: str, model_id: str = YOUR_MODEL_ID, url: str = YOUR_MODEL_URL) -> tuple[str, float]:
    payload = json.dumps({
        "model": model_id,
        "messages": [
            {"role": "system", "content": SYSTEM},
            {"role": "user", "content": prompt},
        ],
        "max_tokens": 512,
        "temperature": 0.7,
        "stream": False,
    }).encode()

    req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"})
    start = time.time()
    with urllib.request.urlopen(req, timeout=120) as resp:
        data = json.loads(resp.read())
    elapsed = time.time() - start
    return data["choices"][0]["message"]["content"], elapsed


def call_ollama(prompt: str, model: str = "llama3.2:3b") -> tuple[str, float]:
    return call_local(prompt, model_id=model, url=OLLAMA_URL)


def call_anthropic(prompt: str) -> tuple[str, float]:
    key = os.environ.get("ANTHROPIC_API_KEY", "")
    if not key:
        return "[SKIP] Set ANTHROPIC_API_KEY to compare", 0.0

    payload = json.dumps({
        "model": "claude-sonnet-4-20250514",
        "max_tokens": 512,
        "system": SYSTEM,
        "messages": [{"role": "user", "content": prompt}],
    }).encode()

    req = urllib.request.Request(
        "https://api.anthropic.com/v1/messages",
        data=payload,
        headers={
            "Content-Type": "application/json",
            "x-api-key": key,
            "anthropic-version": "2023-06-01",
        },
    )
    start = time.time()
    with urllib.request.urlopen(req, timeout=120) as resp:
        data = json.loads(resp.read())
    elapsed = time.time() - start
    return data["content"][0]["text"], elapsed


def call_openai(prompt: str) -> tuple[str, float]:
    key = os.environ.get("OPENAI_API_KEY", "")
    if not key:
        return "[SKIP] Set OPENAI_API_KEY to compare", 0.0

    payload = json.dumps({
        "model": "gpt-4o-mini",
        "messages": [
            {"role": "system", "content": SYSTEM},
            {"role": "user", "content": prompt},
        ],
        "max_tokens": 512,
        "temperature": 0.7,
    }).encode()

    req = urllib.request.Request(
        "https://api.openai.com/v1/chat/completions",
        data=payload,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {key}",
        },
    )
    start = time.time()
    with urllib.request.urlopen(req, timeout=120) as resp:
        data = json.loads(resp.read())
    elapsed = time.time() - start
    return data["choices"][0]["message"]["content"], elapsed


# ─── Scoring ──────────────────────────────────────────────────────────────

def auto_score(question: str, answer: str) -> dict:
    """Quick heuristic score (same logic as the quality gate)."""
    score = 0
    notes = []

    # Length (0-20): not too short, not bloated
    length = len(answer)
    if length < 30:
        score += 2; notes.append("very short")
    elif length < 100:
        score += 8; notes.append("short")
    elif length < 1500:
        score += 20
    else:
        score += 14; notes.append("verbose")

    # Structure (0-20): uses paragraphs, lists, code blocks
    has_structure = any(c in answer for c in ["\n\n", "- ", "1.", "```", "**"])
    score += 18 if has_structure else 8

    # Relevance (0-20): keyword overlap
    q_words = set(w.lower() for w in question.split() if len(w) > 3)
    if q_words:
        a_lower = answer.lower()
        match_ratio = sum(1 for w in q_words if w in a_lower) / len(q_words)
        score += int(match_ratio * 20)

    # No garbage (0-20): repetition check
    words = answer.split()
    if len(words) > 20:
        chunks = set()
        dupes = 0
        for i in range(len(words) - 4):
            chunk = " ".join(words[i:i+5])
            if chunk in chunks:
                dupes += 1
            chunks.add(chunk)
        rep_ratio = dupes / max(len(chunks), 1)
        if rep_ratio > 0.2:
            score += 0; notes.append("repetitive")
        else:
            score += 20
    else:
        score += 15

    # Coherence (0-20): ends properly
    stripped = answer.strip()
    if stripped and stripped[-1] in ".!?)>`\"'":
        score += 20
    elif stripped and stripped[-1] == ":":
        score += 10; notes.append("cut off?")
    else:
        score += 5; notes.append("abrupt ending")

    return {"score": score, "notes": notes}


# ─── Display ──────────────────────────────────────────────────────────────

WIDTH = 78

def wrap_text(text: str, indent: str = "  ", width: int = WIDTH - 4) -> str:
    lines = []
    for line in text.split("\n"):
        if line.strip().startswith(("```", "- ", "* ", "|")) or line.strip() == "":
            lines.append(f"{indent}{line}")
        else:
            wrapped = textwrap.fill(line, width=width, initial_indent=indent, subsequent_indent=indent)
            lines.append(wrapped)
    return "\n".join(lines)


def print_comparison(cat: str, question: str, results: list[tuple[str, str, float, dict]]):
    print(f"\n{'='*WIDTH}")
    print(f"  [{cat}] {question[:WIDTH-10]}")
    print(f"{'='*WIDTH}")

    for model_name, answer, elapsed, scores in results:
        print(f"\n  --- {model_name} ({elapsed:.1f}s) --- score: {scores['score']}/100 {' '.join(scores['notes'])}")
        print(f"{'─'*WIDTH}")
        trimmed = answer[:1500] + ("..." if len(answer) > 1500 else "")
        print(wrap_text(trimmed))

    # Winner
    if len(results) >= 2:
        scores_list = [(r[0], r[3]["score"]) for r in results]
        scores_list.sort(key=lambda x: x[1], reverse=True)
        if scores_list[0][1] > scores_list[1][1]:
            print(f"\n  >> Winner: {scores_list[0][0]} ({scores_list[0][1]} vs {scores_list[1][1]})")
        elif scores_list[0][1] == scores_list[1][1]:
            print(f"\n  >> Tie: {scores_list[0][1]} each")
        print()


# ─── Main ─────────────────────────────────────────────────────────────────

def main():
    args = sys.argv[1:]

    # Parse --vs flag
    opponent = "ollama:llama3.2:3b"
    custom_prompt = None
    i = 0
    while i < len(args):
        if args[i] == "--vs" and i + 1 < len(args):
            opponent = args[i + 1]
            i += 2
        elif args[i] == "--prompt" and i + 1 < len(args):
            custom_prompt = args[i + 1]
            i += 2
        else:
            i += 1

    # Pick the opponent caller
    if opponent == "anthropic":
        opp_name = "Claude Sonnet"
        opp_fn = call_anthropic
    elif opponent == "openai":
        opp_name = "GPT-4o-mini"
        opp_fn = call_openai
    elif opponent.startswith("ollama:"):
        model_tag = opponent.split(":", 1)[1]
        opp_name = f"Ollama {model_tag}"
        opp_fn = lambda p: call_ollama(p, model=model_tag)
    else:
        opp_name = f"Ollama {opponent}"
        opp_fn = lambda p: call_ollama(p, model=opponent)

    prompts = [{"cat": "Custom", "q": custom_prompt}] if custom_prompt else BENCHMARK_PROMPTS

    print(f"\n{'#'*WIDTH}")
    print(f"  MODEL COMPARISON: {YOUR_MODEL_NAME}  vs  {opp_name}")
    print(f"  {len(prompts)} prompts")
    print(f"{'#'*WIDTH}")

    your_total = 0
    opp_total = 0
    your_wins = 0
    opp_wins = 0
    ties = 0

    for prompt in prompts:
        results = []

        # Your model
        try:
            ans, elapsed = call_local(prompt["q"])
            sc = auto_score(prompt["q"], ans)
            results.append((YOUR_MODEL_NAME, ans, elapsed, sc))
            your_total += sc["score"]
        except Exception as e:
            results.append((YOUR_MODEL_NAME, f"[ERROR] {e}", 0, {"score": 0, "notes": ["error"]}))

        # Opponent
        try:
            ans, elapsed = opp_fn(prompt["q"])
            sc = auto_score(prompt["q"], ans)
            results.append((opp_name, ans, elapsed, sc))
            opp_total += sc["score"]
        except Exception as e:
            results.append((opp_name, f"[ERROR] {e}", 0, {"score": 0, "notes": ["error"]}))

        print_comparison(prompt["cat"], prompt["q"], results)

        if len(results) == 2:
            s1, s2 = results[0][3]["score"], results[1][3]["score"]
            if s1 > s2: your_wins += 1
            elif s2 > s1: opp_wins += 1
            else: ties += 1

    # Final scoreboard
    n = len(prompts)
    print(f"\n{'#'*WIDTH}")
    print(f"  FINAL SCOREBOARD")
    print(f"{'#'*WIDTH}")
    print(f"  {YOUR_MODEL_NAME:30s}  avg {your_total/n:.0f}/100  |  {your_wins} wins")
    print(f"  {opp_name:30s}  avg {opp_total/n:.0f}/100  |  {opp_wins} wins")
    if ties:
        print(f"  {'Ties':30s}  {ties}")
    print()

    if your_total > opp_total:
        diff = (your_total - opp_total) / n
        print(f"  Your model leads by {diff:.0f} points on average!")
    elif opp_total > your_total:
        diff = (opp_total - your_total) / n
        print(f"  {opp_name} leads by {diff:.0f} points. Fine-tune more to close the gap.")
    else:
        print(f"  Dead tie!")

    print(f"\n  Tip: Run with --vs anthropic or --vs openai to compare against cloud models.")
    print(f"  Tip: Run with --prompt \"your question\" to test a specific prompt.\n")


if __name__ == "__main__":
    main()
