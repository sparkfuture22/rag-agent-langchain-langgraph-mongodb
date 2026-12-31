# MongoDB RAG and AI Agent Examples

This repository contains four Gemini-powered MongoDB projects:

- [`rag-langchain`](./rag-langchain/) provides a Jupyter notebook that builds a retrieval-augmented generation (RAG) workflow from a PDF.
- [`agent-langchain-langgraph`](./agent-langchain-langgraph/) provides a LangGraph agent that uses MongoDB Atlas Vector Search tools to answer questions and summarize documentation.
- [`memory`](./memory/) demonstrates short-term conversation checkpoints and long-term per-user memory with LangGraph and MongoDB.
- [`hybrid`](./hybrid/) demonstrates hybrid movie search with Atlas Vector Search and Atlas Search.

The examples use Google Gemini for embeddings and, where needed, generative responses. MongoDB Atlas provides vector storage, retrieval, and agent persistence.

## Repository Structure

```text
.
├── agent-langchain-langgraph/
│   ├── agent.ipynb   # Combined data ingestion and LangGraph agent notebook
│   ├── data.py       # CLI script: downloads data, creates embeddings, and loads MongoDB
│   ├── main.py       # CLI script: LangGraph agent with MongoDB retrieval tools
│   ├── key_param.py  # Loads credentials from the project .env file
│   └── .env.example
├── rag-langchain/
│   ├── rag.ipynb     # End-to-end PDF RAG notebook
│   ├── key_param.py  # Loads credentials from the project .env file
│   ├── .env.example
│   └── sample_files/
│       └── mongodb.pdf  # PDF used by the RAG notebook
├── memory/
│   ├── agent_simple.py             # Gemini agent with MongoDB-backed memory tools
│   ├── memory.ipynb                # Interactive memory demo
│   ├── examples/create_agent_instance.py
│   ├── utils/                      # Reset and inspect memory database
│   ├── .env.example                # Memory demo environment template
│   └── README.md
├── hybrid/
│   ├── hybrid.ipynb                # Sample data, embeddings, indexes, and hybrid search
│   ├── hybrid.py                   # Original hybrid search script
│   ├── embedding.py                # Cached query embedding for the original script
│   ├── search_index.json           # Vector index definition
│   ├── plot_index.json             # Atlas Search index definition
│   ├── .env.example
│   └── README.md
├── pyproject.toml
└── uv.lock
```

## Prerequisites

