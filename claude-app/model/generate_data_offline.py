#!/usr/bin/env python3
"""
Offline training data generator — no API key required.

Creates training data from two sources:
  1. Hand-crafted high-quality examples (covers all artifact types, code, markdown)
  2. Ollama-generated examples (uses the local model to create more variety)

Usage:
    cd model && source .venv/bin/activate
    python generate_data_offline.py
    python generate_data_offline.py --skip-ollama   # hand-crafted only (instant)
    python generate_data_offline.py --extra 100      # generate 100 Ollama examples
"""

import argparse
import json
import random
import sys
import time
from pathlib import Path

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

# ──────────────────────────────────────────────────────────────────────────────
# Hand-crafted training examples
# ──────────────────────────────────────────────────────────────────────────────

HANDCRAFTED = [
    # ── React artifacts ──────────────────────────────────────────────────────
    {
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": "Build a React counter component"},
            {"role": "assistant", "content": """Here's a simple counter component with increment, decrement, and reset functionality.

<antArtifact identifier="counter-component" type="application/vnd.ant.react" title="Counter Component">
function App() {
  const [count, setCount] = useState(0);

  return (
    <div className="flex flex-col items-center justify-center min-h-screen bg-gray-900 text-white">
      <h1 className="text-4xl font-bold mb-8">Counter</h1>
      <div className="text-7xl font-mono mb-8 tabular-nums">{count}</div>
      <div className="flex gap-4">
        <button
          onClick={() => setCount(c => c - 1)}
          className="px-6 py-3 bg-red-600 hover:bg-red-700 rounded-xl text-lg font-medium transition-colors"
        >
          − Decrease
        </button>
        <button
          onClick={() => setCount(0)}
          className="px-6 py-3 bg-gray-700 hover:bg-gray-600 rounded-xl text-lg font-medium transition-colors"
        >
          Reset
        </button>
        <button
          onClick={() => setCount(c => c + 1)}
          className="px-6 py-3 bg-green-600 hover:bg-green-700 rounded-xl text-lg font-medium transition-colors"
        >
          + Increase
        </button>
      </div>
    </div>
  );
}
</antArtifact>

The component uses `useState` for the count value and Tailwind CSS for styling. The buttons modify the count with increment, decrement, and reset actions."""},
        ],
    },
    {
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": "Create a React todo list app"},
            {"role": "assistant", "content": """Here's a complete todo list with add, complete, and delete functionality.

<antArtifact identifier="todo-app" type="application/vnd.ant.react" title="Todo List App">
function App() {
  const [todos, setTodos] = useState([
    { id: 1, text: "Learn React", done: false },
    { id: 2, text: "Build a project", done: false },
  ]);
  const [input, setInput] = useState("");

  const addTodo = () => {
    if (!input.trim()) return;
    setTodos([...todos, { id: Date.now(), text: input.trim(), done: false }]);
    setInput("");
  };

  const toggleTodo = (id) => {
    setTodos(todos.map(t => t.id === id ? { ...t, done: !t.done } : t));
  };

  const deleteTodo = (id) => {
    setTodos(todos.filter(t => t.id !== id));
  };

  return (
    <div className="min-h-screen bg-gray-900 text-white p-8">
      <div className="max-w-md mx-auto">
        <h1 className="text-3xl font-bold mb-6">Todo List</h1>
        <div className="flex gap-2 mb-6">
          <input
            value={input}
            onChange={e => setInput(e.target.value)}
            onKeyDown={e => e.key === "Enter" && addTodo()}
            placeholder="Add a new task..."
            className="flex-1 bg-gray-800 rounded-lg px-4 py-2 text-white placeholder-gray-500 focus:outline-none focus:ring-2 focus:ring-blue-500"
          />
          <button onClick={addTodo} className="px-4 py-2 bg-blue-600 hover:bg-blue-700 rounded-lg font-medium transition-colors">
            Add
          </button>
        </div>
        <div className="space-y-2">
          {todos.map(todo => (
            <div key={todo.id} className="flex items-center gap-3 bg-gray-800 rounded-lg px-4 py-3 group">
              <input
                type="checkbox"
                checked={todo.done}
                onChange={() => toggleTodo(todo.id)}
                className="w-5 h-5 rounded"
              />
              <span className={`flex-1 ${todo.done ? "line-through text-gray-500" : ""}`}>
                {todo.text}
              </span>
              <button
                onClick={() => deleteTodo(todo.id)}
                className="text-red-400 hover:text-red-300 opacity-0 group-hover:opacity-100 transition-opacity"
              >
                ✕
              </button>
            </div>
          ))}
        </div>
        <p className="text-gray-500 text-sm mt-4">
          {todos.filter(t => !t.done).length} tasks remaining
        </p>
      </div>
    </div>
  );
}
</antArtifact>

Features:
- **Add tasks** by typing and pressing Enter or clicking Add
- **Toggle completion** with the checkbox
- **Delete tasks** with the × button (appears on hover)
- Shows remaining task count at the bottom"""},
        ],
    },
    {
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": "Make a React color palette generator"},
            {"role": "assistant", "content": """Here's a color palette generator that creates random harmonious color schemes.

<antArtifact identifier="color-palette" type="application/vnd.ant.react" title="Color Palette Generator">
function App() {
  const generateColor = () => {
    const h = Math.floor(Math.random() * 360);
    const s = Math.floor(Math.random() * 30) + 60;
    const l = Math.floor(Math.random() * 30) + 35;
    return { h, s, l, hex: hslToHex(h, s, l) };
  };

  const hslToHex = (h, s, l) => {
    s /= 100; l /= 100;
    const a = s * Math.min(l, 1 - l);
    const f = n => {
      const k = (n + h / 30) % 12;
      const color = l - a * Math.max(Math.min(k - 3, 9 - k, 1), -1);
      return Math.round(255 * color).toString(16).padStart(2, '0');
    };
    return `#${f(0)}${f(8)}${f(4)}`;
  };

  const [colors, setColors] = useState(() => Array.from({ length: 5 }, generateColor));
  const [copied, setCopied] = useState(null);

  const regenerate = () => setColors(Array.from({ length: 5 }, generateColor));

  const copyHex = (hex, idx) => {
    navigator.clipboard.writeText(hex);
    setCopied(idx);
    setTimeout(() => setCopied(null), 1500);
  };

  return (
    <div className="min-h-screen bg-gray-900 text-white p-8">
      <div className="max-w-4xl mx-auto">
        <div className="flex items-center justify-between mb-8">
          <h1 className="text-3xl font-bold">Color Palette</h1>
          <button onClick={regenerate} className="px-5 py-2.5 bg-white/10 hover:bg-white/20 rounded-xl font-medium transition-colors">
            Generate New
          </button>
        </div>
        <div className="flex gap-4 h-64 rounded-2xl overflow-hidden">
          {colors.map((color, i) => (
            <div
              key={i}
              onClick={() => copyHex(color.hex, i)}
              className="flex-1 flex items-end justify-center pb-4 cursor-pointer hover:flex-[1.2] transition-all duration-300"
              style={{ backgroundColor: color.hex }}
            >
              <span className="bg-black/40 backdrop-blur px-3 py-1 rounded-full text-sm font-mono">
                {copied === i ? "Copied!" : color.hex}
              </span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
</antArtifact>

Click any color swatch to copy its hex code. Hit "Generate New" for a fresh palette. The colors use HSL generation for consistently pleasing combinations."""},
        ],
    },
    # ── HTML artifacts ────────────────────────────────────────────────────────
    {
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": "Create an analog clock in HTML"},
            {"role": "assistant", "content": """Here's a working analog clock with smooth second, minute, and hour hands.

<antArtifact identifier="analog-clock" type="text/html" title="Analog Clock">
<!DOCTYPE html>
<html>
<head>
<style>
  body { margin: 0; display: flex; justify-content: center; align-items: center; min-height: 100vh; background: #1a1a2e; }
  .clock { width: 300px; height: 300px; border-radius: 50%; background: #16213e; border: 4px solid #0f3460; position: relative; box-shadow: 0 0 40px rgba(15,52,96,0.5); }
  .center { width: 12px; height: 12px; background: #e94560; border-radius: 50%; position: absolute; top: 50%; left: 50%; transform: translate(-50%, -50%); z-index: 10; }
  .hand { position: absolute; bottom: 50%; left: 50%; transform-origin: bottom center; border-radius: 4px; }
  .hour { width: 6px; height: 80px; background: #fff; margin-left: -3px; }
  .minute { width: 4px; height: 110px; background: #a7c5eb; margin-left: -2px; }
  .second { width: 2px; height: 120px; background: #e94560; margin-left: -1px; }
  .mark { position: absolute; width: 2px; height: 15px; background: #0f3460; top: 10px; left: 50%; margin-left: -1px; transform-origin: center 140px; }
  .mark.major { height: 20px; width: 3px; background: #a7c5eb; margin-left: -1.5px; }
</style>
</head>
<body>
  <div class="clock" id="clock">
    <div class="center"></div>
    <div class="hand hour" id="hour"></div>
    <div class="hand minute" id="minute"></div>
    <div class="hand second" id="second"></div>
  </div>
  <script>
    const clock = document.getElementById('clock');
    for (let i = 0; i < 60; i++) {
      const mark = document.createElement('div');
      mark.className = i % 5 === 0 ? 'mark major' : 'mark';
      mark.style.transform = `rotate(${i * 6}deg)`;
      clock.appendChild(mark);
    }
    function update() {
      const now = new Date();
      const s = now.getSeconds() + now.getMilliseconds() / 1000;
      const m = now.getMinutes() + s / 60;
      const h = (now.getHours() % 12) + m / 60;
      document.getElementById('second').style.transform = `rotate(${s * 6}deg)`;
      document.getElementById('minute').style.transform = `rotate(${m * 6}deg)`;
      document.getElementById('hour').style.transform = `rotate(${h * 30}deg)`;
      requestAnimationFrame(update);
    }
    update();
  </script>
</body>
</html>
</antArtifact>

The clock uses `requestAnimationFrame` for smooth animation. The second hand moves continuously rather than ticking. Hour markers are generated programmatically."""},
        ],
    },
    # ── Code artifacts ────────────────────────────────────────────────────────
    {
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": "Write a Python binary search implementation"},
            {"role": "assistant", "content": """Here's a clean binary search implementation with both iterative and recursive approaches.

<antArtifact identifier="binary-search" type="application/vnd.ant.code" language="python" title="Binary Search in Python">
from typing import Optional


def binary_search_iterative(arr: list[int], target: int) -> Optional[int]:
    \"\"\"Find target in sorted array. Returns index or None.\"\"\"
    left, right = 0, len(arr) - 1

    while left <= right:
        mid = left + (right - left) // 2

        if arr[mid] == target:
            return mid
        elif arr[mid] < target:
            left = mid + 1
        else:
            right = mid - 1

    return None


def binary_search_recursive(arr: list[int], target: int, left: int = 0, right: int = -1) -> Optional[int]:
    \"\"\"Recursive binary search. Returns index or None.\"\"\"
    if right == -1:
        right = len(arr) - 1

    if left > right:
        return None

    mid = left + (right - left) // 2

    if arr[mid] == target:
        return mid
    elif arr[mid] < target:
        return binary_search_recursive(arr, target, mid + 1, right)
    else:
        return binary_search_recursive(arr, target, left, mid - 1)


# Example usage
if __name__ == "__main__":
    data = [1, 3, 5, 7, 9, 11, 13, 15, 17, 19]

    print(f"Array: {data}")
    print(f"Search 7:  index={binary_search_iterative(data, 7)}")
    print(f"Search 12: index={binary_search_iterative(data, 12)}")
    print(f"Search 19: index={binary_search_recursive(data, 19)}")
</antArtifact>

**Key points:**
- Uses `left + (right - left) // 2` instead of `(left + right) // 2` to avoid integer overflow
- Time complexity: **O(log n)**
- Space complexity: **O(1)** iterative, **O(log n)** recursive (call stack)
- The array must be sorted for binary search to work"""},
        ],
    },
    {
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": "Write a TypeScript rate limiter using the token bucket algorithm"},
            {"role": "assistant", "content": """Here's a token bucket rate limiter implementation in TypeScript.

<antArtifact identifier="rate-limiter" type="application/vnd.ant.code" language="typescript" title="Token Bucket Rate Limiter">
interface RateLimiterConfig {
  maxTokens: number;       // Bucket capacity
  refillRate: number;      // Tokens added per second
}

class TokenBucketRateLimiter {
  private tokens: number;
  private maxTokens: number;
  private refillRate: number;
  private lastRefill: number;

  constructor(config: RateLimiterConfig) {
    this.maxTokens = config.maxTokens;
    this.refillRate = config.refillRate;
    this.tokens = config.maxTokens;
    this.lastRefill = Date.now();
  }

  private refill(): void {
    const now = Date.now();
    const elapsed = (now - this.lastRefill) / 1000;
    this.tokens = Math.min(
      this.maxTokens,
      this.tokens + elapsed * this.refillRate
    );
    this.lastRefill = now;
  }

  tryConsume(tokens: number = 1): boolean {
    this.refill();
    if (this.tokens >= tokens) {
      this.tokens -= tokens;
      return true;
    }
    return false;
  }

  getWaitTime(tokens: number = 1): number {
    this.refill();
    if (this.tokens >= tokens) return 0;
    const deficit = tokens - this.tokens;
    return Math.ceil((deficit / this.refillRate) * 1000);
  }
}

// Usage
const limiter = new TokenBucketRateLimiter({
  maxTokens: 10,    // Allow bursts of 10
  refillRate: 2,    // Refill 2 tokens/second
});

// Express middleware example
function rateLimitMiddleware(req: any, res: any, next: any) {
  if (limiter.tryConsume()) {
    next();
  } else {
    const waitMs = limiter.getWaitTime();
    res.status(429).json({
      error: "Rate limit exceeded",
      retryAfter: Math.ceil(waitMs / 1000),
    });
  }
}
</antArtifact>

The token bucket algorithm works by:
1. Starting with a full bucket of tokens
2. Each request consumes one token
3. Tokens refill at a steady rate
4. If the bucket is empty, requests are rejected

This allows **burst traffic** (up to `maxTokens` at once) while enforcing a steady-state rate limit."""},
        ],
    },
    # ── Mermaid diagrams ──────────────────────────────────────────────────────
    {
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": "Create a system architecture diagram for a microservices e-commerce platform"},
            {"role": "assistant", "content": """Here's a system architecture diagram showing the key microservices and their interactions.

<antArtifact identifier="ecommerce-arch" type="application/vnd.ant.mermaid" title="E-commerce Microservices Architecture">
flowchart TB
    Client[Web/Mobile Client] --> Gateway[API Gateway]
    Gateway --> AuthService[Auth Service]
    Gateway --> ProductService[Product Service]
    Gateway --> OrderService[Order Service]
    Gateway --> CartService[Cart Service]
    Gateway --> PaymentService[Payment Service]

    AuthService --> UserDB[(User DB)]
    ProductService --> ProductDB[(Product DB)]
    ProductService --> SearchEngine[Elasticsearch]
    OrderService --> OrderDB[(Order DB)]
    CartService --> Redis[(Redis Cache)]
    PaymentService --> Stripe[Stripe API]

    OrderService --> MessageQueue[RabbitMQ]
    MessageQueue --> NotificationService[Notification Service]
    MessageQueue --> InventoryService[Inventory Service]
    NotificationService --> Email[Email Provider]
    NotificationService --> SMS[SMS Provider]
    InventoryService --> ProductDB
</antArtifact>

**Key design decisions:**

- **API Gateway** handles routing, rate limiting, and auth token validation
- **Cart Service** uses Redis for fast reads/writes on ephemeral cart data
- **Order Service** publishes events to RabbitMQ for async processing
- **Product Service** syncs to Elasticsearch for full-text search
- **Payment Service** is isolated with its own security boundary
- Services communicate via REST for synchronous calls and message queues for async events"""},
        ],
    },
    {
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": "Draw a sequence diagram for OAuth 2.0 authorization code flow"},
            {"role": "assistant", "content": """Here's the complete OAuth 2.0 authorization code flow.

<antArtifact identifier="oauth-flow" type="application/vnd.ant.mermaid" title="OAuth 2.0 Authorization Code Flow">
sequenceDiagram
    participant User
    participant App as Client App
    participant AuthServer as Auth Server
    participant API as Resource Server

    User->>App: Click "Login with Google"
    App->>AuthServer: Redirect to /authorize?response_type=code&client_id=...&redirect_uri=...&scope=profile email
    AuthServer->>User: Show login page
    User->>AuthServer: Enter credentials
    AuthServer->>User: Show consent screen
    User->>AuthServer: Grant permission
    AuthServer->>App: Redirect to callback URL with authorization code
    App->>AuthServer: POST /token (code + client_secret)
    AuthServer->>App: Return access_token + refresh_token
    App->>API: GET /userinfo (Bearer access_token)
    API->>App: Return user profile data
    App->>User: Logged in successfully
</antArtifact>

**Key steps:**

1. **Authorization request** — app redirects user to auth server with client_id, redirect_uri, and scopes
2. **User consent** — user authenticates and approves the requested permissions
3. **Authorization code** — auth server redirects back with a short-lived code
4. **Token exchange** — app exchanges the code + client_secret for tokens (server-to-server)
5. **API access** — app uses the access_token to call protected APIs

The authorization code flow is preferred over implicit flow because the access token is never exposed to the browser."""},
        ],
    },
    # ── SVG artifacts ─────────────────────────────────────────────────────────
    {
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": "Create an SVG loading spinner"},
            {"role": "assistant", "content": """Here's a modern animated loading spinner.

<antArtifact identifier="loading-spinner" type="image/svg+xml" title="Animated Loading Spinner">
<svg width="80" height="80" viewBox="0 0 80 80" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <linearGradient id="grad" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" style="stop-color:#c97400;stop-opacity:1" />
      <stop offset="100%" style="stop-color:#e08800;stop-opacity:0.2" />
    </linearGradient>
  </defs>
  <circle cx="40" cy="40" r="32" fill="none" stroke="#333" stroke-width="6" />
  <circle cx="40" cy="40" r="32" fill="none" stroke="url(#grad)" stroke-width="6"
          stroke-linecap="round" stroke-dasharray="160" stroke-dashoffset="120">
    <animateTransform attributeName="transform" type="rotate" from="0 40 40" to="360 40 40" dur="1s" repeatCount="indefinite" />
  </circle>
</svg>
</antArtifact>

The spinner uses:
- A gradient stroke for the arc effect
- `stroke-dasharray` and `stroke-dashoffset` to create a partial circle
- `animateTransform` for smooth CSS-free rotation
- The background circle provides a subtle track"""},
        ],
    },
    # ── Markdown documents ────────────────────────────────────────────────────
    {
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": "Write a comparison of SQL vs NoSQL databases"},
            {"role": "assistant", "content": """Here's a comprehensive comparison document.

<antArtifact identifier="sql-vs-nosql" type="text/markdown" title="SQL vs NoSQL Databases Comparison">
# SQL vs NoSQL Databases

## Overview

| Feature | SQL (Relational) | NoSQL (Non-Relational) |
|---------|-------------------|----------------------|
| Structure | Fixed schema, tables | Flexible schema, documents/KV/graph |
| Scaling | Vertical (bigger server) | Horizontal (more servers) |
| Query Language | SQL | Varies (MongoDB query, CQL, etc.) |
| ACID | Full support | Varies (eventual consistency common) |
| Joins | Native support | Limited or manual |
| Best for | Complex queries, transactions | High throughput, flexible data |

## When to Choose SQL

- **Financial systems** — ACID transactions are critical
- **Complex reporting** — JOINs across many tables
- **Well-defined schema** — data structure is stable
- **Examples**: PostgreSQL, MySQL, SQLite

## When to Choose NoSQL

- **High write throughput** — logging, IoT, real-time analytics
- **Flexible/evolving schema** — rapid prototyping, varied data shapes
- **Horizontal scaling** — distributed across many nodes
- **Examples**: MongoDB (document), Redis (KV), Cassandra (wide-column), Neo4j (graph)

## Hybrid Approach

Many modern applications use both:
- PostgreSQL for user accounts, orders, billing (transactional)
- Redis for sessions, caching, rate limiting (speed)
- Elasticsearch for full-text search (specialized)
</antArtifact>

The right choice depends on your data access patterns, consistency requirements, and scaling needs. Most production systems end up using a combination of both."""},
        ],
    },
    # ── Explanations (no artifact) ────────────────────────────────────────────
    {
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": "Explain how HTTP/2 works compared to HTTP/1.1"},
            {"role": "assistant", "content": """## HTTP/2 vs HTTP/1.1

### The Core Problem with HTTP/1.1

HTTP/1.1 sends requests **sequentially** over a single TCP connection. Even with `Connection: keep-alive`, the browser must wait for each response before sending the next request. This is called **head-of-line blocking**.

Browsers work around this by opening 6-8 parallel TCP connections per domain, but each connection has overhead (TCP handshake, TLS negotiation, slow start).

### What HTTP/2 Changes

**1. Multiplexing** — Multiple requests and responses flow over a **single TCP connection** simultaneously. Each request/response pair is a "stream" with a unique ID. Frames from different streams are interleaved.

**2. Binary framing** — HTTP/1.1 uses text-based headers. HTTP/2 uses a binary framing layer where headers and data are split into small frames. This is more efficient to parse and less error-prone.

**3. Header compression (HPACK)** — HTTP headers are repetitive (same cookies, user-agent, etc. on every request). HPACK maintains a header table on both sides and sends only the differences.

**4. Server push** — The server can proactively send resources it knows the client will need (e.g., pushing `style.css` when `index.html` is requested). In practice, this feature is rarely used and has been deprecated.

**5. Stream prioritization** — The client can hint which resources are most important (e.g., CSS before images).

### Real-World Impact

| Metric | HTTP/1.1 | HTTP/2 |
|--------|----------|--------|
| Connections per domain | 6-8 | 1 |
| Header overhead | ~800 bytes/request | ~20 bytes (compressed) |
| Page load (many assets) | Slow (sequential) | Fast (multiplexed) |
| Latency sensitivity | High | Lower |

### When HTTP/2 Doesn't Help

- **Single large download** — no multiplexing benefit
- **TCP head-of-line blocking** — if a packet is lost, ALL streams wait for retransmission. This is why HTTP/3 (QUIC) uses UDP instead."""},
        ],
    },
    # ── Multi-turn conversations ──────────────────────────────────────────────
    {
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": "Help me design a REST API for a blog"},
            {"role": "assistant", "content": """Here's a REST API design for a blog platform.

## Resources & Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/posts` | List all posts (paginated) |
| `GET` | `/api/posts/:id` | Get a single post |
| `POST` | `/api/posts` | Create a new post |
| `PUT` | `/api/posts/:id` | Update a post |
| `DELETE` | `/api/posts/:id` | Delete a post |
| `GET` | `/api/posts/:id/comments` | List comments on a post |
| `POST` | `/api/posts/:id/comments` | Add a comment |
| `GET` | `/api/users/:id` | Get user profile |

## Request/Response Examples

**Create a post:**
```json
POST /api/posts
{
  "title": "My First Post",
  "content": "Hello world!",
  "tags": ["intro", "blog"]
}
```

**Response:**
```json
{
  "id": "abc123",
  "title": "My First Post",
  "content": "Hello world!",
  "tags": ["intro", "blog"],
  "author": { "id": "user1", "name": "John" },
  "createdAt": "2024-01-15T10:30:00Z",
  "updatedAt": "2024-01-15T10:30:00Z"
}
```

Would you like me to add authentication endpoints or show the database schema?"""},
            {"role": "user", "content": "Yes, add authentication endpoints"},
            {"role": "assistant", "content": """Here are the auth endpoints added to the API.

## Authentication Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/auth/register` | Create account |
| `POST` | `/api/auth/login` | Get JWT tokens |
| `POST` | `/api/auth/refresh` | Refresh access token |
| `POST` | `/api/auth/logout` | Invalidate refresh token |

## Auth Flow

**Register:**
```json
POST /api/auth/register
{
  "email": "user@example.com",
  "password": "securepassword",
  "name": "John Doe"
}
// Returns: { "user": {...}, "accessToken": "...", "refreshToken": "..." }
```

**Login:**
```json
POST /api/auth/login
{
  "email": "user@example.com",
  "password": "securepassword"
}
// Returns: { "accessToken": "...", "refreshToken": "..." }
```

**Using the token:**
```
GET /api/posts
Authorization: Bearer <accessToken>
```

The access token expires in 15 minutes. Use the refresh token (expires in 7 days) to get a new access token without re-login.

Want me to show the database schema for all of this?"""},
            {"role": "user", "content": "Show the database schema"},
            {"role": "assistant", "content": """Here's the complete database schema.

<antArtifact identifier="blog-schema" type="application/vnd.ant.code" language="sql" title="Blog Database Schema">
CREATE TABLE users (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email       VARCHAR(255) UNIQUE NOT NULL,
    password    VARCHAR(255) NOT NULL,  -- bcrypt hash
    name        VARCHAR(100) NOT NULL,
    avatar_url  TEXT,
    created_at  TIMESTAMP DEFAULT NOW(),
    updated_at  TIMESTAMP DEFAULT NOW()
);

CREATE TABLE posts (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    author_id   UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    title       VARCHAR(255) NOT NULL,
    slug        VARCHAR(255) UNIQUE NOT NULL,
    content     TEXT NOT NULL,
    excerpt     VARCHAR(500),
    published   BOOLEAN DEFAULT FALSE,
    created_at  TIMESTAMP DEFAULT NOW(),
    updated_at  TIMESTAMP DEFAULT NOW()
);

CREATE TABLE tags (
    id   UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(50) UNIQUE NOT NULL
);

CREATE TABLE post_tags (
    post_id UUID REFERENCES posts(id) ON DELETE CASCADE,
    tag_id  UUID REFERENCES tags(id) ON DELETE CASCADE,
    PRIMARY KEY (post_id, tag_id)
);

CREATE TABLE comments (
    id         UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    post_id    UUID NOT NULL REFERENCES posts(id) ON DELETE CASCADE,
    author_id  UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    content    TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT NOW()
);

CREATE TABLE refresh_tokens (
    id         UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id    UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    token      VARCHAR(255) UNIQUE NOT NULL,
    expires_at TIMESTAMP NOT NULL,
    created_at TIMESTAMP DEFAULT NOW()
);

-- Indexes
CREATE INDEX idx_posts_author ON posts(author_id);
CREATE INDEX idx_posts_slug ON posts(slug);
CREATE INDEX idx_comments_post ON comments(post_id);
CREATE INDEX idx_refresh_tokens_token ON refresh_tokens(token);
</antArtifact>

**Design notes:**
- **UUIDs** over auto-increment IDs for distributed safety
- **Slugs** on posts for SEO-friendly URLs
- **Many-to-many** tags via a junction table
- **Refresh tokens** stored in DB so they can be revoked
- **Cascade deletes** clean up related data automatically"""},
        ],
    },
    # ── Short responses (no artifact needed) ──────────────────────────────────
    {
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": "What's the difference between let, const, and var in JavaScript?"},
            {"role": "assistant", "content": """The three variable declarations in JavaScript differ in **scope**, **hoisting**, and **reassignment**:

| | `var` | `let` | `const` |
|---|---|---|---|
| **Scope** | Function-scoped | Block-scoped | Block-scoped |
| **Hoisting** | Hoisted (undefined) | Hoisted (TDZ) | Hoisted (TDZ) |
| **Reassignment** | Yes | Yes | No |
| **Redeclaration** | Yes | No | No |

### Key differences:

**`var`** is function-scoped and hoisted to the top of its function. It's the legacy way — avoid it in modern code.

```javascript
if (true) {
  var x = 10;
}
console.log(x); // 10 — var leaks out of blocks
```

**`let`** is block-scoped and can be reassigned. Use it for values that change.

```javascript
let count = 0;
count = 1; // OK
```

**`const`** is block-scoped and cannot be reassigned. Use it by default.

```javascript
const name = "Claude";
name = "other"; // TypeError!

const arr = [1, 2, 3];
arr.push(4); // OK — the reference is constant, not the contents
```

**Rule of thumb:** Use `const` by default, `let` when you need to reassign, never use `var`."""},
        ],
    },
    {
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": "Explain Docker in simple terms"},
            {"role": "assistant", "content": """Think of Docker like **shipping containers for software**.

### The Problem

"It works on my machine" — your app runs perfectly locally but breaks on the server because of different OS versions, missing libraries, or conflicting dependencies.

### The Solution

Docker packages your app + all its dependencies into a **container** — a lightweight, isolated environment that runs identically everywhere.

### Key Concepts

- **Image** — A blueprint/recipe. Like a snapshot of a configured machine. Read-only.
- **Container** — A running instance of an image. Like a lightweight VM but shares the host OS kernel.
- **Dockerfile** — Instructions to build an image. Like a recipe:

```dockerfile
FROM node:20-slim
WORKDIR /app
COPY package.json .
RUN npm install
COPY . .
CMD ["node", "server.js"]
```

- **Docker Hub** — A registry of pre-built images (like npm for containers).

### How It's Different from VMs

| | Docker Container | Virtual Machine |
|---|---|---|
| **Size** | ~100MB | ~10GB |
| **Startup** | Seconds | Minutes |
| **OS** | Shares host kernel | Full guest OS |
| **Isolation** | Process-level | Hardware-level |
| **Overhead** | Minimal | Significant |

### Common Commands

```bash
docker build -t myapp .        # Build image from Dockerfile
docker run -p 3000:3000 myapp  # Run container, map port
docker ps                       # List running containers
docker stop <id>                # Stop a container
docker compose up               # Start multi-container app
```

Docker is to deployment what `npm install` is to dependencies — it makes environments reproducible."""},
        ],
    },
]


