"""
Lab-compatible implementations of VoyageAI embeddings and OpenAI LLM.
Activated transparently by config.py when USE_MOCK_APIS=1 is set in the environment.
"""

from mocks.mock_embeddings import MockVoyageEmbeddings
from mocks.mock_llm import MockMemoryLLM

__all__ = ["MockVoyageEmbeddings", "MockMemoryLLM"]
