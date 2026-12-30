from os import getenv
from pathlib import Path

from dotenv import load_dotenv


load_dotenv(Path(__file__).resolve().parent / ".env")

def _required(name: str) -> str:
    value = getenv(name)
    if not value:
        raise RuntimeError(f"Missing required environment variable: {name}")
    return value


mongodb_uri = _required("MONGODB_URI")
google_api_key = _required("GOOGLE_API_KEY")
#print(f"mongodb_uri: {mongodb_uri}")