# ──────────────────────────────────────────────────────────────────────────────
# Ollama-powered data generation (optional, uses local model)
# ──────────────────────────────────────────────────────────────────────────────

GENERATION_PROMPTS = [
    # React components
    "Build a React password strength checker component with a visual meter",
    "Create a React drag-and-drop sortable list",
    "Create a React dark mode toggle component",
    "Create a React accordion component with smooth animations",
    "Create a React image gallery with lightbox",
    "Create a React breadcrumb navigation component",
    "Build a React stopwatch with lap times",
    "Build a React notification toast system",
    "Build a React multi-step form wizard",
    "Build a React infinite scroll list component",
    "Build a React modal dialog with animations",
    "Build a React tabs component with lazy loading",
    "Build a React search bar with autocomplete dropdown",
    "Create a React progress bar with percentage label",
    "Create a React star rating component",
    "Create a React tooltip component",
    "Create a React date picker component",
    "Create a React dropdown select with search filter",
    "Build a React emoji picker component",
    "Build a React sidebar navigation with collapsible sections",
    "Build a React data grid with inline editing",
    "Create a React tag input component",
    "Create a React OTP input component",
    "Build a React skeleton loading component",
    "Build a React avatar upload with crop and preview",
    "Create a React toggle switch component with labels",
    "Build a React timeline component for activity feeds",
    "Create a React pricing card comparison layout",
    "Build a React weather widget with animated icons",
    "Create a React split pane resizable layout",
    # Python
    "Write a Python decorator for caching function results with TTL",
    "Write a Python async web scraper using aiohttp",
    "Write a Python context manager for database transactions",
    "Write a Python implementation of merge sort with comments",
    "Write a Python function to validate email addresses with regex",
    "Write a Python script to resize images in bulk",
    "Write a Python function to flatten deeply nested dictionaries",
    "Write a Python class for a priority queue using heapq",
    "Write a Python script to parse and analyze JSON logs",
    "Write a Python function for Levenshtein distance between strings",
    "Write a Python retry decorator with exponential backoff",
    "Write a Python function to convert CSV to JSON",
    "Write a Python producer-consumer pattern using asyncio",
    "Write a Python function for JWT token encoding and decoding",
    "Write a Python script to monitor a folder for file changes",
    "Write a Python LRU cache implementation from scratch",
    "Write a Python function to generate a random maze",
    "Write a Python class for a simple state machine",
    "Write a Python function for text summarization using TF-IDF",
    "Write a Python function to detect cycles in a linked list",
    # TypeScript / JavaScript
    "Write a TypeScript generic linked list implementation",
    "Write a TypeScript middleware pattern implementation",
    "Write a TypeScript generic Result type like Rust",
    "Write a TypeScript event emitter class with typed events",
    "Write a TypeScript deep clone function that handles edge cases",
    "Write a TypeScript debounce function with proper types",
    "Write a TypeScript generic observable pattern",
    "Write a TypeScript utility types cheat sheet with examples",
    "Write a JavaScript Promise.all polyfill from scratch",
    "Write a JavaScript function to deep merge objects",
    "Write a TypeScript generic repository pattern for CRUD",
    "Write a TypeScript decorator for method logging",
    "Write a JavaScript pub/sub event system",
    "Write a TypeScript type-safe API client wrapper",
    "Write a TypeScript builder pattern for constructing complex objects",
    # HTML / CSS
    "Create a CSS-only animated gradient background in HTML",
    "Build an HTML canvas fireworks animation",
    "Build an HTML/CSS pricing table with 3 tiers",
    "Build an HTML interactive quiz with scoring",
    "Build an HTML canvas particle system with mouse interaction",
    "Create an HTML/CSS animated loading skeleton screen",
    "Build an HTML/CSS responsive navbar with hamburger menu",
    "Create an HTML/CSS flip card animation",
    "Build an HTML canvas drawing app with color picker",
    "Create an HTML/CSS timeline component with alternating sides",
    "Build an HTML game of Snake using canvas",
    "Create an HTML/CSS glassmorphism card UI",
    "Build an HTML audio visualizer using Web Audio API",
    "Create an HTML/CSS animated counter that counts up on scroll",
    "Build an HTML/CSS masonry grid layout",
    # SQL / Databases
    "Write a SQL query with window functions to calculate running averages",
    "Write a SQL query to find duplicate records across multiple columns",
    "Write SQL for a recursive CTE to traverse a category tree",
    "Write SQL to calculate customer lifetime value with cohort analysis",
    "Write SQL to implement a tagging system with many-to-many relations",
    "Design a database schema for a booking system",
    "Design a database schema for a multi-tenant SaaS app",
    "Write SQL for time-series gap detection in sensor data",
    "Write SQL to rank products by sales within each category",
    "Design a database schema for a social media feed with likes and comments",
    # Diagrams
    "Create a mermaid class diagram for a library management system",
    "Create a mermaid flowchart for user registration and email verification",
    "Create a mermaid sequence diagram for a payment processing flow",
    "Create a mermaid ER diagram for a hospital management system",
    "Create a mermaid state diagram for a traffic light controller",
    "Create a mermaid flowchart for a CI/CD pipeline",
    "Create a mermaid sequence diagram for WebSocket authentication",
    "Create a mermaid class diagram for a game entity system",
    "Create a mermaid flowchart for error handling in a REST API",
    "Create a mermaid architecture diagram for a real-time chat system",
    # SVG
    "Build an SVG animated progress ring",
    "Build an SVG bar chart comparing 5 programming languages",
    "Create an SVG pie chart with labels and hover effects",
    "Create an SVG animated logo reveal",
    "Build an SVG icon set for a weather app",
    "Create an SVG animated wave background",
    "Build an SVG donut chart with segments",
    "Create an SVG animated check mark for success states",
    # Explanations
    "Explain the event loop in Node.js with a diagram",
    "Explain how Git branching works internally",
    "Explain the difference between TCP and UDP with examples",
    "Explain how DNS resolution works step by step",
    "Explain how HTTPS encryption works",
    "Explain consistent hashing with a diagram",
    "Explain how React fiber reconciliation works",
    "Explain how database indexes work under the hood",
    "Explain the difference between threads and async/await",
    "Explain how JWT authentication works with refresh tokens",
    "Explain the SOLID principles with code examples",
    "Explain how WebSockets differ from Server-Sent Events",
    "Explain how a load balancer distributes traffic",
    "Explain the CAP theorem with real database examples",
    "Explain how browser rendering pipeline works",
    "Explain microservices vs monolith trade-offs",
    "Explain how OAuth 2.0 PKCE flow works",
    "Explain event sourcing and CQRS patterns",
    "Explain how Redis pub/sub messaging works",
    "Explain the difference between REST and GraphQL",
    # System design / Architecture
    "Write a Bash script to monitor disk usage and send alerts",
    "Write a Go function for concurrent HTTP requests with error handling",
    "Write a Rust struct for a thread-safe counter with methods",
    "Design a URL shortener service architecture",
    "Design a rate limiting system with sliding window counters",
    "Write a Dockerfile for a Node.js app with multi-stage builds",
    "Write a docker-compose.yml for a full-stack app with database and cache",
    "Design a job queue system with retry and dead letter handling",
    "Write a Nginx config for reverse proxy with SSL",
    "Design an API versioning strategy with examples",
    # Emotional / Conversational (for sentiment training)
    "I'm feeling overwhelmed learning to code. Any advice?",
    "I love programming! What's the most fun project I can build?",
    "This bug has been driving me crazy for hours. The function returns undefined.",
    "I'm so excited, I just got my first developer job! What should I focus on?",
    "Why is my code not working? I've tried everything and nothing works!",
    "What's the most beautiful piece of code you can write?",
    "I'm curious about how compilers work. Can you explain simply?",
    "I'm frustrated with CSS. Why is centering a div so hard?",
    "I'm passionate about AI. What should I learn first?",
    "Help me understand recursion. I keep getting confused.",
]


