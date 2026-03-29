# Gasha

A self-hosted AI chat app built with Next.js 16: SSE streaming, artifacts, conversations, and **your own MLX + LoRA model** (no cloud LLM API in the app server).

## Features

- **Real-time streaming** — SSE-based token-by-token response streaming
- **Artifact system** — Side panel rendering for HTML, React, SVG, Mermaid, Code, and Markdown
- **Conversation management** — Create, rename, pin, delete conversations grouped by date
- **Markdown rendering** — Full GFM support with syntax-highlighted code blocks, tables, blockquotes
- **File attachments** — Upload images and PDFs, paste from clipboard, drag and drop
- **Message actions** — Copy, edit, regenerate, thumbs up/down feedback
- **Conversation branching** — Edit a previous message to create a new branch
- **Model selector** — **Gasha (your model)** via MLX; optional extra models via Ollama
- **Auth system** — Email/password registration and login via NextAuth.js
- **Persistent storage** — SQLite via Prisma ORM

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Framework | Next.js 16 (App Router, Turbopack) |
| Language | TypeScript |
| Styling | Tailwind CSS v4 |
| Database | SQLite + Prisma v7 |
| Auth | NextAuth.js (credentials) |
| AI | Local MLX (`gasha-local`) + optional Ollama |
| State | Zustand |
| Markdown | react-markdown + remark-gfm + rehype-highlight |
| Icons | Lucide React |

## Setup

### 1. Install dependencies

```bash
cd claude-app
npm install
```

### 2. Configure environment

Copy `.env.example` to `.env` and set auth + MLX:

```bash
NEXTAUTH_SECRET="generate-a-random-string"
NEXTAUTH_URL="http://localhost:3000"
DATABASE_URL="file:./prisma/dev.db"
MLX_SERVER_URL="http://localhost:8080"
MLX_MODEL_ID="mlx-community/Llama-3.2-1B-Instruct-4bit"
```

### 3. Set up database

```bash
npx prisma migrate dev --name init
npx prisma generate
```

### 4. Run

```bash
npm run dev
```

Visit **http://localhost:3000** — register an account and start chatting.

### 5. Run your MLX model (required for chat)

1. Start the MLX server (from `model/`):
   ```bash
   cd model && source .venv/bin/activate
   python -m mlx_lm server --model mlx-community/Llama-3.2-1B-Instruct-4bit --adapter-path adapters --port 8080
   ```

2. In the chat UI, keep **Gasha (your model)** selected (id: `gasha-local`).

3. See **`docs/SELF_HOSTED_TRAINING.md`** for training your own LoRA on your data.

4. Optional: set `MLX_SERVER_URL` / `MLX_MODEL_ID` in `.env` if you use a different host or base checkpoint.

## Live Learning (Local)

To collect every chat turn as training data and periodically fine-tune locally:

1. Enable live capture in `.env`:

```bash
LIVE_TRAINING_ENABLED=true
# Optional custom path (default: model/data/live_train.jsonl)
LIVE_TRAINING_PATH="/absolute/path/to/live_train.jsonl"
```

2. Start the app normally. Each completed user-assistant turn is appended to `model/data/live_train.jsonl`.

3. Merge captured data into train/val splits:

```bash
cd model && source .venv/bin/activate
python merge_live_data.py --consume
```

4. Run short continual updates:

```bash
cd model && source .venv/bin/activate
bash continual_train.sh
```

Environment knobs for continual loop:

```bash
INTERVAL_MINUTES=30
CONTINUAL_ITERS=80
MIN_NEW_EXAMPLES=10
```

Note: true online learning on every token is unstable and expensive. This repo uses periodic mini-batch LoRA updates, which is the safer production pattern.

## Architecture

```
claude-app/
├── app/                    # Next.js App Router
│   ├── api/
│   │   ├── auth/           # NextAuth + registration
│   │   ├── chat/           # SSE streaming chat endpoint
│   │   ├── conversations/  # CRUD for conversations
│   │   ├── feedback/       # Thumbs up/down
│   │   └── upload/         # File upload to base64
│   ├── chat/[id]/          # Chat page
│   ├── login/              # Login page
│   └── register/           # Register page
├── components/
│   ├── artifacts/          # Artifact panel (preview + code tabs)
│   ├── chat/               # ChatInterface, MessageItem, MessageInput
│   └── sidebar/            # Sidebar with conversation list
├── generated/prisma/       # Prisma generated client (gitignored)
├── lib/                    # Auth, Prisma, MLX/Ollama routing
├── prisma/                 # Schema + migrations + SQLite DB
├── stores/                 # Zustand state management
└── types/                  # TypeScript interfaces
```
