#!/usr/bin/env python3
"""Run benchmark evaluation against the local model."""
import json
import urllib.request
import sys
import time

SYSTEM = "You are Gasha, a helpful AI assistant. Be structured, concise, and accurate. Use step-by-step reasoning for complex problems."

TESTS = [
    # Reasoning
    {"id": "R1", "cat": "Reasoning", "q": "If x + 1/x = 5, find x² + 1/x²"},
    {"id": "R2", "cat": "Reasoning", "q": "You have 3 switches outside a room and 1 bulb inside. You can enter the room only once. How do you identify which switch controls the bulb?"},
    {"id": "R3", "cat": "Reasoning", "q": "If all Bloops are Razzies and some Razzies are Lazzies, can we conclude all Bloops are Lazzies?"},
    # Coding
    {"id": "C1", "cat": "Coding", "q": "Write a Python function to find the longest substring without repeating characters. Show the code and explain the approach."},
    {"id": "C2", "cat": "Coding", "q": "Reverse a linked list in-place in Python. Explain time and space complexity."},
    # System Design
    {"id": "S1", "cat": "System Design", "q": "How would you design a URL shortener like Bitly? Keep it concise."},
    # Product
    {"id": "P1", "cat": "Product", "q": "Why did most AI chat apps fail but ChatGPT succeeded? Give 3 key reasons."},
    # Agent
    {"id": "A1", "cat": "Agent", "q": "I have eggs, bread, onion, and tomato. Suggest 2 quick meals with steps."},
]

def query_mlx(prompt, max_tokens=512):
    payload = json.dumps({
        "model": "mlx-community/Llama-3.2-1B-Instruct-4bit",
        "messages": [
            {"role": "system", "content": SYSTEM},
            {"role": "user", "content": prompt},
        ],
        "max_tokens": max_tokens,
        "temperature": 0.7,
        "top_p": 0.9,
        "repetition_penalty": 1.2,
        "repetition_context_size": 256,
        "stream": False,
    }).encode()

    req = urllib.request.Request(
        "http://localhost:8080/v1/chat/completions",
        data=payload,
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=120) as resp:
        data = json.loads(resp.read())
        content = data["choices"][0]["message"]["content"]
        tokens = data.get("usage", {})
        return content, tokens

def query_ollama(prompt, max_tokens=512):
    payload = json.dumps({
        "model": "claude-local",
        "messages": [
            {"role": "system", "content": SYSTEM},
            {"role": "user", "content": prompt},
        ],
        "max_tokens": max_tokens,
        "temperature": 0.7,
        "top_p": 0.9,
        "stream": False,
    }).encode()

    req = urllib.request.Request(
        "http://localhost:11434/v1/chat/completions",
        data=payload,
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=120) as resp:
        data = json.loads(resp.read())
        content = data["choices"][0]["message"]["content"]
        tokens = data.get("usage", {})
        return content, tokens

provider = sys.argv[1] if len(sys.argv) > 1 else "ollama"
query_fn = query_ollama if provider == "ollama" else query_mlx
model_name = "Ollama claude-local (3B)" if provider == "ollama" else "MLX 1B base"

print(f"{'='*70}")
print(f"  GASHA MODEL EVALUATION — {model_name}")
print(f"{'='*70}\n")

for test in TESTS:
    print(f"┌─ [{test['id']}] {test['cat']}")
    print(f"│  Q: {test['q'][:80]}{'...' if len(test['q']) > 80 else ''}")
    print(f"├{'─'*69}")

    start = time.time()
    try:
        response, tokens = query_fn(test["q"])
        elapsed = time.time() - start
        tok_count = tokens.get("completion_tokens", "?")

        for line in response.split("\n"):
            print(f"│  {line}")

        print(f"├{'─'*69}")
        print(f"│  ⏱ {elapsed:.1f}s | {tok_count} tokens")
    except Exception as e:
        print(f"│  ERROR: {e}")

    print(f"└{'─'*69}\n")
