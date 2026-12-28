# Agentic Memory Playground (Mocked)

This is a **mocked** version of the [Agentic Memory Playground](../agentic-memory-playground) for use in environments where real API keys (OpenAI, Voyage AI) are not available—for example, Instruqt labs or air-gapped demos.

The app behavior is unchanged: you still get a LangGraph agent with short-term memory (MongoDB checkpointer) and long-term memory (vector store). The only difference is that **embeddings** and **LLM responses** are provided by in-process mocks instead of external APIs.

**Original project:** [../agentic-memory-playground](../agentic-memory-playground) — the same codebase with real OpenAI and Voyage AI integration.

---

## Quick Start

### Prerequisites

- Python 3.10+
- **MongoDB Atlas** (or any MongoDB) — still required for checkpoints and vector store. No OpenAI or Voyage AI keys needed.

### Install and run

```bash
cd agentic-memory-playground-mocked
uv venv && source .venv/bin/activate && uv pip install -r requirements.txt
```

Copy `.env.example` to `.env` and set at least:

```bash
MONGODB_URI=mongodb+srv://...
USE_MOCK_APIS=1
```

Set `USE_MOCK_APIS=1` in `.env` (no OpenAI or Voyage API keys required). Then run the lab demo:

```bash
uv run examples/create_agent_instance.py
```

---

## Mocked Interfaces

When `USE_MOCK_APIS=1` is set, the app uses the following mocks instead of real API calls.

### 1. Mock embeddings (`mocks/mock_embeddings.py`)

**Replaces:** Voyage AI embeddings (e.g. `langchain_voyageai.VoyageAIEmbeddings`).

**Class:** `MockVoyageEmbeddings`

- Implements the LangChain **Embeddings** interface: `embed_documents(texts)` and `embed_query(text)`.
- Returns **1024-dimensional** vectors (same as `voyage-4-large`) so the existing vector index config and MongoDB store work unchanged.
- Vectors are **deterministic**: the same text always yields the same embedding. Different texts yield different vectors, so semantic search and storage still behave correctly; only the semantics are fake (hash-based), not the dimensions or normalization.
- Vectors are **normalized** for use with `dotProduct` similarity (per `config.EMBEDDING_SIMILARITY`).

**Used by:** `agent_simple.py` for `create_vector_index_config(embed=...)` and thus for all long-term memory storage and retrieval. No Voyage API key or network calls.

---

### 2. Mock LLM – memory agent (`mocks/mock_llm.py`)

**Replaces:** OpenAI (or other) chat model used by the agent in `create_agent_instance.py`.

**Class:** `MockMemoryLLM`

- Implements LangChain’s **BaseChatModel** (e.g. `_generate`, `bind_tools`).
- **Tool-calling behavior:** For user messages that look like “remember this” (e.g. “My name is Sarah”, “I’m learning MongoDB”), it returns an `AIMessage` with a **tool call** to the save-memory tool (`save_memory` or `manage_memory`). For messages that look like “recall” (e.g. “Do you remember my name?”, “What do you know about me?”), it returns a tool call to the search-memory tool (`retrieve_memories` or `search_memory`). The real tools run as usual and read/write the MongoDB store; only the “decision” to call them is mocked.
- **Reply content:** After tool results are in the message list, the mock generates short, natural-language replies (e.g. “Nice to meet you, Sarah! I’ve saved your name to memory.” or “Your name is Sarah!”) so the conversation flow matches the original app’s style.
- **Config:** Constructor arguments `save_tool_name` and `search_tool_name` are set for the simple agent (`save_memory` / `retrieve_memories`).

**Used by:** `agent_simple.py` when `USE_MOCK_APIS=1`. No OpenAI (or other) API key or network calls.

---

## Activation

- **Environment variable:** `USE_MOCK_APIS=1` (or `true` / `yes`, case-insensitive).
- **Where:** Set in `.env` or in the shell before running the demo. When set, the app uses the mocks above instead of real embeddings and LLM.

---

## Project layout (relevant to mocks)

```
agentic-memory-playground-mocked/
├── mocks/
│   ├── __init__.py          # exports MockVoyageEmbeddings, MockMemoryLLM
│   ├── mock_embeddings.py   # MockVoyageEmbeddings
│   └── mock_llm.py          # MockMemoryLLM
├── agent_simple.py          # Simple memory agent; mocks activated transparently via config.py
├── config.py                # Constants + lab-environment module patching (USE_MOCK_APIS)
├── unsolved/
│   └── agent_simple.py      # Starter file with TODO placeholders for learners
├── dist/
│   └── agentic-memory-playground-mocked.tar.gz  # distributable archive
├── build_dist.sh            # rebuilds the tar.gz
├── examples/
│   └── create_agent_instance.py
└── utils/
    └── reset_database.py
```

---

## Resetting the database

For a clean state (e.g. before a lab run), reset the database used by `create_agent_instance.py`:

```bash
python utils/reset_database.py
```

MongoDB is still required; only the embedding and LLM calls are mocked.

---

## Original project

This repo is a copy of **Agentic Memory Playground** with the mock layer enabled and documented. The original project (with real OpenAI and Voyage AI) lives in:

- **Path:** `../agentic-memory-playground` (sibling directory)
- **Contents:** Same structure and examples; uses real API keys and no mocks unless `USE_MOCK_APIS=1` is set there as well.

Use the original when you have API keys and want real embeddings and LLM; use this mocked copy when you need to run the same flows without external APIs (e.g. in Instruqt or similar environments).

---

## Lab Integration (Instruqt / curriculum-labs)

These steps describe how to wire this project into the Instruqt lab on the feature branch of the `curriculum-labs` repo.

### 1. Copy the distributable archive

Copy `dist/agentic-memory-playground-mocked.tar.gz` into the solved assets folder for challenge 1:

```
.files/app/memory-for-ai-applications--memory-for-ai-applications/solved/1/
```

### 2. Copy the unsolved starter file

Copy `unsolved/agent_simple.py` into the unsolved assets folder for challenge 1:

```
.files/app/memory-for-ai-applications--memory-for-ai-applications/unsolved/1/
```

### 3. Extract the archive in `setup-mongodb` (challenge 1)

Around line 60 of the `setup-mongodb` script, add a line to extract the archive into `/lab`:

```bash
tar -xzf "${SOLVED_DIR}/agentic-memory-playground-mocked.tar.gz" -C /lab
```

### 4. Overwrite `agent_simple.py` with the unsolved version

Immediately after the extract step, replace the solved `agent_simple.py` with the TODO version so learners start with the correct starter file:

```bash
cp "${UNSOLVED_DIR}/agent_simple.py" /lab/agentic-memory-playground-mocked/agent_simple.py
```

### 5. Remove `setup_lab_folder`

Remove (or leave commented out) any call to `setup_lab_folder` in the setup script. That helper empties `/lab` before populating it, which would delete the extracted archive contents. The tar extraction above handles lab folder setup directly.
