"""
MongoDB Memory Store Demo - AI Agent with Persistent Memory
This demonstrates how MongoDB can be used as a memory store for AI agents.

Key MongoDB Features Used:
- Collections: Store both conversation checkpoints and long-term memories
- Vector Search: Enable semantic retrieval of relevant memories
- Namespaces: Isolate memories per user for multi-tenant applications
- Indexes: Optimize vector similarity search performance
"""
import os
from pathlib import Path
import sys
import time


# Add project root to path so agent_simple and config can be imported
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from dotenv import load_dotenv
from pymongo import MongoClient

MEMORY_DIR = Path(__file__).resolve().parent.parent

# Load the memory project's own .env before importing modules that initialize
# embeddings or models.
load_dotenv(MEMORY_DIR / ".env")

from agent_simple import create_memory_agent
from config import CONVERSATION_DELAY, DB_NAME


# Set UTF-8 encoding for Windows console
if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8')

# Get MongoDB URI from environment
mongodb_uri = os.getenv("MONGODB_URI")
model = os.getenv("MODEL")
google_api_key = os.getenv("GOOGLE_API_KEY")

missing = [
    name
    for name, value in (
        ("MONGODB_URI", mongodb_uri),
        ("GOOGLE_API_KEY", google_api_key),
        ("MODEL", model),
    )
    if not value
]
if missing:
    raise RuntimeError(
        f"Missing required environment variable(s) in {MEMORY_DIR / '.env'}: "
        + ", ".join(missing)
    )

print("="*70)
print("  MongoDB Memory Store Demo for AI Agents")
print("="*70)
print(f"Model: {model}")
print("MongoDB: Connected\n")

# Reset database if requested (useful when corrupt state detected)
reset_db = os.getenv("RESET_DB", "false").lower() == "true"
if reset_db:
    print("Resetting database due to RESET_DB=true...")
    with MongoClient(mongodb_uri) as client:
        client.drop_database(DB_NAME)
    print("✓ Database reset complete\n")

# Create the agent instance (MongoDB vector index is created automatically)
agent = create_memory_agent(mongodb_uri, model=model)

def chat(user_id, thread_id, message):
    """Send a message and print the response"""
    config = {"configurable": {"user_id": user_id, "thread_id": thread_id}}
    print(f"\n[User: {user_id}, Thread: {thread_id}]")
    print(f"User: {message}")
    response = agent.invoke(
        {"messages": [{"role": "user", "content": message}]},
        config=config
    )
    assistant_reply = response['messages'][-1].content
    print(f"Agent: {assistant_reply}")

    return assistant_reply

# =============================================================================
# Conversation 1: Sarah shares a dietary restriction
# =============================================================================
print("\n" + "="*70)
print("  Conversation 1: Sarah - Introduction")
print("="*70)

chat("sarah", "thread-1", "Hey! Just so you know, I have a severe peanut allergy — it's really important when I'm eating out.")
# Wait between interactions to mirror realistic conversation timing
time.sleep(CONVERSATION_DELAY)
chat("sarah", "thread-1", "I'm looking for a good Thai restaurant in my neighborhood.")

# =============================================================================
# Conversation 2: Sarah in a new thread asks for dinner suggestions
# =============================================================================
print("\n" + "="*70)
print("  Conversation 2: Sarah - New Thread")
print("="*70)

# Wait between interactions to mirror realistic conversation timing
time.sleep(CONVERSATION_DELAY)
chat("sarah", "thread-2", "I'm heading out for dinner tonight — can you help me pick a restaurant?")

# =============================================================================
# Conversation 3: Mike introduces himself
# =============================================================================
print("\n" + "="*70)
print("  Conversation 3: Mike - Introduction")
print("="*70)

# Wait between interactions to mirror realistic conversation timing
time.sleep(CONVERSATION_DELAY)
chat("mike", "thread-3", "Hi! I'm Mike. I'm a total foodie — I'll try pretty much anything.")
# Wait between interactions to mirror realistic conversation timing
time.sleep(CONVERSATION_DELAY)
chat("mike", "thread-3", "What's a good spot for dinner tonight?")

# =============================================================================
# Conversation 4: Mike in a new thread - isolation test
# =============================================================================
print("\n" + "="*70)
print("  Conversation 4: Mike - New Thread")
print("="*70)

# Wait between interactions to mirror realistic conversation timing
time.sleep(CONVERSATION_DELAY)
chat("mike", "thread-4", "What do you know about my food preferences?")
# Wait between interactions to mirror realistic conversation timing
time.sleep(CONVERSATION_DELAY)
chat("mike", "thread-4", "I'm trying a Thai restaurant tonight. Are there any food allergies or dietary restrictions I should let them know about?")
