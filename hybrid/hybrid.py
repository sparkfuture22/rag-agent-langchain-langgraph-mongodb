#!/bin/env python3
import os
import sys

from dotenv import load_dotenv
from lib import get_embedding
from pymongo import MongoClient
from pymongo.errors import ConnectionFailure, OperationFailure

#load_dotenv('/app/.env')
load_dotenv()

#URI = os.environ.get("CONNECTION_STRING")
URI = os.environ.get("MONGODB_URI")
DB_NAME = "sample_mflix"
COLLECTION_NAME = "embedded_movies"
EMBEDDED_FIELD_NAME = "plot_embedding"
VS_INDEX_NAME = "plot_vector"
FTS_INDEX_NAME = "plot_fts"
VECTOR_PRIORITY = 1
FTS_PRIORITY = 1
LIMIT = 10
OVER_REQUEST_FACTOR = 10
NUM_CANDIDATES = LIMIT * OVER_REQUEST_FACTOR
QUERY = "heist movies involving a bank"

client = MongoClient(URI)
db = client[DB_NAME]
collection = db[COLLECTION_NAME]

def add_score_stage(field_name, priority):
    """
    Generates a pipeline stage that adds a new field to each document based on a calculation.

    Args:
        field_name (str): The name of the new field.
        priority (int): The priority value used in the calculation.

    Returns:
        dict: A pipeline stage.
    """
    return {
        "$addFields": {field_name: {"$divide": [1.0, {"$add": ["$rank", priority, 1]}]}}
    }


def add_project_stage(field_name):
    """
    Adds a $project stage to the MongoDB aggregation pipeline.

    Args:
        field_name (str): The name of the field to include in the $project stage.

    Returns:
        dict: The $project stage as a dictionary.
    """
    return {
        "$project": {
            "_id": "$docs._id",
            "title": "$docs.title",
            "plot": "$docs.plot",
            "runtime": "$docs.runtime",
            f"{field_name}": 1,
        }
    }


vector_search_stage = {
    "$vectorSearch": {
        "index": VS_INDEX_NAME,
        "path": EMBEDDED_FIELD_NAME,
        "numCandidates": NUM_CANDIDATES,
        "queryVector": get_embedding(QUERY),
        "limit": LIMIT,
    }
}

group_stage = {
    "$group": {
        "_id": None,
        "docs": {"$push": "$$ROOT"},
    }
}

unwind_stage = {
    "$unwind": {"path": "$docs", "includeArrayIndex": "rank"},
}

text_search_stage = {
    "$search": {
        "index": FTS_INDEX_NAME,
        "text": {
            "query": QUERY,
            "path": "plot",
        },
    }
}

limit_stage = {"$limit": LIMIT}


def generate_text_search_pipeline():
    """
    Generates a text search pipeline for performing a full-text search.

    Returns:
        list: A list of pipeline stages for performing a full-text search.
    """
    return [
        text_search_stage,
        limit_stage,
        group_stage,
        unwind_stage,
        add_score_stage("fts_score", FTS_PRIORITY),
        add_project_stage("fts_score"),
    ]


# Contains the full-text search pipeline
union_with_stage = {
    "$unionWith": {
        "coll": COLLECTION_NAME,
        "pipeline": generate_text_search_pipeline(),
    }
}

group_combine_search_results = {
    "$group": {
        "_id": "$_id",
        "vs_score": {"$max": "$vs_score"},
        "fts_score": {"$max": "$fts_score"},
        "title": {"$first": "$title"},
        "plot": {"$first": "$plot"},
        "runtime": {"$first": "$runtime"},
    }
}

project_combined_results = {
    "$project": {
        "_id": 1,
        "title": 1,
        "plot": 1,
        "runtime": 1,
        "vs_score": {"$ifNull": ["$vs_score", 0]},
        "fts_score": {"$ifNull": ["$fts_score", 0]},
    }
}

add_hybrid_score_stage = {
    "$addFields": {"score": {"$add": ["$vs_score", "$fts_score"]}}
}

sort_stage = {"$sort": {"score": -1}}

pipeline = [
    vector_search_stage,
    group_stage,
    unwind_stage,
    add_score_stage("vs_score", VECTOR_PRIORITY),
    add_project_stage("vs_score"),
    union_with_stage,
    group_combine_search_results,
    project_combined_results,
    add_hybrid_score_stage,
    sort_stage,
    limit_stage,
]


def main():
    """
    Connects to MongoDB and runs an aggregation query to execute a hybrid search on the `embedded_movies` collections using both vector search and full-text search.
    """
    try:
        results = collection.aggregate(pipeline)
        for result in results:
            print(result)
    except (ConnectionFailure, OperationFailure) as e:
        print(f"Trouble with the connection to the Atlas Cluster: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()