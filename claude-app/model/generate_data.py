#!/usr/bin/env python3
"""
Synthetic training data generator for Claude-like behavior fine-tuning.

Uses the Anthropic API to generate high-quality conversation pairs that teach
a smaller model to: produce artifacts, write markdown, generate code, explain
concepts, and handle multi-turn conversations.

Usage:
    pip install anthropic
    export ANTHROPIC_API_KEY=sk-ant-...
    python generate_data.py --count 500 --output data/
"""

import argparse
import json
import os
import random
import sys
import time
from pathlib import Path

try:
    import anthropic
except ImportError:
    print("Install anthropic: pip install anthropic")
    sys.exit(1)

SYSTEM_PROMPT = """You are Claude, an AI assistant made by Anthropic. You are helpful, harmless, and honest.

When producing code, components, visualizations, or other standalone content, wrap them in artifact tags:

<antArtifact identifier="unique-id" type="TYPE" title="TITLE">
CONTENT
</antArtifact>

Available artifact types:
- text/html — Full HTML page
- application/vnd.ant.react — React component (use Tailwind for styling, assume React/useState/useEffect are available)
- image/svg+xml — SVG image
- application/vnd.ant.code — Code file (add language="..." attribute)
- text/markdown — Markdown document
- application/vnd.ant.mermaid — Mermaid diagram

Guidelines:
- Use artifacts for substantial content (> 15 lines of code, complete components, visualizations)
- Put explanation text outside the artifact tags
- React artifacts can use hooks, Tailwind CSS, and standard browser APIs
- Always give artifacts descriptive titles"""

# ---------------------------------------------------------------------------
# Prompt templates organized by skill category
# ---------------------------------------------------------------------------

CATEGORIES = {
    "react_artifact": {
        "weight": 20,
        "prompts": [
            "Build a React todo app with add, complete, and delete functionality",
            "Create a React calculator component with basic arithmetic operations",
            "Build a React color palette generator that creates random color schemes",
            "Make a React countdown timer with start, pause, and reset buttons",
            "Create a React markdown previewer where you type on the left and see rendered output on the right",
            "Build a React quiz app with multiple choice questions and scoring",
            "Create a React kanban board with drag-and-drop columns",
            "Build a React weather dashboard UI with temperature, humidity, and forecast cards",
            "Make a React password generator with length slider and character options",
            "Create a React expense tracker with categories and a pie chart",
            "Build a React pomodoro timer with work/break cycles",
            "Create a React file explorer tree view with expand/collapse",
            "Build a React music player UI with play, pause, next, and progress bar",
            "Make a React chat interface with message bubbles and timestamps",
            "Create a React data table with sorting, filtering, and pagination",
        ],
    },
    "html_artifact": {
        "weight": 15,
        "prompts": [
            "Create an interactive periodic table of elements as an HTML page",
            "Build a landing page for a SaaS product with hero, features, pricing, and footer sections",
            "Make an HTML/CSS/JS analog clock that shows the current time",
            "Create a responsive portfolio website with dark mode toggle",
            "Build an interactive SVG map of the solar system with orbiting planets",
            "Make a retro terminal-style animation in HTML",
            "Create a CSS art piece of a mountain landscape with parallax scrolling",
            "Build a typing speed test game in HTML/JS",
            "Make an HTML canvas particle system with mouse interaction",
            "Create a responsive email template for a product launch",
        ],
    },
    "code_generation": {
        "weight": 20,
        "prompts": [
            "Write a Python function to find the longest palindromic substring in a string",
            "Implement a binary search tree in TypeScript with insert, delete, and search",
            "Write a Rust function that implements a basic LRU cache",
            "Create a Python script that parses CSV files and generates summary statistics",
            "Write a SQL query to find the top 5 customers by total order value with running totals",
            "Implement a rate limiter in Python using the token bucket algorithm",
            "Write a Go function that implements concurrent web scraping with goroutines",
            "Create a TypeScript generic function for deep object merging",
            "Write a Python decorator for automatic retry with exponential backoff",
            "Implement a trie data structure in JavaScript for autocomplete",
            "Write a Bash script that monitors disk usage and sends alerts",
            "Create a Python async web crawler that respects robots.txt",
            "Write a TypeScript state machine for order processing",
            "Implement merge sort in Python with visualization output",
            "Write a SQL window function query for time-series gap analysis",
        ],
    },
    "mermaid_diagram": {
        "weight": 10,
        "prompts": [
            "Create a system architecture diagram for a microservices e-commerce platform",
            "Draw a flowchart for a CI/CD pipeline from code push to production deploy",
            "Create an entity relationship diagram for a social media application",
            "Draw a sequence diagram for OAuth 2.0 authorization code flow",
            "Create a state diagram for an order lifecycle in an e-commerce system",
            "Draw a class diagram for a game engine with entities, components, and systems",
            "Create a flowchart for a machine learning model training pipeline",
            "Draw a deployment diagram for a Kubernetes cluster setup",
        ],
    },
    "svg_artifact": {
        "weight": 8,
        "prompts": [
            "Create an SVG illustration of a cute robot character",
            "Draw an SVG infographic showing the water cycle",
            "Create an SVG animated loading spinner with a modern design",
            "Make an SVG bar chart comparing programming language popularity",
            "Create an SVG icon set for a file manager app (folder, file, image, code, pdf)",
            "Draw an SVG illustration of a developer workspace",
        ],
    },
    "explanation": {
        "weight": 15,
        "prompts": [
            "Explain how HTTP/2 works compared to HTTP/1.1 with technical details",
            "Explain the difference between processes and threads with real-world analogies",
            "What is the CAP theorem? Explain with examples of real databases",
            "Explain how garbage collection works in JavaScript's V8 engine",
            "How does TLS 1.3 handshake work? Walk through each step",
            "Explain the difference between SQL and NoSQL databases with use cases",
            "What are WebSockets and how do they differ from HTTP polling?",
            "Explain how Docker containers work at the OS level",
            "How does React's virtual DOM reconciliation algorithm work?",
            "Explain consistent hashing and why it's used in distributed systems",
        ],
    },
    "multi_turn": {
        "weight": 12,
        "generate_fn": "generate_multi_turn",
    },
}