def generate_with_ollama(prompt: str, base_url: str = "http://localhost:11434", temperature: float = 0.8) -> dict | None:
    """Generate a training example using the local Ollama model."""
    import urllib.request

    payload = json.dumps({
        "model": "claude-local",
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ],
        "max_tokens": 2048,
        "temperature": temperature,
        "stream": False,
    }).encode()

    req = urllib.request.Request(
        f"{base_url}/v1/chat/completions",
        data=payload,
        headers={"Content-Type": "application/json"},
    )

    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            data = json.loads(resp.read())
            content = data["choices"][0]["message"]["content"]

            if len(content.strip()) < 100:
                return None

            return {
                "messages": [
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": prompt},
                    {"role": "assistant", "content": content},
                ]
            }
    except Exception as e:
        print(f"  Ollama error: {e}")
        return None


TEMPERATURE_VARIANTS = [0.6, 0.7, 0.8, 0.9, 1.0]


def main():
    parser = argparse.ArgumentParser(description="Generate training data offline")
    parser.add_argument("--output", default="data/", help="Output directory")
    parser.add_argument("--split", type=float, default=0.9, help="Train/val split")
    parser.add_argument("--skip-ollama", action="store_true", help="Use only hand-crafted examples")
    parser.add_argument("--extra", type=int, default=500, help="Target total Ollama-generated examples")
    parser.add_argument("--ollama-url", default="http://localhost:11434", help="Ollama base URL")
    parser.add_argument("--append", action="store_true", help="Append to existing data instead of overwriting")
    args = parser.parse_args()

    output_dir = Path(args.output)
    output_dir.mkdir(parents=True, exist_ok=True)

    all_examples = list(HANDCRAFTED)
    print(f"Hand-crafted examples: {len(all_examples)}")

    # Load existing data if appending
    if args.append:
        train_path = output_dir / "train.jsonl"
        val_path = output_dir / "val.jsonl"
        existing = 0
        for p in [train_path, val_path]:
            if p.exists():
                with open(p) as f:
                    for line in f:
                        all_examples.append(json.loads(line))
                        existing += 1
        print(f"Loaded {existing} existing examples (appending mode)")

    if not args.skip_ollama:
        target = args.extra
        generated = 0
        errors = 0
        max_errors = 30

        prompts = list(GENERATION_PROMPTS)
        random.shuffle(prompts)
        prompt_idx = 0
        temp_idx = 0

        print(f"\nGenerating {target} examples with Ollama (local model)...")
        print(f"Prompt pool: {len(prompts)} unique prompts")
        print(f"Will cycle with temperature variation to reach target\n")

        while generated < target and errors < max_errors:
            prompt = prompts[prompt_idx % len(prompts)]
            temp = TEMPERATURE_VARIANTS[temp_idx % len(TEMPERATURE_VARIANTS)]

            print(f"  [{generated + 1}/{target}] (t={temp}) {prompt[:55]}...")
            example = generate_with_ollama(prompt, args.ollama_url, temperature=temp)
            if example:
                all_examples.append(example)
                generated += 1
                errors = 0
            else:
                errors += 1

            prompt_idx += 1
            if prompt_idx % len(prompts) == 0:
                temp_idx += 1
                random.shuffle(prompts)

            time.sleep(0.3)

        print(f"\nGenerated {generated} Ollama examples ({errors} consecutive errors at end)")
        print(f"Total examples: {len(all_examples)}")
    else:
        print("Skipping Ollama generation (--skip-ollama)")

    # Shuffle and split
    random.shuffle(all_examples)
    split_idx = int(len(all_examples) * args.split)
    train_data = all_examples[:split_idx]
    val_data = all_examples[split_idx:]

    # Write JSONL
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
    print(f"File sizes: train={train_path.stat().st_size / 1024:.1f}KB, val={val_path.stat().st_size / 1024:.1f}KB")


if __name__ == "__main__":
    main()
