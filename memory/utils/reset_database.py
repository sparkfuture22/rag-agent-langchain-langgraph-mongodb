"""
Reset MongoDB Database - Drop and Recreate Collections with Vector Index
This utility script resets the MongoDB database for the AI agent memory system.
"""
import os
import sys
import time
from pathlib import Path

# Add project root to path so config can be imported when run as python utils/reset_database.py
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


from dotenv import load_dotenv
from pymongo import MongoClient
from config import (
    DB_NAME,
    EMBEDDING_DIMS,
    EMBEDDING_FIELDS,
    EMBEDDING_MODEL,
    EMBEDDING_SIMILARITY,
)

# Load environment variables
MEMORY_DIR = Path(__file__).resolve().parent.parent
load_dotenv(MEMORY_DIR / ".env")

# Get MongoDB URI
mongodb_uri = os.getenv("MONGODB_URI")
if not mongodb_uri:
    raise RuntimeError(
        f"MONGODB_URI is not set in {MEMORY_DIR / '.env'}"
    )

print("="*70)
print("  MongoDB Database Reset Utility")
print("="*70)
print()

# Connect to MongoDB
print("Connecting to MongoDB...")
client = MongoClient(mongodb_uri)
db = client[DB_NAME]

# Drop the entire database
print(f"Dropping database '{DB_NAME}'...")
client.drop_database(DB_NAME)
print("✓ Database dropped")

# Wait for Atlas to process the drop
print("Waiting for Atlas to process...")
time.sleep(3)

# Verify database is gone
databases = client.list_database_names()
if DB_NAME in databases:
    print("⚠ Warning: Database still exists after drop")
else:
    print("✓ Database successfully removed")

print("✓ Collections will be created automatically on first agent use")
print("✓ Vector index will be configured automatically")

print()
print("="*70)
print("  Database Reset Complete")
print("="*70)
print()
print("Collections that will be created on first use:")
print("  - checkpoints: Short-term conversation state")
print("  - checkpoint_writes: Pending checkpoint writes")
print("  - memories: Long-term facts with vector search index")
print()
print("Vector Index Configuration:")
print(f"  - Embedding Model: {EMBEDDING_MODEL}")
print(f"  - Dimensions: {EMBEDDING_DIMS}")
print(f"  - Similarity Function: {EMBEDDING_SIMILARITY}")
print(f"  - Indexed Fields: {EMBEDDING_FIELDS}")
print()
print("Ready to run agent! 🚀")

client.close()
