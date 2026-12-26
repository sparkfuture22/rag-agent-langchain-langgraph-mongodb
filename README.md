# MongoDB RAG and AI Agent Examples

This repository contains two Gemini-powered MongoDB projects:

- [`rag-langchain`](./rag-langchain/) provides a Jupyter notebook that builds a retrieval-augmented generation (RAG) workflow from a PDF.
- [`agent-langchain-langgraph`](./agent-langchain-langgraph/) provides a LangGraph agent that uses MongoDB Atlas Vector Search tools to answer questions and summarize documentation.

Both workflows use Google Gemini for embeddings and generative responses, and MongoDB Atlas for vector storage and retrieval.

## Repository Structure

```text
.
├── agent-langchain-langgraph/
│   ├── data.py       # Downloads data, creates Gemini embeddings, and loads MongoDB
│   ├── main.py       # LangGraph agent with MongoDB retrieval tools
│   └── key_param.py  # Loads credentials from the project .env file
├── rag-langchain/
│   ├── rag.ipynb     # End-to-end PDF RAG notebook
│   └── key_param.py  # Loads credentials from the project .env file
│   └── sample_files/
│       └── mongodb.pdf  # PDF used by the RAG notebook
├── pyproject.toml
├── uv.lock
└── .env.example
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

Create `.env` in the repository root:

```dotenv
MONGODB_URI=mongodb+srv://<username>:<password>@<cluster-host>/<database>?retryWrites=true&w=majority
GOOGLE_API_KEY=<your-google-gemini-api-key>
```

Do not commit `.env` or credentials to Git.

The `key_param.py` files in both project directories load these values from the root `.env`.

## Workflow 1: LangGraph MongoDB Agent

The agent in [`agent-langchain-langgraph/main.py`](./agent-langchain-langgraph/main.py) uses:

- `gemini-embedding-001` for query embeddings
- `gemini-3.1-flash-lite` for generation and tool calling
- LangGraph for the agent loop
- MongoDB Atlas Vector Search for document retrieval
- MongoDB as a LangGraph checkpointer for conversation memory

### Load Agent Data

Run the ingestion script once to download the MongoDB documentation datasets, generate Gemini embeddings, insert documents into MongoDB, and create the vector search index:

```bash
uv run agent-langchain-langgraph/data.py
```

The script uses:

- Database: `ai_agents`
- Full-document collection: `full_docs`
- Chunk collection: `chunked_docs`
- Vector index: `vector_index`
- Embedding dimensions: `512`

The ingestion script embeds documents in batches and waits between batches to respect Gemini free-tier quota limits.

To verify dataset counts without making Gemini API calls or MongoDB writes:

```bash
DRY_RUN=true uv run agent-langchain-langgraph/data.py
```

### Run the Agent

```bash
uv run agent-langchain-langgraph/main.py
```

The agent can:

- Retrieve relevant MongoDB documentation using vector search.
- Retrieve a complete documentation page by title.
- Remember prior messages within a thread.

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

## MongoDB Vector Index

The RAG notebook uses a vector index with:

- Path: `embedding`
- Dimensions: `512`
- Similarity: `cosine`
- Quantization: `none`

The agent ingestion script creates a vector index for `chunked_docs` using the same dimensions and cosine similarity.

## Troubleshooting

### `MONGODB_URI` or `GOOGLE_API_KEY` is missing

Confirm that `.env` exists in the repository root and contains both variables.

### Gemini quota or rate-limit errors

The agent ingestion script retries `429` quota errors and waits between embedding batches. If the quota remains exhausted, wait for the quota window to reset or use a Gemini plan with a higher limit.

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

- `gemini-embedding-001` for 512-dimensional embeddings
- `gemini-3.1-flash-lite` for generative responses
- MongoDB Atlas for storage and vector search
- MongoDB documentation datasets for the LangGraph agent
- The Little MongoDB Book PDF for the notebook RAG workflow

The MongoDB documentation datasets are from Hugging Face:

- `MongoDB/mongodb-docs`
- `MongoDB/mongodb-docs-embedded`
