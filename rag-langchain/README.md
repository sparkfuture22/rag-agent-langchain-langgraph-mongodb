# PDF RAG with LangChain, Gemini, and MongoDB Atlas

This project contains a Jupyter notebook that builds a retrieval-augmented generation (RAG) workflow from **The Little MongoDB Book** PDF. It extracts page metadata with Gemini, chunks the text, stores Gemini embeddings in MongoDB Atlas, and answers questions using Atlas Vector Search and a Gemini chat model.

## Workflow

[`rag.ipynb`](./rag.ipynb) walks through the following:

1. Import the project dependencies and load credentials through `key_param.py`.
2. Connect to MongoDB Atlas.
3. Load `sample_files/mongodb.pdf` with `PyPDFLoader`.
4. Filter out pages with 20 or fewer words.
5. Use `gemini-3.1-flash-lite` structured output to extract a title, keywords, and `hasCode` flag for each page. Requests are run synchronously in batches with a maximum concurrency of five.
6. Split pages into chunks of 500 characters with 150-character overlap.
7. Generate 512-dimensional embeddings with `gemini-embedding-001`.
8. Insert chunks and embeddings into MongoDB Atlas and create a vector search index.
9. Retrieve the top three relevant chunks, optionally filtering to pages where `hasCode` is `False`.
10. Generate a context-grounded answer with `gemini-3.1-flash-lite`.

The notebook processes every cleaned page. It calls `structured_llm.batch()` with `METADATA_BATCH_SIZE = 5`, which runs separate Gemini requests with bounded concurrency—not Google's asynchronous Batch API. Results are returned in input order. Lower the concurrency if Gemini returns rate-limit errors.

## Project Structure

```text
repository-root/
├── pyproject.toml
├── uv.lock
└── rag-langchain/
    ├── README.md
    ├── key_param.py
    ├── .env.example
    ├── .env
    ├── rag.ipynb
    └── sample_files/
        └── mongodb.pdf
```

## Prerequisites

- Python 3.14 or newer
- [`uv`](https://docs.astral.sh/uv/)
- A MongoDB Atlas cluster and a database user with permission to read/write the target collection and create a search index
- A Google Gemini API key with access to the configured models

The notebook uses:

- Database: `book_mongodb_chunks`
- Collection: `chunked_data`
- Vector search index: `vector_index`
- Embedding field: `embedding`
- Metadata filter field: `hasCode`

## Installation

Run commands from the repository root:

```bash
uv sync
```

This installs dependencies from the root `pyproject.toml` and `uv.lock`.

## Configure credentials

Create `.env` inside this `rag-langchain/` directory:

```bash
cp .env.example .env
```

Then edit `rag-langchain/.env`:

```dotenv
MONGODB_URI=mongodb+srv://<username>:<password>@<cluster-host>/<database>?retryWrites=true&w=majority
GOOGLE_API_KEY=<your-google-gemini-api-key>
```

The notebook imports `key_param.py`, which loads these variables from
`rag-langchain/.env`, regardless of whether Jupyter is started from the
repository root or this directory. Never commit `.env` or credentials.

## Run the notebook

From the repository root, start Jupyter with the notebook directory as its working directory so the PDF path resolves correctly:

```bash
cd rag-langchain
uv run --project .. jupyter lab
```

Open `rag.ipynb` and execute cells in order. The notebook makes Gemini API calls and writes to MongoDB during metadata extraction, embedding ingestion, and index creation. The ingestion cell is **not idempotent**: running it again can create duplicate documents. Run it once for a fresh collection or deliberately prepare the collection before re-ingestion.

## Vector search index

The notebook defines an Atlas Vector Search index on the `embedding` field and a filter index on `hasCode`:

```json
{
  "fields": [
    {
      "numDimensions": 512,
      "path": "embedding",
      "similarity": "cosine",
      "quantization": "none",
      "type": "vector"
    },
    {
      "path": "hasCode",
      "type": "filter"
    }
  ]
}
```

The notebook requests index creation after ingestion. Wait until the index status is **Ready** before running retrieval queries. If you create the index manually, use the `book_mongodb_chunks.chunked_data` collection and the definition above.

## Retrieval and answer generation

The notebook includes:

- `query_data1(query)`, which prints the top three similar chunks using a score threshold and a `hasCode == False` pre-filter.
- `query_data(query)`, which retrieves the top three chunks and passes their text and the question to Gemini through a RAG chain.

Example:

```python
query_data1("When did MongoDB begin supporting multi-document transactions?")
print(query_data("When did MongoDB begin supporting multi-document transactions?"))
```

The RAG prompt asks Gemini to use only retrieved context, say when the answer is not known, avoid unrelated questions, and keep recommendations specific to MongoDB.

## Model configuration

The active workflow uses Gemini for both metadata generation and final answers, and Gemini embeddings for vector search:

- Embeddings: `gemini-embedding-001`
- Dimensions: `512`
- Generative model: `gemini-3.1-flash-lite`
- Temperature: `0`

The notebook retains commented OpenAI and Voyage examples for reference; they are not used by the active workflow.

## Troubleshooting

### `MONGODB_URI` or `GOOGLE_API_KEY` is missing

Verify that `rag-langchain/.env` contains both variables, and restart the
notebook kernel after editing it.

### Vector search returns no results

- Confirm ingestion completed and `chunked_data` contains documents.
- Confirm `vector_index` exists and is **Ready**.
- Confirm the index uses the `embedding` field, 512 dimensions, and cosine similarity.
- Confirm the index includes `hasCode` as a filter field when using the pre-filtered retriever.

### Gemini quota or rate-limit error

Metadata extraction and embedding generation make Gemini API requests. Check the API key's model access and quota; retry after the quota window resets if necessary.

### `sample_files/mongodb.pdf` is not found

Start Jupyter from the `rag-langchain/` directory using the command above, or adjust the PDF path in the loader cell.

## Source PDF

The notebook uses **The Little MongoDB Book**. Preserve its original licensing and attribution terms; the PDF identifies its Attribution-NonCommercial 3.0 Unported license.
