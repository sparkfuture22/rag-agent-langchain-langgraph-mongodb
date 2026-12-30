# MongoDB LangGraph Agent

This workflow uses Google Gemini and MongoDB Atlas to answer questions from the MongoDB documentation and summarize documentation pages.

The primary workflow is [`agent.ipynb`](./agent.ipynb). It combines:

- MongoDB documentation dataset loading
- Gemini embeddings using `gemini-embedding-001`
- MongoDB Atlas data ingestion
- Atlas Vector Search
- LangGraph agent tools
- MongoDB-backed conversation memory

The ingestion and agent execution cells are disabled by default so notebook runs do not make paid/quota-limited API calls or write to MongoDB unless you explicitly enable them.

## Prerequisites

- Python 3.14 or newer
- [`uv`](https://docs.astral.sh/uv/)
- A MongoDB Atlas cluster
- A Google Gemini API key

The MongoDB database user must be able to read and write the `ai_agents` database and create a vector search index.

## Configuration

Create `.env` inside this `agent-langchain-langgraph/` directory:

```bash
cp .env.example .env
```

Edit `agent-langchain-langgraph/.env`:

```dotenv
MONGODB_URI=mongodb+srv://<username>:<password>@<cluster-host>/<database>?retryWrites=true&w=majority
GOOGLE_API_KEY=<your-google-gemini-api-key>
```

Do not commit `.env` or credentials to Git.

Install the project dependencies:

```bash
uv sync
```

## Run the Notebook

Start JupyterLab from this directory:

```bash
cd agent-langchain-langgraph
uv run --project .. jupyter lab
```

Open [`agent.ipynb`](./agent.ipynb) and run the cells in order.

### Notebook controls

- `RUN_DATASET_DRY_RUN = True` downloads dataset metadata/content and prints row counts without calling Gemini or connecting to MongoDB.
- `RUN_INGESTION = True` loads the documentation, generates 512-dimensional embeddings, inserts documents into MongoDB, and creates `vector_index`.
- `RUN_AGENT = True` sends questions to Gemini and queries MongoDB.
- `THREAD_ID` identifies a conversation thread; reuse it to preserve conversation memory.

The notebook creates one MongoDB client and compiles one LangGraph app for reuse throughout the kernel session. The shared client is used by retrieval and checkpointing; repeated agent calls reuse the compiled app.

## MongoDB Layout

The notebook uses:

- Database: `ai_agents`
- Source-page collection: `full_docs`
- Embedded-chunk collection: `chunked_docs`
- Vector index: `vector_index`
- Vector field: `embedding`
- Embedding dimensions: `512`
- Vector similarity: `cosine`
- Quantization: `none`

Wait until the vector search index status is **Ready** before running agent retrieval.

## Agent Tools

The LangGraph agent provides two MongoDB-backed tools:

- **Question answering:** embeds a query and runs an Atlas Vector Search query against `chunked_docs`.
- **Page summarization:** summary, overview, and synopsis requests force `get_page_content_for_summarization` to retrieve a full documentation page from `full_docs` by exact title before Gemini writes the summary. Use the title as stored in the collection.

The agent uses MongoDB checkpoints through `MongoDBSaver`, so reusing a thread ID preserves conversation history.

Use `ask_agent_detail()` to stream graph nodes and tool calls to notebook output:

```python
print(ask_agent_detail(
    "Summarize the MongoDB documentation page titled '<exact page title>'",
    thread_id="summary-demo",
))
```

Re-run the Section 6 cell after editing agent code to rebuild the compiled app with the latest graph behavior.

## Alternative CLI Workflow

The existing scripts remain available as alternatives to the notebook:

```bash
# Load and embed the documentation data
uv run agent-langchain-langgraph/data.py

# Run the agent
uv run agent-langchain-langgraph/main.py
```

For a read-only dataset-count check with the CLI ingestion script:

```bash
DRY_RUN=true uv run agent-langchain-langgraph/data.py
```

## Troubleshooting

### Missing credentials

Confirm that `agent-langchain-langgraph/.env` contains `MONGODB_URI` and
`GOOGLE_API_KEY`. Restart the notebook kernel after changing `.env`.

### Gemini quota or rate-limit errors

The notebook and CLI ingestion workflow retry Gemini `429` responses and wait between embedding batches. If quota remains exhausted, wait for the quota window to reset or use a Gemini plan with a higher limit.

### No vector search results

Verify that:

- Data ingestion completed.
- `vector_index` exists and is **Ready**.
- The index is on `chunked_docs.embedding`.
- The vector dimensions are `512`.
- The similarity is `cosine`.

### Duplicate or write errors

Ingestion is intended for initial loading and is not an idempotent upsert workflow. Re-running it against populated collections can create duplicates or encounter duplicate IDs. Clear or update the target collections deliberately before re-ingesting.

## Attribution

### Datasets

- [MongoDB/mongodb-docs](https://huggingface.co/datasets/MongoDB/mongodb-docs), CC BY 3.0
- [MongoDB/mongodb-docs-embedded](https://huggingface.co/datasets/MongoDB/mongodb-docs-embedded), CC BY 3.0

### Models and services

- [Google Gemini](https://ai.google.dev/): `gemini-embedding-001` and `gemini-3.1-flash-lite`
- [MongoDB Atlas](https://www.mongodb.com/cloud/atlas): database hosting and vector search
