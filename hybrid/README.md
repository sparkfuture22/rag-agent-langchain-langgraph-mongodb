# Hybrid Movie Search

This folder contains a MongoDB Atlas hybrid-search example that combines
semantic vector search and full-text search, then merges their rankings.

- [`hybrid.ipynb`](./hybrid.ipynb) is a self-contained demo. It creates sample
  movies, generates embeddings with Google's `gemini-embedding-001`, creates
  the required Atlas indexes, and runs the hybrid query.
- [`hybrid.py`](./hybrid.py) is the original script. It queries
  `sample_mflix.embedded_movies` and uses the precomputed query vector returned
  by [`lib.py`](./lib.py) from [`embedding.py`](./embedding.py). It does not
  populate the collection or create indexes.

## Requirements

- Python 3.14 or newer and `uv`
- A MongoDB Atlas cluster with Atlas Search and Vector Search support
- A Google API key for `gemini-embedding-001`
- MongoDB credentials with permission to read and write the target collection,
  create Search indexes, and list index status

Install the repository dependencies from the repository root:

```bash
uv sync
```

## Configure credentials

From the repository root, copy the example environment file:

```bash
cp hybrid/.env.example hybrid/.env
```

Set `MONGODB_URI` and `GOOGLE_API_KEY` in `hybrid/.env`. Keep this file private
and do not commit credentials.

## Run the notebook

Start JupyterLab from the `hybrid/` directory:

```bash
cd hybrid
uv run --project .. jupyter lab
```

Open `hybrid.ipynb` and run the cells in order. The sample-data cell:

1. Embeds ten original sample movie plots using `gemini-embedding-001` with
   1536 dimensions.
2. Upserts the sample documents into `sample_mflix.hybrid_demo_movies`.
3. Creates and waits for the `plot_vector` vector index and `plot_fts` Atlas
   Search index.

The notebook then embeds the query with the same model and dimensions and runs
the hybrid aggregation. It creates the database and collection on the first
write if they do not already exist. Re-running the sample-data cell updates
only its fixed demo IDs. It does not drop collections or modify
`sample_mflix.embedded_movies`.

The indexes are configured as:

- `plot_vector`: vector index on `plot_embedding`, 1536 dimensions, cosine
  similarity
- `plot_fts`: Atlas Search full-text index on `plot`

## Atlas Search index quota

Atlas limits the number of Search indexes available for a cluster size. If
index creation fails with an error such as `The maximum number of FTS indexes
has been reached for this instance size`, inspect the cluster's Search indexes
in Atlas. The sample documents may already have been written, and the vector
index may already exist because it is requested before `plot_fts`.

To keep this full hybrid-search example, free a Search index slot only after
confirming the index is unused, or move to a cluster tier with sufficient
capacity. Then rerun the sample-data cell; it upserts the same demo IDs and
skips indexes that already exist. If Atlas shows a failed `plot_fts` index for
this demo collection, remove/recreate only that failed demo index after the
quota is resolved. Do not remove an index used by another application.

## Original script

`hybrid.py` targets the existing `sample_mflix.embedded_movies` collection and
expects its `plot_vector` and `plot_fts` indexes to be ready. Its query vector
comes from the cached vector in `embedding.py`, unlike the notebook, which
generates fresh compatible vectors for both sample plots and the query. The
script does not create data or indexes.
