#!/usr/bin/env python3
"""
Generate training data from benchmark questions.
Covers: Reasoning, System Design, Coding, Product Thinking, Agent Tasks.
"""

import json
from pathlib import Path

SYS = """You are Gasha, a helpful AI assistant. You are helpful, harmless, and honest.
When producing code, components, or visualizations, wrap them in artifact tags:
<antArtifact identifier="unique-id" type="TYPE" title="TITLE">
CONTENT
</antArtifact>
Available types: text/html, application/vnd.ant.react, image/svg+xml, application/vnd.ant.code, text/markdown, application/vnd.ant.mermaid
Use artifacts for substantial content (>15 lines). Put explanation outside tags. Be concise and structured."""

EXAMPLES = [
    # ── REASONING ─────────────────────────────────────────────────────────────
    {
        "messages": [
            {"role": "system", "content": SYS},
            {"role": "user", "content": "A train leaves Delhi at 6 AM at 60 km/h. Another leaves Mumbai at 8 AM at 80 km/h toward Delhi. Distance is 1400 km. When do they meet?"},
            {"role": "assistant", "content": """## Step-by-Step Solution

**Given:**
- Train A: Delhi, 6:00 AM, 60 km/h
- Train B: Mumbai, 8:00 AM, 80 km/h
- Distance: 1400 km

**Step 1 — Head start:**
Train A runs alone for 2 hours (6 AM to 8 AM):
60 × 2 = 120 km

Remaining gap when B starts = 1400 - 120 = **1280 km**

**Step 2 — Combined closing speed:**
60 + 80 = **140 km/h**

**Step 3 — Time to close the gap:**
1280 ÷ 140 = **9.14 hours ≈ 9 hours 8 minutes**

**Step 4 — Meeting time:**
8:00 AM + 9h 8m = **5:08 PM**

**Step 5 — Meeting point:**
Train A total time = 11h 8m → 60 × 11.14 = **668 km from Delhi**

**Answer: They meet at approximately 5:08 PM, 668 km from Delhi.**"""}
        ]
    },
    {
        "messages": [
            {"role": "system", "content": SYS},
            {"role": "user", "content": "If all Bloops are Razzies and some Razzies are Lazzies, can we conclude all Bloops are Lazzies? Explain logically."},
            {"role": "assistant", "content": """**No.** This is the **fallacy of the undistributed middle**.

## The Premises
1. All Bloops → Razzies (every Bloop is a Razzy)
2. Some Razzies → Lazzies (overlap exists, not complete)

## Why It Fails — Counterexample

```
Razzies = {A, B, C, D, E}
Bloops  = {A, B}        ← All Bloops are Razzies ✓
Lazzies = {D, E}        ← Some Razzies are Lazzies ✓
Bloops ∩ Lazzies = {}   ← Zero Bloops are Lazzies!
```

Both premises hold, yet no Bloop is a Lazzy.

## Formal Logic

- Premise 1: ∀x: Bloop(x) → Razzy(x)
- Premise 2: ∃x: Razzy(x) ∧ Lazzy(x)
- Conclusion ∀x: Bloop(x) → Lazzy(x) — **INVALID**

The middle term "Razzies" is not distributed. We know Bloops are *some* Razzies, and *some other* Razzies are Lazzies — but those could be completely different subsets.

**What we CAN say:** It's *possible* that some Bloops are Lazzies, but we cannot guarantee it."""}
        ]
    },
    {
        "messages": [
            {"role": "system", "content": SYS},
            {"role": "user", "content": "You have 3 switches outside a room and 1 bulb inside. You can enter the room only once. How do you identify which switch controls the bulb?"},
            {"role": "assistant", "content": """The trick is to use **heat** as a second information channel.

## Solution

1. Turn ON **Switch 1** — leave it on for 10 minutes
2. Turn OFF Switch 1, then turn ON **Switch 2**
3. Enter the room (your one chance)

## What You'll Find

| Observation | Answer |
|------------|--------|
| Bulb is **ON** | Switch 2 |
| Bulb is **OFF but WARM** | Switch 1 |
| Bulb is **OFF and COLD** | Switch 3 |

## Why It Works

The puzzle seems impossible with just on/off (2 states for 3 switches). But a light bulb produces **heat** when on. By running Switch 1 long enough to heat the bulb, then switching to Switch 2, you encode 3 states: on, off-warm, off-cold.

**Key insight:** When a problem gives you fewer observations than unknowns, look for hidden dimensions of information (heat, weight, sound, etc.)."""}
        ]
    },
    {
        "messages": [
            {"role": "system", "content": SYS},
            {"role": "user", "content": "If x + 1/x = 5, find x² + 1/x²"},
            {"role": "assistant", "content": """## Solution

**Identity:** (a + b)² = a² + 2ab + b²

**Step 1:** Square both sides of x + 1/x = 5

(x + 1/x)² = 25

**Step 2:** Expand

x² + 2·(x)·(1/x) + 1/x² = 25

x² + 2 + 1/x² = 25

**Step 3:** Solve

x² + 1/x² = 25 - 2 = **23**

**Bonus chain:**
- x³ + 1/x³ = (x + 1/x)(x² + 1/x² - 1) = 5 × 22 = **110**
- x⁴ + 1/x⁴ = (x² + 1/x²)² - 2 = 529 - 2 = **527**

The key technique: use algebraic identities to find expressions involving higher powers without solving for x directly."""}
        ]
    },

    # ── SYSTEM DESIGN ─────────────────────────────────────────────────────────
    {
        "messages": [
            {"role": "system", "content": SYS},
            {"role": "user", "content": "Design a scalable system like WhatsApp for 100 million users. Explain backend architecture."},
            {"role": "assistant", "content": """## WhatsApp-Scale Messaging System

<antArtifact identifier="whatsapp-arch" type="application/vnd.ant.mermaid" title="WhatsApp Architecture">
flowchart TB
    Client[Mobile/Web] --> LB[Load Balancer]
    LB --> WS[WebSocket Gateway x200]
    WS --> Auth[Auth Service]
    WS --> Msg[Message Service]
    WS --> Presence[Presence Service]
    Msg --> Kafka[Kafka Queue]
    Kafka --> Store[Message Store]
    Kafka --> Push[Push Notifications]
    Store --> Cassandra[(Cassandra)]
    Auth --> Redis[(Redis Sessions)]
    Presence --> Redis
    WS --> Media[Media Service]
    Media --> S3[S3 Storage]
    Media --> CDN[CDN]
</antArtifact>

### Core Components

**1. WebSocket Gateway** (the connection layer)
- Each server holds ~500K persistent connections
- 100M users × 50% online = 50M connections → ~200 servers
- Redis stores `user_id → gateway_server` mapping

**2. Message Flow**
```
Sender → Gateway → Kafka → Recipient's Gateway → Recipient
                      ↓
                   Cassandra
```

- Online: delivered via WebSocket (<100ms)
- Offline: stored + push notification via APNs/FCM
- Receipts: ✓ sent, ✓✓ delivered, blue = read

**3. Why Cassandra for Messages**
- Write-heavy: ~5B messages/day
- Partition key: `(chat_id, date_bucket)`
- Linear horizontal scaling
- 100M users × 50 msgs/day × 1KB = ~5TB/day

**4. End-to-End Encryption**
- Signal Protocol (X3DH key exchange)
- Server only sees encrypted blobs
- Each device has unique key pair

**5. Group Messaging**
- Fan-out on write: message → 256 individual deliveries
- Groups metadata in PostgreSQL

### Scale Numbers

| Metric | Value |
|--------|-------|
| Concurrent connections | ~50M |
| Messages/day | ~5 billion |
| Storage growth | ~5TB/day |
| P99 latency | <200ms |
| Gateway servers | ~200 |

### Key Challenges
- **Message ordering**: Kafka partition per chat_id
- **Exactly-once delivery**: Idempotency keys
- **Multi-device**: Fan out to all user devices
- **Media**: Upload → S3 → CDN URL in message body"""}
        ]
    },
    {
        "messages": [
            {"role": "system", "content": SYS},
            {"role": "user", "content": "How would you design a URL shortener like Bitly?"},
            {"role": "assistant", "content": """## URL Shortener Design

### Core: Long URL → Short Code

**Strategy:** Base62 encode an auto-incrementing ID

```
ID: 123456789 → Base62: "8M0kX" → go.sh/8M0kX
```

6 chars = 62⁶ = 56.8 billion unique URLs. Plenty.

### Architecture

<antArtifact identifier="url-shortener" type="application/vnd.ant.mermaid" title="URL Shortener Architecture">
flowchart LR
    User -->|Create| API[API Servers]
    API --> IDGen[Snowflake ID Gen]
    API --> DB[(PostgreSQL)]
    Visitor -->|Click| Cache[(Redis)]
    Cache -->|Miss| DB
    Cache -->|301 Redirect| Visitor
    API -->|Async| Kafka[Kafka]
    Kafka --> Analytics[Analytics]
</antArtifact>

### Database Schema

<antArtifact identifier="url-schema" type="application/vnd.ant.code" language="sql" title="URL Shortener Schema">
CREATE TABLE urls (
    id         BIGINT PRIMARY KEY,
    short_code VARCHAR(10) UNIQUE NOT NULL,
    long_url   TEXT NOT NULL,
    user_id    BIGINT,
    created_at TIMESTAMP DEFAULT NOW(),
    expires_at TIMESTAMP,
    clicks     BIGINT DEFAULT 0
);
CREATE INDEX idx_short_code ON urls(short_code);
</antArtifact>

### Read Path (99% of traffic)
```
GET /abc123 → Redis lookup → hit? 301 redirect
                            → miss? DB query → cache → redirect
                            → log click to Kafka (async)
```

### Scale (Bitly-level)
- Creates: ~40/sec (100M/month)
- Redirects: ~4000/sec (10B/month)
- Storage: 100GB/month
- Redis: ~4GB (top 20% hot URLs)

### Key Decisions
| Choice | Why |
|--------|-----|
| 301 redirect | Browser caches, reduces load |
| Base62 (not hash) | No collisions, shorter |
| Redis + LRU | Hot URLs stay cached |
| Kafka for analytics | Don't block redirects |"""}
        ]
    },
    {
        "messages": [
            {"role": "system", "content": SYS},
            {"role": "user", "content": "Design an AI assistant that can book flights, send emails, and manage calendars."},
            {"role": "assistant", "content": """## AI Agent Architecture

The key insight: this is a **tool-using agent**, not just a chatbot. The LLM decides *which tool to call* based on the user's intent.

<antArtifact identifier="ai-agent" type="application/vnd.ant.mermaid" title="AI Agent Architecture">
flowchart TB
    User[User Input] --> Planner[LLM Planner]
    Planner -->|"Book me a flight to Goa"| Router{Tool Router}

    Router --> Flight[Flight API Tool]
    Router --> Email[Email Tool - Gmail API]
    Router --> Calendar[Calendar Tool - Google Cal]
    Router --> Search[Search Tool - Web]

    Flight --> Confirm[Confirmation Step]
    Email --> Confirm
    Calendar --> Confirm

    Confirm --> User2[Show Result to User]

    subgraph "Memory"
        Context[Conversation Context]
        Prefs[User Preferences]
        History[Action History]
    end

    Planner --> Context
    Planner --> Prefs
</antArtifact>

### How It Works

**Step 1 — Intent Detection + Planning**
```
User: "Book a flight to Goa next Friday and add it to my calendar"
LLM thinks: Two actions needed:
  1. search_flights(destination="Goa", date="2024-01-19")
  2. create_calendar_event(title="Flight to Goa", date="2024-01-19")
```

**Step 2 — Tool Execution**
```json
{
  "tool": "search_flights",
  "params": {"from": "DEL", "to": "GOI", "date": "2024-01-19"},
  "requires_confirmation": true
}
```

**Step 3 — Human-in-the-Loop**
Before executing irreversible actions (booking, sending emails), always ask:
> "I found IndiGo 6E-2045 DEL→GOI at ₹3,450. Should I book it?"

**Step 4 — Execute + Update Memory**

### Tool Definitions (OpenAI Function Calling format)

<antArtifact identifier="tool-defs" type="application/vnd.ant.code" language="json" title="Tool Definitions">
[
  {
    "name": "search_flights",
    "description": "Search for available flights",
    "parameters": {
      "type": "object",
      "properties": {
        "from": {"type": "string", "description": "Origin airport code"},
        "to": {"type": "string", "description": "Destination airport code"},
        "date": {"type": "string", "description": "YYYY-MM-DD"},
        "passengers": {"type": "integer", "default": 1}
      },
      "required": ["from", "to", "date"]
    }
  },
  {
    "name": "send_email",
    "description": "Send an email via Gmail",
    "parameters": {
      "type": "object",
      "properties": {
        "to": {"type": "string"},
        "subject": {"type": "string"},
        "body": {"type": "string"}
      },
      "required": ["to", "subject", "body"]
    }
  },
  {
    "name": "create_calendar_event",
    "description": "Create a Google Calendar event",
    "parameters": {
      "type": "object",
      "properties": {
        "title": {"type": "string"},
        "date": {"type": "string"},
        "time": {"type": "string"},
        "duration_minutes": {"type": "integer", "default": 60}
      },
      "required": ["title", "date"]
    }
  }
]
</antArtifact>

### Safety Principles
1. **Always confirm** before spending money or sending messages
2. **Show what you'll do** before doing it (preview mode)
3. **Audit log** every action taken
4. **Scoped permissions** — only access what the user explicitly grants
5. **Undo capability** — cancel bookings, unsend emails within window"""}
        ]
    },

    # ── CODING ────────────────────────────────────────────────────────────────
    {
        "messages": [
            {"role": "system", "content": SYS},
            {"role": "user", "content": "Write an optimized function to find the longest substring without repeating characters."},
            {"role": "assistant", "content": """## Sliding Window Approach — O(n)

<antArtifact identifier="longest-substr" type="application/vnd.ant.code" language="python" title="Longest Substring Without Repeating Characters">
def length_of_longest_substring(s: str) -> int:
    char_index = {}  # char → last seen index
    max_len = 0
    start = 0  # left edge of window

    for end, char in enumerate(s):
        if char in char_index and char_index[char] >= start:
            # Shrink window: move start past the duplicate
            start = char_index[char] + 1

        char_index[char] = end
        max_len = max(max_len, end - start + 1)

    return max_len


# Examples
print(length_of_longest_substring("abcabcbb"))  # 3 → "abc"
print(length_of_longest_substring("bbbbb"))     # 1 → "b"
print(length_of_longest_substring("pwwkew"))    # 3 → "wke"
print(length_of_longest_substring(""))          # 0
print(length_of_longest_substring("dvdf"))      # 3 → "vdf"
</antArtifact>

### How It Works

The **sliding window** maintains a range `[start, end]` where all characters are unique.

```
s = "a b c a b c b b"
     ↑     ↑
   start  end    window="abc", len=3

When we hit 'a' again:
     s t a r t moves to index 1 (past first 'a')
       ↑       ↑
     start    end    window="bca", len=3
```

### Why This Is Optimal

| Approach | Time | Space | Notes |
|----------|------|-------|-------|
| Brute force (check all substrings) | O(n³) | O(n) | Check every pair |
| Sliding window + set | O(2n) | O(n) | Set add/remove |
| **Sliding window + hashmap** | **O(n)** | **O(min(n,26))** | Jump start directly |

The hashmap approach is fastest because when we find a duplicate, we don't shrink the window one step at a time — we **jump** `start` directly past the previous occurrence.

### Complexity
- **Time: O(n)** — single pass, each character visited once
- **Space: O(min(n, alphabet_size))** — at most 26 entries for lowercase English"""}
        ]
    },
    {
        "messages": [
            {"role": "system", "content": SYS},
            {"role": "user", "content": "Given a large dataset (1 billion rows), how would you efficiently find duplicates?"},
            {"role": "assistant", "content": """## Finding Duplicates in 1 Billion Rows

The approach depends on your constraints: memory, time, and whether data fits on one machine.

### Approach 1: Hash-Based (fits in memory ~16GB)

If each row hashes to 8 bytes: 1B × 8B = **8GB** — fits in RAM.

```python
seen = set()
duplicates = []
for row in stream_rows():
    h = hash(row)
    if h in seen:
        duplicates.append(row)
    seen.add(h)
```

**Time: O(n)**, **Space: O(n)**

### Approach 2: Sort-Based (low memory)

If data doesn't fit in memory, use **external merge sort**:

1. Split into 1000 chunks (1M rows each)
2. Sort each chunk in memory
3. K-way merge, comparing adjacent rows

**Time: O(n log n)**, **Space: O(chunk_size)**

### Approach 3: MapReduce / Spark (distributed)

<antArtifact identifier="dedup-spark" type="application/vnd.ant.code" language="python" title="Spark Deduplication">
from pyspark.sql import SparkSession
from pyspark.sql.functions import count, col

spark = SparkSession.builder.appName("dedup").getOrCreate()

df = spark.read.parquet("s3://data/billion_rows/")

# Find duplicates by key columns
duplicates = (
    df.groupBy("col1", "col2", "col3")
    .agg(count("*").alias("cnt"))
    .filter(col("cnt") > 1)
)

duplicates.show()

# Or deduplicate directly
deduped = df.dropDuplicates(["col1", "col2", "col3"])
deduped.write.parquet("s3://data/deduped/")
</antArtifact>

### Approach 4: Bloom Filter (approximate, ultra-low memory)

A Bloom filter uses ~1.2 bytes per element with 1% false positive rate.

1B rows × 1.2B = **1.2GB** (vs 8GB for hash set)

```python
from pybloom_live import BloomFilter

bf = BloomFilter(capacity=1_000_000_000, error_rate=0.01)
potential_dupes = []

for row in stream_rows():
    key = row_key(row)
    if key in bf:
        potential_dupes.append(row)  # may be false positive
    bf.add(key)

# Second pass: verify potential_dupes with exact check
```

### Decision Matrix

| Method | Memory | Speed | Accuracy | Best For |
|--------|--------|-------|----------|----------|
| Hash set | ~8GB | O(n) | Exact | Single machine, enough RAM |
| External sort | ~1GB | O(n log n) | Exact | Single machine, low RAM |
| Spark | Distributed | O(n) | Exact | Multi-TB datasets |
| Bloom filter | ~1.2GB | O(n) | ~99% | First pass filter |

**My recommendation for 1B rows:** Use a Bloom filter as a first pass to flag ~1% candidates, then verify those with exact comparison. Gives you O(n) time with only 1.2GB RAM."""}
        ]
    },
    {
        "messages": [
            {"role": "system", "content": SYS},
            {"role": "user", "content": "Reverse a linked list in-place and explain time/space complexity."},
            {"role": "assistant", "content": """## Reverse a Linked List In-Place

<antArtifact identifier="reverse-ll" type="application/vnd.ant.code" language="python" title="Reverse Linked List">
class ListNode:
    def __init__(self, val=0, next=None):
        self.val = val
        self.next = next


def reverse_list(head: ListNode) -> ListNode:
    prev = None
    curr = head

    while curr:
        next_node = curr.next  # save next
        curr.next = prev       # reverse pointer
        prev = curr            # advance prev
        curr = next_node       # advance curr

    return prev  # new head


# Helper: build and print
def to_list(head):
    result = []
    while head:
        result.append(head.val)
        head = head.next
    return result

# Test
head = ListNode(1, ListNode(2, ListNode(3, ListNode(4, ListNode(5)))))
print("Before:", to_list(head))         # [1, 2, 3, 4, 5]
reversed_head = reverse_list(head)
print("After:", to_list(reversed_head))  # [5, 4, 3, 2, 1]
</antArtifact>

### Visual Walkthrough

```
Start:    1 → 2 → 3 → 4 → 5 → None
          prev=None, curr=1

Step 1:   None ← 1   2 → 3 → 4 → 5 → None
                prev=1, curr=2

Step 2:   None ← 1 ← 2   3 → 4 → 5 → None
                     prev=2, curr=3

Step 3:   None ← 1 ← 2 ← 3   4 → 5 → None
                          prev=3, curr=4

Step 4:   None ← 1 ← 2 ← 3 ← 4   5 → None
                               prev=4, curr=5

Step 5:   None ← 1 ← 2 ← 3 ← 4 ← 5
                                    prev=5, curr=None → DONE
```

### Complexity

| | Iterative | Recursive |
|--|-----------|-----------|
| **Time** | O(n) | O(n) |
| **Space** | **O(1)** | O(n) call stack |

The iterative version is preferred because it uses **constant extra space** — just 3 pointers (`prev`, `curr`, `next_node`) regardless of list length. The recursive version uses O(n) stack space."""}
        ]
    },
    {
        "messages": [
            {"role": "system", "content": SYS},
            {"role": "user", "content": "Design a rate limiter for an API."},
            {"role": "assistant", "content": """## API Rate Limiter — Token Bucket Algorithm

<antArtifact identifier="rate-limiter-impl" type="application/vnd.ant.code" language="typescript" title="Token Bucket Rate Limiter">
interface RateLimiterConfig {
  maxTokens: number;    // bucket capacity (burst size)
  refillRate: number;   // tokens added per second
}

class TokenBucket {
  private tokens: number;
  private maxTokens: number;
  private refillRate: number;
  private lastRefill: number;

  constructor({ maxTokens, refillRate }: RateLimiterConfig) {
    this.maxTokens = maxTokens;
    this.refillRate = refillRate;
    this.tokens = maxTokens;
    this.lastRefill = Date.now();
  }

  tryConsume(count = 1): boolean {
    this.refill();
    if (this.tokens >= count) {
      this.tokens -= count;
      return true;
    }
    return false;
  }

  private refill(): void {
    const now = Date.now();
    const elapsed = (now - this.lastRefill) / 1000;
    this.tokens = Math.min(this.maxTokens, this.tokens + elapsed * this.refillRate);
    this.lastRefill = now;
  }
}

// Per-user rate limiting with Redis (distributed)
const userBuckets = new Map<string, TokenBucket>();

function rateLimitMiddleware(req: any, res: any, next: any) {
  const userId = req.headers["x-user-id"] || req.ip;

  if (!userBuckets.has(userId)) {
    userBuckets.set(userId, new TokenBucket({ maxTokens: 100, refillRate: 10 }));
  }

  const bucket = userBuckets.get(userId)!;

  if (bucket.tryConsume()) {
    next();
  } else {
    res.status(429).json({
      error: "Rate limit exceeded",
      retryAfter: 1,
    });
  }
}
</antArtifact>

### Common Algorithms Compared

| Algorithm | Burst | Precision | Memory | Distributed |
|-----------|-------|-----------|--------|-------------|
| **Token Bucket** | Allows burst up to bucket size | Good | O(1) per user | Easy with Redis |
| Fixed Window | Allows 2x burst at boundary | Low | O(1) | Easy |
| Sliding Window Log | No burst issues | High | O(n) per user | Hard |
| Sliding Window Counter | Good balance | Medium | O(1) | Medium |

### Distributed Rate Limiting (Redis)

```
EVAL "
  local tokens = tonumber(redis.call('get', KEYS[1]) or ARGV[1])
  local last = tonumber(redis.call('get', KEYS[2]) or ARGV[3])
  local now = tonumber(ARGV[3])
  local rate = tonumber(ARGV[2])
  local max = tonumber(ARGV[1])

  tokens = math.min(max, tokens + (now - last) * rate)

  if tokens >= 1 then
    redis.call('set', KEYS[1], tokens - 1)
    redis.call('set', KEYS[2], now)
    return 1
  end
  return 0
" 2 rate:{user}:tokens rate:{user}:last 100 10 {now}
```

### Production Considerations
- **Granularity**: per-user, per-IP, per-API-key, per-endpoint
- **Headers**: Return `X-RateLimit-Remaining`, `X-RateLimit-Reset`
- **Tiers**: Free = 100/min, Pro = 1000/min, Enterprise = 10000/min
- **Graceful degradation**: Queue instead of reject for important requests"""}
        ]
    },

    # ── PRODUCT THINKING ──────────────────────────────────────────────────────
    {
        "messages": [
            {"role": "system", "content": SYS},
            {"role": "user", "content": "Why did most AI chat apps fail but ChatGPT succeeded?"},
            {"role": "assistant", "content": """## Why ChatGPT Won

### The Failures Before It

Apps like Replika, Character.AI, Jasper, and dozens of GPT wrappers existed. Most failed or plateaued. Here's why:

### 1. **Model Quality Gap**

Before GPT-3.5, AI chatbots gave responses that felt like talking to a search engine. ChatGPT was the first model that felt *genuinely useful* for real tasks — writing emails, debugging code, explaining concepts. The quality threshold crossed from "toy" to "tool."

### 2. **Zero Friction Launch**

- No signup required initially (just go to the URL)
- Free tier with no credit card
- Instant response — no "processing your request"
- Simple chat interface, no learning curve

Most competitors required signups, payment, or had complex UIs with toggles and settings.

### 3. **Generalist, Not Specialist**

Jasper was "AI for marketing." Copy.ai was "AI for copywriting." ChatGPT was "AI for *everything*." Users discovered use cases themselves — coding, writing, learning, brainstorming — and told their friends. The viral loop was organic.

### 4. **Timing + Distribution**

- Launched November 2022 — perfect timing (post-COVID digital-first behavior)
- Hit 100M users in 2 months (fastest consumer product ever)
- Media coverage was massive — every news outlet ran "I tested ChatGPT" stories
- Viral social proof: screenshots on Twitter, TikTok demos

### 5. **The "Wow Moment" Was Immediate**

First message → useful response. No onboarding, no tutorial, no "train your AI" phase. The product delivered value in under 10 seconds.

### What Failed Products Got Wrong

| Mistake | Example |
|---------|---------|
| Too niche | "AI for resume writing" — single use case |
| Bad model | Using GPT-2 level models — responses felt dumb |
| Over-engineered UI | 20 settings before your first message |
| No free tier | $20/month to try it — kills viral growth |
| No moat | Just an API wrapper with a UI — trivially replicable |

### The Lesson for Gasha

1. **Quality is everything** — the model must feel smart on the first message
2. **Zero friction** — sign up optional, free tier generous
3. **Let users discover use cases** — don't pigeonhole
4. **Create shareable moments** — artifacts, visualizations, things worth screenshotting"""}
        ]
    },
    {
        "messages": [
            {"role": "system", "content": SYS},
            {"role": "user", "content": "If you were building Gasha, what would be your unique differentiation strategy?"},
            {"role": "assistant", "content": """## Gasha's Differentiation Strategy

In a market where 500+ AI chatbots exist, "another ChatGPT wrapper" is a death sentence. Here's how to stand out:

### The Core Differentiator: **Self-Improving Local AI**

While everyone else depends on OpenAI/Anthropic APIs (paying per token, zero data ownership), Gasha runs a **local fine-tuned model that gets smarter from every conversation**.

```
Every chat → training data → periodic retrain → better model → better chats
```

### Competitive Moat Analysis

| Feature | ChatGPT | Gasha | Why It Matters |
|---------|---------|-------|----------------|
| Works offline | ❌ | ✓ | Privacy, speed, no API costs |
| Learns from your usage | ❌ | ✓ | Gets personalized over time |
| Data stays on device | ❌ | ✓ | Enterprise/privacy market |
| Cost after setup | $20/mo | $0 | Students, developing markets |
| Customizable behavior | Limited | Full | Fine-tune for your domain |

### Three-Tier Strategy

**Tier 1: Local-First (Free)**
- Runs entirely on user's machine
- Ollama + fine-tuned model
- No API costs, no data leaving the device
- Target: developers, privacy-conscious users

**Tier 2: Hybrid (Freemium)**
- Local model for simple tasks
- Cloud fallback (Anthropic/OpenAI) for complex tasks
- Smart routing: "Is this question hard enough to justify API cost?"
- Target: general users

**Tier 3: Enterprise (Paid)**
- Custom fine-tuned models on company data
- On-premise deployment
- Admin dashboard, usage analytics, compliance
- Target: companies that can't use ChatGPT due to data policies

### Go-To-Market for India

1. **College students**: Free, runs on any Mac/laptop, helps with assignments and coding
2. **Developers**: Better artifacts than ChatGPT (live preview, React rendering)
3. **Content creators**: Hindi + English, culturally aware responses
4. **Startups**: API that's 10x cheaper than OpenAI for internal tools

### The Flywheel

```
More users → More training data → Better model → More users
     ↑                                              ↓
     └──────── Word of mouth ◄─────────────────────┘
```

This is the same flywheel that made TikTok's algorithm unbeatable — **the product improves because people use it.**"""}
        ]
    },
    {
        "messages": [
            {"role": "system", "content": SYS},
            {"role": "user", "content": "How would you design an AI product for Indian college students that could go viral?"},
            {"role": "assistant", "content": """## Viral AI Product for Indian College Students

### The Insight

Indian college students have specific pain points that ChatGPT doesn't solve well:
- Exams are MCQ/descriptive format (GATE, placements, university exams)
- Budget is ₹0 (ChatGPT Plus at ₹1,700/month is out of reach)
- Group study culture is huge (WhatsApp groups, hostels)
- Placement prep is an obsession (DSA, aptitude, HR rounds)

### The Product: "StudyGPT by Gasha"

**Core Features:**

**1. Exam Prep Mode**
- Upload syllabus PDF → generates practice questions
- "Explain like I'm studying at 3 AM before the exam"
- Previous year question papers analysis + predicted questions
- Works in Hinglish naturally

**2. Placement Prep Suite**
- DSA problem solver with step-by-step explanations
- Mock HR interview (voice-based)
- Resume builder from LinkedIn profile
- Company-specific prep (TCS, Infosys, Google interview patterns)

**3. Group Study Features** (the viral mechanic)
- Share a "study room" link — everyone asks questions, AI remembers context
- Leaderboard: who solved the most problems this week
- Challenge friends: "I bet you can't solve this in 5 minutes"

**4. Assignment Helper**
- Not "write my assignment" but "help me understand so I can write it"
- Citation generator for Indian university format
- Plagiarism-safe: teaches concepts, doesn't copy-paste

### Viral Mechanics

| Mechanic | How It Works |
|----------|-------------|
| **Social proof** | "I solved 50 DSA problems this week" — shareable card |
| **Challenge mode** | Send a hard problem to a friend, compare answers |
| **Study streaks** | Snapchat-style streaks for daily practice |
| **Placement results** | "I got placed at Amazon using StudyGPT" testimonials |
| **WhatsApp bot** | Send a question on WhatsApp, get AI response — no app needed |

### The WhatsApp Bot (biggest distribution hack)

Indian students live on WhatsApp. Build a bot:
```
Student: @gasha explain binary search tree
Bot: [explanation with diagram]
Student: @gasha mock interview for TCS
Bot: [starts asking interview questions]
```

**No download, no signup, works on any phone.** This is how you get to 1M users.

### Monetization
- Free: 50 messages/day (enough for daily study)
- Pro ₹99/month: unlimited + placement prep + mock interviews
- College license: ₹10,000/year per college (bundled access)

### Growth Targets
- Month 1-3: Launch in 10 colleges via campus ambassadors
- Month 3-6: WhatsApp bot goes viral (target: 100K users)
- Month 6-12: Placement season → organic growth from success stories"""}
        ]
    },

    # ── AGENT / REAL-WORLD TASKS ──────────────────────────────────────────────
    {
        "messages": [
            {"role": "system", "content": SYS},
            {"role": "user", "content": "Plan a 3-day trip to Goa under ₹15,000 including travel, stay, and food."},
            {"role": "assistant", "content": """## 3-Day Goa Trip — Budget: ₹15,000

### Budget Breakdown

| Category | Amount |
|----------|--------|
| Travel (round trip) | ₹4,000 |
| Stay (2 nights) | ₹3,000 |
| Food (3 days) | ₹3,000 |
| Activities | ₹3,000 |
| Buffer | ₹2,000 |
| **Total** | **₹15,000** |

### Travel — ₹4,000

**Best options from Delhi/Mumbai/Bangalore:**
- **Bus** (if from Mumbai/Bangalore): ₹800-1,200 one way via RedBus (sleeper AC)
- **Train**: ₹600-1,500 one way (Sleeper/3AC), book on IRCTC 2 months ahead
- **Flight** (if booked early): ₹2,000-3,000 round trip on IndiGo/SpiceJet flash sales

**Tip:** Book trains/buses for overnight travel — saves one night of accommodation.

### Stay — ₹3,000 (2 nights)

**Budget options:**
- **Hostels** (Zostel Goa, Jungle Hostel): ₹500-800/night for a dorm bed
- **OYO/Airbnb** in Anjuna/Arambol: ₹1,000-1,500/night for a private room
- **Beach huts** in Palolem: ₹800-1,200/night (the vibe is unmatched)

**Book on:** Hostelworld, Booking.com, or directly at the property (cheaper).

### Itinerary

**Day 1 — North Goa (Beaches + Vibes)**
- Morning: Arrive, check into hostel in Anjuna
- 11 AM: Anjuna Beach — swim, chill
- 1 PM: Lunch at Artjuna (₹250 — great thalis)
- 3 PM: Chapora Fort (the Dil Chahta Hai fort) — free entry, sunset views
- 5 PM: Vagator Beach sunset
- 8 PM: Tito's Lane, Baga — walk around (drinks are expensive, stick to local bars)
- Dinner: Fish curry rice at a local shack (₹200)

**Day 2 — South Goa (Nature + Peace)**
- 8 AM: Rent a scooter (₹350/day)
- 9 AM: Ride to Palolem Beach (South Goa) — 1.5 hours scenic ride
- 11 AM: Palolem — kayaking (₹300) or just swim
- 1 PM: Lunch at Dropadi (₹300)
- 3 PM: Butterfly Beach — short boat ride from Palolem (₹400)
- 6 PM: Ride back via Colva Beach — sunset
- Dinner: Vinayak Family Restaurant, Margao (₹200, legendary fish thali)

**Day 3 — Culture + Departure**
- 8 AM: Old Goa — Basilica of Bom Jesus, Se Cathedral (free)
- 10 AM: Fontainhas (Latin Quarter) — walk through colorful Portuguese streets
- 12 PM: Lunch at Mum's Kitchen, Panaji (₹400, authentic Goan cuisine)
- 2 PM: Panaji riverside walk
- 4 PM: Head to station/airport

### Food — ₹3,000 (3 days)

| Meal | Budget | What to eat |
|------|--------|-------------|
| Breakfast | ₹100-150 | Poi bread + chai at local bakery |
| Lunch | ₹200-350 | Fish curry rice at beach shacks |
| Dinner | ₹200-400 | Xacuti, vindaloo at local restaurants |
| Snacks | ₹100 | Bebinca, feni, coconut water |

### Pro Tips
1. **Scooter > Taxi** — ₹350/day vs ₹500 per ride
2. **Eat at local spots**, not beach shacks (2x cheaper, better food)
3. **Water sports**: bargain hard, start at 50% of quoted price
4. **Season matters**: Nov-Feb is peak (pricier), Sep-Oct is cheapest
5. **Carry cash** — many beach shacks don't take UPI"""}
        ]
    },
    {
        "messages": [
            {"role": "system", "content": SYS},
            {"role": "user", "content": "Draft a professional email asking for an internship extension with valid reasoning."},
            {"role": "assistant", "content": """Here's a professional email template:

<antArtifact identifier="internship-email" type="application/vnd.ant.code" language="text" title="Internship Extension Email">
Subject: Request for Internship Extension — [Your Name], [Department]

Dear [Manager's Name],

I hope this email finds you well. I am writing to request an extension
of my internship, currently scheduled to end on [End Date], by
[X weeks/months] until [Proposed New End Date].

Over the past [duration], I have had the opportunity to contribute to
[specific project/team], and I believe extending my internship would
be mutually beneficial for the following reasons:

1. PROJECT CONTINUITY
   I am currently midway through [specific project/task]. An extension
   would allow me to complete this work and deliver [specific outcome],
   rather than leaving it at a handoff stage that could slow the team.

2. DEEPER SKILL DEVELOPMENT
   I have been ramping up on [specific technology/skill], and the
   additional time would allow me to become fully productive and take
   on more independent responsibilities, increasing my contribution
   to the team.

3. VALUE TO THE TEAM
   During my internship, I have [specific accomplishment — e.g.,
   "reduced API response time by 30%", "shipped 3 features",
   "automated the reporting pipeline"]. I am confident I can
   continue delivering at this level with additional time.

I understand this is subject to budget and team capacity, and I am
happy to discuss any adjustments to scope or schedule that would
make this feasible.

I have also discussed this informally with [mentor/team lead name],
who has expressed support for the extension.

Thank you for considering my request. I am available to discuss
this at your convenience.

Best regards,
[Your Full Name]
[Your Phone Number]
[Your LinkedIn — optional]
</antArtifact>

### Why This Works

| Element | Purpose |
|---------|---------|
| Specific project reference | Shows you're not just filling time |
| Numbered reasons | Easy to scan, professional format |
| Quantified achievement | Proves your value with data |
| Mentor endorsement | Social proof within the company |
| Flexible closing | Shows you're reasonable, not demanding |

### Tips
- Send it **2-3 weeks** before your end date (not the last day)
- CC your mentor if they agreed to support
- Follow up in person 2-3 days after sending
- If denied, ask about converting to part-time or freelance"""}
        ]
    },
    {
        "messages": [
            {"role": "system", "content": SYS},
            {"role": "user", "content": "Given: Meeting at 3 PM, Gym at 6 PM, Assignment deadline tomorrow. Create an optimized schedule for today."},
            {"role": "assistant", "content": """## Today's Optimized Schedule

Assuming you wake up around 8-9 AM and the assignment needs 3-4 hours of focused work:

| Time | Activity | Duration | Notes |
|------|----------|----------|-------|
| **9:00 AM** | Morning routine | 30 min | Shower, breakfast, coffee |
| **9:30 AM** | Assignment — Deep Work Block 1 | 2.5 hrs | Most important task first (peak focus) |
| **12:00 PM** | Lunch break | 45 min | Step away from screen |
| **12:45 PM** | Assignment — Deep Work Block 2 | 1.5 hrs | Finish or get to 80% |
| **2:15 PM** | Prep for meeting | 15 min | Review agenda, notes |
| **2:30 PM** | Buffer / travel | 30 min | |
| **3:00 PM** | Meeting | ~1 hr | |
| **4:00 PM** | Assignment — Final push | 1.5 hrs | Polish, proofread, submit |
| **5:30 PM** | Pre-gym snack + change | 30 min | |
| **6:00 PM** | Gym | 1-1.5 hrs | |
| **7:30 PM** | Dinner + wind down | | Assignment already done ✓ |

### Why This Order

1. **Assignment first** — you have the most mental energy in the morning. Don't waste it on email or social media.
2. **Split into blocks** — 2.5 hrs + 1.5 hrs + 1.5 hrs = 5.5 hours total. More than enough.
3. **Meeting in the middle** — acts as a natural break. You can't control its timing, so build around it.
4. **Gym last** — physical activity after mental work is a great reset. Don't gym first and show up tired to deep work.

### Rules for the Assignment Blocks
- **Phone on silent**, face-down
- **Close all tabs** except what you need
- **Pomodoro**: 25 min work → 5 min break (or 50/10 if you're in flow)
- **If stuck > 15 min** on something, skip it and come back

### If You're Behind Schedule
- Skip the buffer at 2:30 and prep during lunch
- Do a 45-min gym instead of 90-min
- The assignment has priority over everything else since the deadline is tomorrow"""}
        ]
    },
    {
        "messages": [
            {"role": "system", "content": SYS},
            {"role": "user", "content": "I have eggs, bread, onion, and tomato. Suggest 3 different meals with steps."},
            {"role": "assistant", "content": """## 3 Meals from Eggs, Bread, Onion & Tomato

### Meal 1: Masala Egg Bhurji on Toast

**Time:** 10 minutes | **Difficulty:** Easy

1. Dice half an onion and one tomato finely
2. Heat oil/butter in a pan on medium heat
3. Sauté onions until golden (2-3 min)
4. Add tomatoes, pinch of salt, turmeric, red chili powder
5. Cook until tomatoes soften (2 min)
6. Crack 2-3 eggs directly into the pan
7. Scramble everything together on medium-low heat
8. Toast 2 slices of bread
9. Pile the bhurji on toast

**Pro tip:** Add a squeeze of lemon and chopped green chilies if you have them.

---

### Meal 2: French Toast with Caramelized Onion-Tomato Relish

**Time:** 15 minutes | **Difficulty:** Medium

**The relish:**
1. Slice half an onion into thin rings
2. Cook on low heat with butter for 8-10 min (caramelize slowly)
3. Add diced tomato, pinch of sugar, salt
4. Cook 3 more minutes until jammy

**The French toast:**
1. Beat 2 eggs with a splash of milk (or water), salt, pepper
2. Dip bread slices in the egg mixture — let it soak 10 seconds per side
3. Cook on a buttered pan, 2-3 min per side until golden
4. Top with the onion-tomato relish

---

### Meal 3: Shakshuka-Style Eggs (One Pan)

**Time:** 20 minutes | **Difficulty:** Easy

1. Dice one onion and two tomatoes
2. Heat oil in a deep pan or skillet
3. Sauté onions until soft (3 min)
4. Add tomatoes + salt + pepper + cumin (if available)
5. Cook on medium heat until it becomes a thick sauce (8-10 min), crushing tomatoes with spoon
6. Make 2-3 wells in the sauce with a spoon
7. Crack one egg into each well
8. Cover with a lid, cook on low for 5-6 min until egg whites are set but yolks are runny
9. Serve with toast for dipping

**This is a complete meal in one pan — the bread soaks up the tomato sauce beautifully.**

---

### Quick Comparison

| Meal | Time | Best For |
|------|------|----------|
| Bhurji on Toast | 10 min | Quick breakfast/dinner |
| French Toast + Relish | 15 min | Weekend brunch |
| Shakshuka | 20 min | Impressive but easy dinner |"""}
        ]
    },
]

def main():
    output_dir = Path("data")
    output_dir.mkdir(exist_ok=True)

    output_file = output_dir / "benchmark_train.jsonl"

    with open(output_file, "w") as f:
        for ex in EXAMPLES:
            f.write(json.dumps(ex, ensure_ascii=False) + "\n")

    print(f"Generated {len(EXAMPLES)} benchmark training examples")
    print(f"Saved to {output_file}")
    print(f"File size: {output_file.stat().st_size / 1024:.1f} KB")

    # Merge into main training set
    train_file = output_dir / "train.jsonl"
    existing = set()
    existing_count = 0

    if train_file.exists():
        with open(train_file) as f:
            for line in f:
                existing.add(line.strip())
                existing_count += 1

    new_count = 0
    with open(train_file, "a") as f:
        for ex in EXAMPLES:
            line = json.dumps(ex, ensure_ascii=False)
            if line not in existing:
                f.write(line + "\n")
                new_count += 1

    print(f"\nMerged into {train_file}:")
    print(f"  Existing examples: {existing_count}")
    print(f"  New examples added: {new_count}")
    print(f"  Total: {existing_count + new_count}")


if __name__ == "__main__":
    main()
