"""Check what's stored in the memories collection"""
import os
import sys
from pathlib import Path
import pprint

# Add project root to path so config can be imported when run as python utils/reset_database.py
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from dotenv import load_dotenv
from pymongo import MongoClient

MEMORY_DIR = Path(__file__).resolve().parent.parent
load_dotenv(MEMORY_DIR / ".env")

mongodb_uri = os.getenv('MONGODB_URI')
if not mongodb_uri:
    raise EnvironmentError(
        f"MONGODB_URI is not set in {MEMORY_DIR / '.env'}"
    )
with MongoClient(mongodb_uri) as client:
    db = client['agent_memory_simple']

    print('=== MEMORIES IN DATABASE ===\n')
    with db['memories'].find() as cursor:
        for doc in cursor:
            print(f"Namespace: {doc.get('namespace')}")
            print(f"Key: {doc.get('key')}")
            print(f"Value: {doc.get('value')}")
            #pprint.pprint(doc)
            print(f"---")
