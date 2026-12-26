# RAG with LangChain and MongoDB Atlas

This project demonstrates a retrieval-augmented generation (RAG) workflow built with LangChain, Google Gemini, and MongoDB Atlas Vector Search.

The notebook loads **The Little MongoDB Book** PDF, extracts structured metadata from each page, splits the pages into chunks, creates Gemini embeddings, stores the chunks in MongoDB Atlas, and uses vector similarity search to answer questions with a Gemini chat model.

## Workflow

The `rag.ipynb` notebook performs the following steps:

1. Loads environment variables from a `.env` file.
2. Connects to MongoDB Atlas with `pymongo`.
3. Loads `sample_files/mongodb.pdf` with `PyPDFLoader`.
4. Removes pages with 20 words or fewer.
5. Uses `ChatGoogleGenerativeAI` with structured output to extract:
   - A page title
   - Keywords
   - Whether the page contains code
6. Splits the documents into 500-character chunks with 150-character overlap.
7. Generates 768-dimensional embeddings with `gemini-embedding-001`.
8. Stores the chunks and embeddings in MongoDB Atlas.
9. Creates a MongoDB Atlas vector search index on the `embedding` field.
10. Retrieves the top three similar chunks for a question.
11. Sends the retrieved context and question to `gemini-3.1-flash-lite` through a LangChain RAG chain.

## Project Structure

```text
.
├── rag.ipynb                 # End-to-end RAG notebook
├── sample_files/
│   └── mongodb.pdf           # Source PDF
├── pyproject.toml            # Python and dependency configuration
├── uv.lock                   # Locked dependencies
└── README.md
```

## Prerequisites

- Python 3.14 or newer
- A MongoDB Atlas cluster
- A MongoDB database user with permission to read and write the target collection
- A Google AI API key with access to the configured Gemini models
- [`uv`](https://docs.astral.sh/uv/) for dependency management

The notebook uses the following MongoDB resources:

- Database: `book_mongodb_chunks`
- Collection: `chunked_data`
- Vector search index: `vector_index`

## Installation

Clone the repository and install the locked dependencies:

```bash
git clone https://github.com/sparkfuture22/rag-langchain-mongodb.git
cd rag-langchain-mongodb
uv sync
```

The project requires Python 3.14 or newer, as defined in `pyproject.toml`.

## Environment Configuration

Create a `.env` file in the project root:

```dotenv
MONGODB_URI=mongodb+srv://<username>:<password>@<cluster-host>/<database>?retryWrites=true&w=majority
GOOGLE_API_KEY=<your-google-ai-api-key>
```

Use the connection string for your MongoDB Atlas cluster. The notebook reads `MONGODB_URI` and `GOOGLE_API_KEY` with `python-dotenv`.

Do not commit `.env` or any credentials to the repository.

## MongoDB Atlas Vector Index

The notebook creates a vector search index with this configuration:

```json
{
  "fields": [
    {
      "numDimensions": 768,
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

The `hasCode` filter allows retrieval to exclude pages that contain code. The notebook creates the index after ingesting the documents.

If the index is not created automatically by the notebook, create it in MongoDB Atlas on the `book_mongodb_chunks.chunked_data` collection with:

- Index name: `vector_index`
- Index type: `Vector Search`
- Definition: the JSON shown above

Wait until the index status is **Ready** before running retrieval queries.

## Running the Notebook

Start JupyterLab through the project environment:

```bash
uv run jupyter lab
```

Open `rag.ipynb` and run the cells in order.

The notebook has a testing comment that can limit metadata extraction to the first ten pages:

```python
# for page in cleaned_pages[:10]:
```

For a complete ingestion, leave the loop using all cleaned pages:

```python
for page in cleaned_pages:
```

## Retrieval and Answer Generation

The retrieval step uses:

- Similarity search
- The top three most relevant chunks
- A pre-filter that selects documents where `hasCode` is `False`

The RAG prompt instructs the model to:

- Answer only from the supplied context
- Say when it does not know the answer
- Avoid answering unrelated questions
- Restrict recommendations to MongoDB

The notebook demonstrates a direct retrieval query and a complete RAG answer:

```python
query_data1("When did MongoDB begin supporting multi-document transactions?")
print(query_data("When did MongoDB begin supporting multi-document transactions?"))
```

`query_data1()` prints the retrieved documents. `query_data()` builds the RAG chain and returns the generated answer.

## Model Configuration

The notebook currently uses:

- Embeddings: `gemini-embedding-001`
- Embedding dimensions: `768`
- Chat model: `gemini-3.1-flash-lite`
- Chat temperature: `0`

The notebook also contains commented examples for OpenAI and Voyage AI embeddings, but those providers are not active in the default workflow.

## Re-running Ingestion

The ingestion cell uses `MongoDBAtlasVectorSearch.from_documents(...)` to add chunks and embeddings to the collection. Re-running it may insert duplicate documents.

For a clean ingestion, clear the target collection or delete its existing documents before running the ingestion cells again. The vector search index can remain in place if it is still configured for the same collection.

## Troubleshooting

### `MONGODB_URI` is not set

Confirm that `.env` exists in the project root and contains a valid `MONGODB_URI`.

### `GOOGLE_API_KEY` is not set

Confirm that `.env` contains a valid `GOOGLE_API_KEY` and that the key has access to the configured Gemini models.

### Vector search returns no results

- Confirm that the `vector_index` search index exists on `chunked_data`.
- Wait for the index status to become **Ready**.
- Confirm that the index path is `embedding`, has 768 dimensions, and uses cosine similarity.
- Confirm that ingestion completed and documents were added to the collection.

### The `hasCode` filter is not accepted

The `hasCode` field must be present in the stored documents and included as a filter field in the Atlas vector search index definition.

## License

The source PDF is **The Little MongoDB Book** and retains its original licensing and attribution requirements.
