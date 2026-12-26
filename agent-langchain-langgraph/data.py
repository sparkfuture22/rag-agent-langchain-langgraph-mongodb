import key_param
import os
import time
from pymongo import MongoClient
from pymongo.operations import SearchIndexModel
import voyageai
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_google_genai._common import GoogleGenerativeAIError
from google.genai.errors import ClientError
from datasets import load_dataset


docs = load_dataset("MongoDB/mongodb-docs")
chunked_docs = load_dataset("MongoDB/mongodb-docs-embedded")
DRY_RUN = os.getenv("DRY_RUN", "").lower() in {"1", "true", "yes"}
if DRY_RUN:
    print(f"Documents: {len(docs['train'])}")
    print(f"Chunks: {len(chunked_docs['train'])}")
    print("Dry run complete: no embeddings, database writes, or index creation.")
    raise SystemExit(0)

DIMENSIONS = 512
EMBED_BATCH_SIZE = 100
RATE_LIMIT_WAIT_SECONDS = 65
MAX_RATE_LIMIT_RETRIES = 3
#vo = voyageai.Client(api_key=key_param.voyage_api_key)
gemini_embedding_model = "gemini-embedding-001"
embeddings = GoogleGenerativeAIEmbeddings(
    model=gemini_embedding_model,
    google_api_key=key_param.google_api_key,
    output_dimensionality=DIMENSIONS
)




# Initialize a MongoDB Python client
mongodb_client = MongoClient(key_param.mongodb_uri)

#  Database name
DB_NAME = "ai_agents"
# Name of the collection with full documents- used for summarization
FULL_COLLECTION_NAME = "full_docs"
# Name of the collection for vector search- used for Q&A
VS_COLLECTION_NAME = "chunked_docs"
# Name of the vector search index
VS_INDEX_NAME = "vector_index"


db = mongodb_client[DB_NAME]
vs_collection = db[VS_COLLECTION_NAME]
full_collection = db[FULL_COLLECTION_NAME]
DIMENSIONS = 512

# for doc in docs["train"]:
#     # Insert the document into the full_docs collection
#     full_collection.insert_one(doc)

# Insert the documents into the full_docs collection for efficiency
full_collection.insert_many(docs["train"])
#raise SystemExit(0)

# for chunked_doc in chunked_docs["train"]:
#     embedding = vo.embed(chunked_doc["body"], model="voyage-3-lite", input_type="document").embeddings[0]
#     print(chunked_doc["body"])
#     print(embedding)
#     chunked_doc["embedding"] = embedding
#     vs_collection.insert_one(chunked_doc)

# Embed in batches to stay within Gemini's free-tier request quota.
def embed_with_rate_limit_retry(texts):
    for attempt in range(MAX_RATE_LIMIT_RETRIES):
        try:
            return embeddings.embed_documents(texts, batch_size=EMBED_BATCH_SIZE)
        except GoogleGenerativeAIError as exc:
            cause = exc.__cause__
            if not isinstance(cause, ClientError) or cause.code != 429:
                raise
            if attempt == MAX_RATE_LIMIT_RETRIES - 1:
                raise
            print(
                f"Gemini rate limit reached; retrying in "
                f"{RATE_LIMIT_WAIT_SECONDS} seconds..."
            )
            time.sleep(RATE_LIMIT_WAIT_SECONDS)


embeddings_list = []
chunked_bodies = [doc["body"] for doc in chunked_docs["train"]]
for batch_start in range(0, len(chunked_bodies), EMBED_BATCH_SIZE):
    batch = chunked_bodies[batch_start:batch_start + EMBED_BATCH_SIZE]
    embeddings_list.extend(embed_with_rate_limit_retry(batch))
    if batch_start + EMBED_BATCH_SIZE < len(chunked_bodies):
        print(
            f"Waiting {RATE_LIMIT_WAIT_SECONDS} seconds before the next "
            "embedding batch..."
        )
        time.sleep(RATE_LIMIT_WAIT_SECONDS)

for chunked_doc, embedding in zip(chunked_docs["train"], embeddings_list):
    # print(chunked_doc["body"])
    # print(embedding)
    chunked_doc["embedding"] = embedding
    vs_collection.insert_one(chunked_doc)
    

# model = {
#     "name": VS_INDEX_NAME,
#     "type": "vectorSearch",
#     "definition": {
#         "fields": [
#             {
#                 "type": "vector",
#                 "path": "embedding",
#                 "numDimensions": DIMENSIONS,
#                 "similarity": "cosine",
#             }
#         ]
#     },
# }

# vs_collection.create_search_index(model=model) 

#"similarity": "eucledean", "similarity": "cosine", "similarity": "dotProduct"
#"quantization": "none", "quantization": "scaler", "quantization": "binary"
index_definition = {
  "fields": [
    {
      "numDimensions": DIMENSIONS,
      "path": "embedding",
      "similarity": "cosine",
      "quantization": "none",
      "type": "vector"
    }
    # ,
    # {
    #   "path": "hasCode",
    #   "type": "filter"
    # }
  ]
}




vs_collection.create_search_index(
    SearchIndexModel(
        name=VS_INDEX_NAME,
        type="vectorSearch",
        definition=index_definition
    )
)