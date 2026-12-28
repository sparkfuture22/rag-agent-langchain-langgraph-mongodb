# MongoDB Agent Memory

This example demonstrates short-term and long-term memory for a LangChain
agent using MongoDB.

- **Short-term memory:** `MongoDBSaver` persists conversation checkpoints by
  thread ID.
- **Long-term memory:** `MongoDBStore` stores facts in per-user namespaces.
- **Memory tools:** The agent can save and retrieve memories through custom
  LangChain tools.
- **Semantic retrieval:** Gemini embeddings and an Atlas vector search index
  retrieve memories relevant to a query.
- **User isolation:** Memories are stored under
  `("user", user_id, "memories")`.

## Features

- Persistent conversation state across threads
- Persistent user memories across threads
- Separate memory namespaces for each user
- Gemini chat and embedding models
- MongoDB Atlas vector search
- Graceful fallback to basic memory retrieval if the Atlas search-index quota
  is reached
- Utilities to reset the database or inspect stored memories

## Project structure

```text
memory/
├── agent_simple.py
├── memory.ipynb
├── config.py
├── examples/
│   └── create_agent_instance.py
├── utils/
│   ├── check_memories.py
│   └── reset_database.py
├── mocks/
│   ├── mock_embeddings.py
│   └── mock_llm.py
├── system_prompt.txt
├── .env.example
├── requirements.txt
└── README_bk.md
```

## Prerequisites

- Python 3.10 or newer
- A MongoDB deployment, such as MongoDB Atlas
- A Google Gemini API key
- Optional: a Voyage AI API key

The primary implementation uses:

- `gemini-3.1-flash-lite` for chat
- `gemini-embedding-001` with 512 dimensions for embeddings

## Setup

From the repository root:

```bash
uv sync
cd memory
cp .env.example .env
```

Edit `.env` and provide your own values:

```dotenv
MONGODB_URI=mongodb+srv://<username>:<password>@<cluster>
GOOGLE_API_KEY=<google-gemini-api-key>
VOYAGE_API_KEY=<optional-voyage-api-key>
MODEL=gemini-3.1-flash-lite
RESET_DB=false
```

Do not commit real credentials. If credentials have already been committed,
rotate them and remove the credentials from version control.

## Run the demo

### Run the Python script

From the `memory` directory:

```bash
python3 examples/create_agent_instance.py
```

### Run the notebook

From the `memory` directory, start JupyterLab:

```bash
uv run --project .. jupyter lab
```

Open [`memory.ipynb`](./memory.ipynb) and run its cells in order. The notebook
loads `memory/.env` whether Jupyter is started from the repository root or the
`memory/` directory, validates the required environment variables, and runs
each sample conversation in its own cell. This lets you rerun individual
conversations without rerunning the whole demo.

The demo:

1. Creates or reuses the `agent_memory_simple` database.
2. Creates the `memories` collection and vector index configuration.
3. Runs example conversations for two users: Sarah and Mike.
4. Demonstrates memory saving, cross-thread retrieval, and user isolation.

To request a database reset before the Python script runs, set:

```dotenv
RESET_DB=true
```

The notebook also honors `RESET_DB=true`, but requires you to type
`agent_memory_simple` to confirm before dropping the database. Leave
`RESET_DB` empty or set it to `false` to preserve existing data.

## Database utilities

Reset the database directly:

```bash
python3 utils/reset_database.py
```

This drops the `agent_memory_simple` database. Collections are recreated the
next time the agent runs.

Inspect saved memories:

```bash
python3 utils/check_memories.py
```

This prints each memory's namespace, key, and value.

## How memory works

### Conversation checkpoints

`MongoDBSaver` stores LangGraph conversation state. A thread is identified with:

```python
config = {
    "configurable": {
        "user_id": user_id,
        "thread_id": thread_id,
    }
}
```

The checkpointer preserves conversation state within a thread.

### Long-term memories

The `save_memory` tool writes a value to:

```text
namespace: ("user", user_id, "memories")
key: memory_<hash>
```

The `retrieve_memories` tool searches that namespace using the user's query.
Memories can therefore be recalled in a new thread for the same user.

### Atlas vector index

The memory collection uses a 512-dimensional vector index with:

- Field: `content`
- Similarity: `dotProduct`
- Embedding model: `gemini-embedding-001`

If MongoDB Atlas returns the search-index quota error, the agent initializes
without vector search and uses basic memory storage and retrieval instead.

## Mock implementations

The `mocks/` directory contains optional in-process implementations for lab or
offline environments:

- `mock_embeddings.py` provides deterministic embeddings.
- `mock_llm.py` provides rule-based memory tool calls and responses.

These mocks are reference implementations and are not enabled by default by
the current `config.py`.

## Main API

The main entry point is:

```python
create_memory_agent(mongodb_uri, model=model)
```

It requires `mongodb_uri` and a configured chat model. If `model` is omitted,
it reads `MODEL` from the environment.

## Troubleshooting

### `MONGODB_URI environment variable is not set`

Create `memory/.env` and set `MONGODB_URI`.

### `MODEL environment variable is not set`

Set `MODEL=gemini-3.1-flash-lite` in `memory/.env`.

### Missing Gemini model provider

The root project dependencies include `langchain-google-genai`. For a separate
installation, install it with:

```bash
uv add langchain-google-genai
```

### MongoDB Atlas search-index quota reached

The program can continue in basic-memory mode. To restore semantic retrieval,
delete unused Atlas search indexes or use an Atlas tier with sufficient quota,
then restart the agent.
