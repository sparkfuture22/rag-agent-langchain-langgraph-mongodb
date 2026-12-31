import warnings
from embedding import embedding


def get_embedding(query_str: str):
    """
    Retrieve the embedding for a given query.

    Args:
      query (str): The query string.

    Returns:
      The embedding for the query if it exists in the embedding dictionary.
    """
    if query_str in embedding["query"]:
        return embedding["embedding"]
    else:
        warnings.warn(f"No embedding found for query: {query_str}")
        return None