- Python 3.14 or newer
- [`uv`](https://docs.astral.sh/)
- A MongoDB Atlas cluster
- A Google Gemini API key

The MongoDB database user must be able to read and write the collections used by each workflow.

## Installation

From the repository root:

```bash
uv sync
```

This creates or updates the project `.venv` and installs the locked dependencies.

## Environment Configuration

Each project uses an `.env` file inside its own directory. Copy the matching
template and add credentials before running that workflow:

### PDF RAG

```bash
cd rag-langchain
cp .env.example .env
```

Edit `rag-langchain/.env`:

```dotenv
MONGODB_URI=mongodb+srv://<username>:<password>@<cluster-host>/<database>?retryWrites=true&w=majority
GOOGLE_API_KEY=<your-google-gemini-api-key>
```

The other workflows use separate environment files:

- Agent notebook and CLI: `agent-langchain-langgraph/.env`
- Memory demo: `memory/.env`
- Hybrid search notebook and script: `hybrid/.env`

See [memory setup](./memory/README.md#setup) for that workflow's configuration.
Never commit `.env` or credentials to Git.

The `key_param.py` files in `rag-langchain/` and `agent-langchain-langgraph/`
load the `.env` file located beside each script.

## Workflow 1: LangGraph MongoDB Agent

The combined [`agent-langchain-langgraph/agent.ipynb`](./agent-langchain-langgraph/agent.ipynb) notebook provides the primary workflow. It combines data ingestion and the LangGraph agent and uses:

- `gemini-embedding-001` for query embeddings
- `gemini-3.1-flash-lite` for generation and tool calling
- LangGraph for the agent loop
- MongoDB Atlas Vector Search for document retrieval
- MongoDB as a LangGraph checkpointer for conversation memory

The notebook uses:

- Database: `ai_agents`
- Full-document collection: `full_docs`
- Chunk collection: `chunked_docs`
- Vector index: `vector_index`
- Embedding dimensions: `512`

The notebook lets you:

- Download and inspect the MongoDB documentation datasets.
- Ingest source pages and generate Gemini embeddings for document chunks.
- Create the Atlas Vector Search index.
- Retrieve relevant MongoDB documentation using vector search.
- Summarize a documentation page by forcing `get_page_content_for_summarization` to retrieve it by exact title. Summary, overview, and synopsis requests use this tool before generating the summary.
- Remember prior messages within a thread.
- Inspect graph progress with `ask_agent_detail()`, which streams node updates and reports tool calls.

The notebook creates one MongoDB client and compiles the LangGraph app once, then reuses both for ingestion, retrieval, checkpointing, and repeated questions during the kernel session. `ask_agent()` remains the concise call; `ask_agent_detail()` shows the graph flow.

```python
print(ask_agent_detail(
    "Summarize the MongoDB documentation page titled '<exact page title>'",
    thread_id="summary-demo",
))
```

Run the Section 6 cell after editing the agent code so the compiled app uses the latest graph and tool-selection behavior.

### Run the Agent Notebook

Start JupyterLab from `agent-langchain-langgraph/` so notebook-relative configuration uses the project directory:

```bash
cd agent-langchain-langgraph
uv run --project .. jupyter lab
```

Open `agent.ipynb` and run the cells in order.

- Set `RUN_DATASET_DRY_RUN = True` to verify dataset counts without Gemini API calls or MongoDB writes.
- Set `RUN_INGESTION = True` to download the datasets, generate embeddings, insert documents, and create the vector search index.
- Wait until `vector_index` is **Ready** before running retrieval.
- Set `RUN_AGENT = True` to ask the agent questions and test conversation memory with `THREAD_ID`.

Ingestion and agent execution are disabled by default. Embedded-chunk ingestion is batched and waits between batches to respect Gemini free-tier quota limits.

### CLI Alternatives

The original scripts remain available:

```bash
# Load and index agent data
uv run agent-langchain-langgraph/data.py

# Run the agent
uv run agent-langchain-langgraph/main.py
```

To verify dataset counts with the ingestion script without making Gemini API calls or MongoDB writes:

```bash
DRY_RUN=true uv run agent-langchain-langgraph/data.py
```

## Workflow 2: PDF RAG Notebook

The notebook in [`rag-langchain/rag.ipynb`](./rag-langchain/rag.ipynb) builds a RAG workflow from `sample_files/mongodb.pdf`.

It:

1. Loads the PDF and removes short pages.
2. Uses Gemini structured output to extract titles, keywords, and code metadata. Metadata requests run through LangChain's synchronous `structured_llm.batch()` with a maximum concurrency of five.
3. Splits documents into 500-character chunks with 150-character overlap.
4. Generates 512-dimensional Gemini embeddings.
5. Stores chunks in MongoDB Atlas.
6. Creates a cosine vector search index.
7. Retrieves the top three relevant chunks.
8. Generates answers with `gemini-3.1-flash-lite`.

Metadata extraction processes every cleaned page using bounded concurrent requests (maximum concurrency five). This is LangChain's synchronous batching of individual Gemini requests, not Google's asynchronous Batch API, and it still uses standard Gemini request quota.

The notebook uses:

- Database: `book_mongodb_chunks`
- Collection: `chunked_data`
- Vector index: `vector_index`

### Run the Notebook

Start JupyterLab from `rag-langchain/` so the relative PDF path resolves:

```bash
cd rag-langchain
uv run --project .. jupyter lab
```

Open `rag.ipynb` and run the cells in order.

The notebook creates the vector search index after ingestion. Wait until the index status is **Ready** before running retrieval queries.

## Workflow 3: MongoDB Agent Memory

The [`memory/`](./memory/) example provides a conversational Gemini agent with:

- **Short-term memory:** MongoDB checkpointer state scoped to a conversation thread.
- **Long-term memory:** User-specific facts stored by `MongoDBStore`, searchable across threads.
- **Memory tools:** The agent can save and retrieve information through custom tools.
- **Atlas vector search:** Uses `gemini-embedding-001` with 512-dimensional embeddings and `dotProduct` similarity.

The demo runs sample conversations for two users to illustrate memory persistence and user isolation. Follow the [memory README](./memory/README.md) for prerequisites, environment setup, and details.

Run it from the `memory/` directory:

```bash
cd memory
cp .env.example .env
# Add MONGODB_URI, GOOGLE_API_KEY, and MODEL to .env
python3 examples/create_agent_instance.py
```

Alternatively, start JupyterLab from `memory/` and open [`memory.ipynb`](./memory/memory.ipynb):

```bash
uv run --project .. jupyter lab
```

The notebook loads configuration from `memory/.env`, validates the required settings, and runs each sample conversation in a separate cell. Run the cells in order; you can rerun individual conversations afterward. If `RESET_DB=true` is set in `memory/.env`, the notebook asks you to type `agent_memory_simple` before dropping that database.

Set `RESET_DB=true` in `memory/.env` only when you intend to delete the `agent_memory_simple` database before the demo. To inspect stored memories, run `python3 utils/check_memories.py` from `memory/`.

If Atlas reports that the search-index quota is exhausted, this example continues with basic memory storage and retrieval; semantic vector search will be unavailable until the quota issue is resolved.

## Workflow 4: Hybrid Movie Search

The [`hybrid/hybrid.ipynb`](./hybrid/hybrid.ipynb) notebook demonstrates a
hybrid query that combines Atlas Vector Search with Atlas Search full-text
results and sums reciprocal-rank scores.

The notebook is self-contained and uses:

- Database: `sample_mflix`
- Demo collection: `hybrid_demo_movies`
- Vector field: `plot_embedding`
- Vector index: `plot_vector` (1536 dimensions, cosine similarity)
- Full-text index: `plot_fts` (indexes `plot`)
- Embedding model: Google's `gemini-embedding-001`

Run `uv sync` at the repository root, configure `MONGODB_URI` and
`GOOGLE_API_KEY` in `hybrid/.env`, then start JupyterLab from `hybrid/`:

```bash
cp hybrid/.env.example hybrid/.env
cd hybrid
uv run --project .. jupyter lab
```

Open `hybrid.ipynb` and run the cells in order. Its setup cell generates
embeddings for ten original sample plots and upserts only the notebook's stable
demo IDs. It creates `sample_mflix.hybrid_demo_movies` and its indexes if
needed; it does not drop data or modify `sample_mflix.embedded_movies`. Atlas
Search indexes can take a few minutes to become queryable.

Atlas clusters have Search index limits that depend on cluster size. If index
creation reports that the maximum number of FTS indexes has been reached,
inspect the Atlas Search indexes and free a slot only if an index is confirmed
unused, or use a tier with sufficient capacity. The sample documents may
already be written, and `plot_vector` may already have been created before
creation of `plot_fts` fails. Rerunning the setup cell upserts the same sample
IDs and skips indexes that already exist.

The original [`hybrid/hybrid.py`](./hybrid/hybrid.py) is separate: it expects
the existing `sample_mflix.embedded_movies` collection and indexes, and uses a
cached query vector. It does not populate data or create indexes. See the
[hybrid README](./hybrid/README.md) for details.

## MongoDB Vector Index

The RAG notebook uses a vector index with:

- Path: `embedding`
- Dimensions: `512`
- Similarity: `cosine`
- Quantization: `none`

The agent notebook and ingestion script both create a vector index for `chunked_docs` using the same dimensions and cosine similarity.

## Troubleshooting

### `MONGODB_URI` or `GOOGLE_API_KEY` is missing

Confirm that the active workflow has a local `.env` file:

- PDF RAG: `rag-langchain/.env`
- LangGraph agent: `agent-langchain-langgraph/.env`
- Memory demo: `memory/.env`
- Hybrid search: `hybrid/.env`

Each file must contain the variables required by that workflow. Restart the
notebook kernel after editing `.env`.

### Gemini quota or rate-limit errors

The agent notebook and ingestion script retry `429` quota errors and wait between embedding batches. If the quota remains exhausted, wait for the quota window to reset or use a Gemini plan with a higher limit.

### MongoDB vector search returns no results

- Confirm that the expected database and collection contain documents.
- Confirm that the vector index exists and is **Ready**.
- Confirm that the index path is `embedding`.
- Confirm that the index dimensions are `512`.
- Confirm that the index uses cosine similarity.

### The notebook inserts duplicate documents

Re-running the notebook ingestion can insert duplicate chunks. Clear the target collection before a clean re-ingestion, or modify the ingestion logic to use an upsert strategy.

## Models and Data

The repository uses:

- `gemini-embedding-001` for embeddings (512 dimensions in the RAG, agent, and memory workflows; 1536 dimensions in the hybrid demo)
- `gemini-3.1-flash-lite` for generative responses
- MongoDB Atlas for storage and vector search
- MongoDB documentation datasets for the LangGraph agent
- The Little MongoDB Book PDF for the notebook RAG workflow

The MongoDB documentation datasets are from Hugging Face:

- `MongoDB/mongodb-docs`
- `MongoDB/mongodb-docs-embedded`
