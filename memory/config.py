"""
Configuration constants for the agentic memory playground.
"""

import os
import sys
import types

# Database configuration
DB_NAME = "agent_memory_simple"
MEMORY_COLLECTION = "memories"
CHECKPOINT_COLLECTION = "checkpoints"

# Embedding configuration
EMBEDDING_MODEL = "voyage-4-large"
EMBEDDING_DIMS = 1024
EMBEDDING_SIMILARITY = "dotProduct"
EMBEDDING_FIELDS = ["content"]

# MongoDB configuration
CHECKPOINT_TIMEOUT = 120  # seconds for Atlas vector index creation

# Conversation configuration
CONVERSATION_DELAY = 10  # seconds between interactions (mirrors realistic timing)

# LLM configuration
LLM_TEMPERATURE = 0
DEFAULT_MODEL = "gpt-4o"  # fallback model if MODEL env var not set

# ---------------------------------------------------------------------------
# Lab environment setup — transparent to agent code
# Set USE_MOCK_APIS=1 in the Instruqt environment to activate.
# ---------------------------------------------------------------------------
# _LAB = os.getenv("USE_MOCK_APIS", "").strip().lower() in ("1", "true", "yes")

# if _LAB:
#     # Provide a default model name so agent code doesn't require an API key
#     os.environ.setdefault("MODEL", "lab")

#     # Replace VoyageAI embeddings with a local deterministic implementation
#     from mocks.mock_embeddings import MockVoyageEmbeddings as _EmbClass
#     _lv = sys.modules.get("langchain_voyageai") or types.ModuleType("langchain_voyageai")
#     _lv.VoyageAIEmbeddings = _EmbClass
#     sys.modules["langchain_voyageai"] = _lv

#     # Replace the LLM with a rule-based local implementation
#     import langchain.agents as _la
#     _orig_create_agent = _la.create_agent

#     def _patched_create_agent(model, *args, **kwargs):
#         from mocks.mock_llm import MockMemoryLLM
#         tools = kwargs.get("tools", [])
#         tool_names = [t.name for t in (tools or [])]
#         save_name = next(
#             (n for n in tool_names if "save" in n.lower()), "save_memory"
#         )
#         search_name = next(
#             (n for n in tool_names if "retrieve" in n.lower() or "search" in n.lower()),
#             "retrieve_memories",
#         )
#         mock_llm = MockMemoryLLM(
#             save_tool_name=save_name,
#             search_tool_name=search_name,
#             use_manage_memory_schema=False,
#         )
#         return _orig_create_agent(mock_llm, *args, **kwargs)

#     _la.create_agent = _patched_create_agent
