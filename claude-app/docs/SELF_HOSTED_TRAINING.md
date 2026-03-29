# Gasha — self-hosted model only

The web app talks **only to local runtimes** (no cloud LLM API in the Node server).

## Default model ID

- **`gasha-local`** → **MLX** at `MLX_SERVER_URL` (default `http://localhost:8080`).
- Your base checkpoint is `MLX_MODEL_ID` (see `.env.example`).
- After LoRA training, serve with `--adapter-path adapters` (see `model/drip_train.sh` output).

## Import chat exports from Excel (.xlsx)

If you have **user + assistant** columns (or at least **assistant** replies):

```bash
cd model && source .venv/bin/activate
pip install openpyxl   # or: pip install -r requirements.txt
python xlsx_to_jsonl.py -i /path/to/export.xlsx -o data/from_xlsx.jsonl --preview
python xlsx_to_jsonl.py -i /path/to/export.xlsx -o data/from_xlsx.jsonl
# Or append straight into the main training file:
python xlsx_to_jsonl.py -i /path/to/export.xlsx --append-to data/train.jsonl
```

- **Auto-detect** looks for headers like `user` / `prompt` / `question` and `assistant` / `response` / `answer`.
- If there is **no user column**, each row is **classified** (code vs explain vs short vs general) and a **synthetic user** line is added so LoRA still trains on `user → assistant` pairs. Quality is best when your sheet has real user prompts.

Override columns explicitly:

```bash
python xlsx_to_jsonl.py -i chats.xlsx -o data/from_xlsx.jsonl --user-col "User" --assistant-col "Bot reply"
```

### Box-style documentation export (header not on row 1)

If row 1 is a title and the real headers are on row 4 (`Visitor Question (Prompt)`, `Chatbot Response`):

```bash
python xlsx_to_jsonl.py -i ~/Desktop/box_responses_documentation.xlsx -o data/box_doc.jsonl --header-row 4 --preview
python xlsx_to_jsonl.py -i ~/Desktop/box_responses_documentation.xlsx -o data/box_doc.jsonl --header-row 4
```

Incomplete assistant cells (e.g. “truncated in source”) are **skipped** by default; add `--keep-truncated` to include them.

### Many Excel files at once

```bash
python batch_xlsx_to_jsonl.py --glob "~/Desktop/box*.xlsx" --header-row 4 -o data/box_all.jsonl
python batch_xlsx_to_jsonl.py --glob "~/Desktop/box*.xlsx" --header-row 4 --append-to data/train.jsonl
```

### Your Desktop vendor documentation set (10 files)

These share the same template as Box (**`--header-row 4`**):

| File |
|------|
| `docusign_chat_documentation_v2.xlsx` |
| `fortinet_chat_documentation_v2.xlsx` |
| `hubspot_chat_documentation.xlsx` |
| `mongodb_chat_documentation.xlsx` |
| `oracle_chat_documentation.xlsx` |
| `peloton_chat_documentation.xlsx` |
| `rivian_chat_documentation.xlsx` |
| `toast_chat_documentation.xlsx` |
| `tripadvisor_chat_documentation.xlsx` |
| `yeti_chat_documentation_v2.xlsx` |

**Training vs. branding:** Those sheets are *support-style Q&A* about other products. The JSONL converter bakes in a **Gasha-only** system line on every row: the model learns answers and tone patterns, not a new persona. The app’s runtime system prompt also says you stay **Gasha** and must not impersonate another company’s bot.

One-shot merge (from repo `model/`):

```bash
cd model && bash import_desktop_chat_docs.sh
```

Writes `data/vendor_chat_documentation_merged.jsonl` (override with `OUT=...`). To append straight into `train.jsonl`:

```bash
cd model && APPEND_TO=data/train.jsonl bash import_desktop_chat_docs.sh
```

Add `box_responses_documentation.xlsx` by uncommenting the optional line in `import_desktop_chat_docs.sh`.

Then run `bash drip_train.sh` (or your usual LoRA command) so `data/train.jsonl` is used.

## Train your own behavior

1. Put instruction/chat pairs in JSONL under `model/data/` (see existing `train.jsonl` shape).
2. Run LoRA training, e.g. `npm run train:drip` or `cd model && bash drip_train.sh`.
3. Restart the MLX server with the new adapter.
4. Chat in the app — it always targets **`gasha-local`** unless you pick another **local** model from the dropdown (e.g. Ollama).

## Optional live export

Set `LIVE_TRAINING_ENABLED=1` to append turns to `model/data/live_train.jsonl` (secrets should still be masked before you reuse that file).

## Legacy conversations

Older rows may still store `claude-local` or removed cloud IDs; the router maps those to **MLX** so chats keep working.