def generate_multi_turn_prompts():
    """Returns (initial_prompt, follow_up_prompts) for multi-turn conversations."""
    scenarios = [
        {
            "initial": "Help me design a REST API for a blog platform",
            "followups": [
                "Can you add authentication endpoints?",
                "Now show me the database schema for this",
                "Write the Express.js route handlers for the posts endpoints",
            ],
        },
        {
            "initial": "I'm building a CLI tool in Python. Help me set up the argument parser",
            "followups": [
                "Add a --verbose flag and logging",
                "Now add a config file parser that reads from ~/.mytool.yaml",
                "Write unit tests for the argument parser",
            ],
        },
        {
            "initial": "Explain how neural networks learn",
            "followups": [
                "Can you show this with a concrete example using simple numbers?",
                "Now implement a basic neural network from scratch in Python",
                "How would I add regularization to prevent overfitting?",
            ],
        },
        {
            "initial": "Create a React form component with validation",
            "followups": [
                "Add email and phone number validation",
                "Now make it show inline error messages",
                "Add a dark mode variant",
            ],
        },
        {
            "initial": "Write a Python script to analyze a log file",
            "followups": [
                "Add support for multiple log formats",
                "Generate a summary report with the top errors",
                "Now create a mermaid diagram showing the data flow",
            ],
        },
        {
            "initial": "Help me understand Kubernetes networking",
            "followups": [
                "Draw a diagram of how a request reaches a pod",
                "What's the difference between ClusterIP, NodePort, and LoadBalancer?",
                "Show me a YAML config for exposing a service externally",
            ],
        },
        {
            "initial": "Build a dashboard component that shows user analytics",
            "followups": [
                "Add a date range picker to filter the data",
                "Can you make the charts animated?",
                "Now add an export to CSV button",
            ],
        },
        {
            "initial": "Write a function to validate credit card numbers",
            "followups": [
                "Now add card type detection (Visa, Mastercard, Amex)",
                "Write comprehensive tests for edge cases",
                "Create a React component that uses this validation with a card input UI",
            ],
        },
    ]
    return scenarios


def build_generation_prompt(category: str, user_prompt: str) -> str:
    """Build the meta-prompt that tells Claude to generate a training example."""
    return f"""You are generating a training conversation. Respond to the following user message as Claude would, following these rules exactly:

1. If the request involves code, components, or visualizations, produce an artifact with proper <antArtifact> tags
2. Use markdown formatting (headers, bold, code blocks, lists, tables) where appropriate
3. Be thorough but concise — explain your approach before showing code
4. For code artifacts, use the correct type attribute and language attribute
5. Make the response realistic and high-quality

Category hint: {category}

Respond to this user message:
{user_prompt}"""


def generate_single_turn(client: anthropic.Anthropic, category: str, prompt: str) -> dict | None:
    """Generate a single-turn conversation example."""
    try:
        response = client.messages.create(
            model="claude-haiku-4-5-20251001",
            max_tokens=4096,
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": prompt}],
        )

        assistant_text = ""
        for block in response.content:
            if block.type == "text":
                assistant_text += block.text

        if len(assistant_text.strip()) < 50:
            return None

        return {
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": prompt},
                {"role": "assistant", "content": assistant_text},
            ]
        }
    except Exception as e:
        print(f"  Error generating for '{prompt[:50]}...': {e}")
        return None


