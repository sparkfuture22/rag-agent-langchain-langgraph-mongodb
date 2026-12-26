from os import getenv
from pathlib import Path

from dotenv import load_dotenv


load_dotenv(Path(__file__).resolve().parent.parent / ".env")


def _required(name: str) -> str:
    value = getenv(name)
    if not value:
        raise RuntimeError(f"Missing required environment variable: {name}")
    return value


mongodb_uri = _required("MONGODB_URI")
voyage_api_key = _required("VOYAGE_API_KEY")
openai_api_key = _required("LLM_API_KEY")
google_api_key = _required("GOOGLE_API_KEY")