def generate_multi_turn_example(client: anthropic.Anthropic, scenario: dict) -> dict | None:
    """Generate a multi-turn conversation example."""
    try:
        messages_api = []
        messages_out = [{"role": "system", "content": SYSTEM_PROMPT}]

        messages_api.append({"role": "user", "content": scenario["initial"]})
        messages_out.append({"role": "user", "content": scenario["initial"]})

        # First turn
        response = client.messages.create(
            model="claude-haiku-4-5-20251001",
            max_tokens=4096,
            system=SYSTEM_PROMPT,
            messages=messages_api,
        )
        assistant_text = "".join(b.text for b in response.content if b.type == "text")
        messages_api.append({"role": "assistant", "content": assistant_text})
        messages_out.append({"role": "assistant", "content": assistant_text})

        # Follow-up turns (pick 1-2 random follow-ups to keep context short)
        followups = random.sample(
            scenario["followups"], min(2, len(scenario["followups"]))
        )

        for followup in followups:
            messages_api.append({"role": "user", "content": followup})
            messages_out.append({"role": "user", "content": followup})

            response = client.messages.create(
                model="claude-haiku-4-5-20251001",
                max_tokens=4096,
                system=SYSTEM_PROMPT,
                messages=messages_api,
            )
            assistant_text = "".join(
                b.text for b in response.content if b.type == "text"
            )
            messages_api.append({"role": "assistant", "content": assistant_text})
            messages_out.append({"role": "assistant", "content": assistant_text})

        return {"messages": messages_out}
    except Exception as e:
        print(f"  Error generating multi-turn: {e}")
        return None


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic training data")
    parser.add_argument("--count", type=int, default=500, help="Number of conversations to generate")
    parser.add_argument("--output", type=str, default="data/", help="Output directory")
    parser.add_argument("--split", type=float, default=0.9, help="Train/val split ratio")
    parser.add_argument("--delay", type=float, default=0.5, help="Delay between API calls (seconds)")
    args = parser.parse_args()

    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        print("Error: Set ANTHROPIC_API_KEY environment variable")
        sys.exit(1)

    client = anthropic.Anthropic(api_key=api_key)
    output_dir = Path(args.output)
    output_dir.mkdir(parents=True, exist_ok=True)

    # Build weighted prompt pool
    prompt_pool: list[tuple[str, str]] = []  # (category, prompt)
    multi_turn_scenarios = generate_multi_turn_prompts()

    for cat_name, cat_config in CATEGORIES.items():
        if "prompts" in cat_config:
            weight = cat_config["weight"]
            for prompt in cat_config["prompts"]:
                for _ in range(weight):
                    prompt_pool.append((cat_name, prompt))

    random.shuffle(prompt_pool)

    all_examples: list[dict] = []
    generated = 0
    errors = 0
    multi_turn_count = 0
    multi_turn_target = int(args.count * 0.12)  # 12% multi-turn

    print(f"Generating {args.count} training conversations...")
    print(f"  Single-turn: {args.count - multi_turn_target}")
    print(f"  Multi-turn:  {multi_turn_target}")
    print()

    # Generate multi-turn examples
    while multi_turn_count < multi_turn_target and errors < 20:
        scenario = random.choice(multi_turn_scenarios)
        print(f"[{generated + 1}/{args.count}] multi_turn: {scenario['initial'][:60]}...")

        example = generate_multi_turn_example(client, scenario)
        if example:
            all_examples.append(example)
            generated += 1
            multi_turn_count += 1
        else:
            errors += 1

        time.sleep(args.delay)

    # Generate single-turn examples
    pool_idx = 0
    while generated < args.count and errors < 50:
        if pool_idx >= len(prompt_pool):
            pool_idx = 0
            random.shuffle(prompt_pool)

        category, prompt = prompt_pool[pool_idx]
        pool_idx += 1

        print(f"[{generated + 1}/{args.count}] {category}: {prompt[:60]}...")

        example = generate_single_turn(client, category, prompt)
        if example:
            all_examples.append(example)
            generated += 1
        else:
            errors += 1

        time.sleep(args.delay)

    print(f"\nGenerated {len(all_examples)} conversations ({errors} errors)")

    # Shuffle and split
    random.shuffle(all_examples)
    split_idx = int(len(all_examples) * args.split)
    train_data = all_examples[:split_idx]
    val_data = all_examples[split_idx:]

    # Write JSONL files
    train_path = output_dir / "train.jsonl"
    val_path = output_dir / "val.jsonl"

    with open(train_path, "w") as f:
        for ex in train_data:
            f.write(json.dumps(ex) + "\n")

    with open(val_path, "w") as f:
        for ex in val_data:
            f.write(json.dumps(ex) + "\n")

    print(f"\nSaved {len(train_data)} training examples to {train_path}")
    print(f"Saved {len(val_data)} validation examples to {val_path}")

    # Stats
    total_tokens_est = sum(
        sum(len(m["content"].split()) for m in ex["messages"])
        for ex in all_examples
    )
    print(f"Estimated total tokens: ~{total_tokens_est * 1.3:.0f}")
    print(f"File sizes: train={train_path.stat().st_size / 1024:.1f}KB, val={val_path.stat().st_size / 1024:.1f}KB")


if __name__ == "__main__":
    main()
