import os
from dotenv import load_dotenv
from hindsight_client import Hindsight

load_dotenv()

API_KEY = os.getenv("HINDSIGHT_API_KEY")
BASE_URL = os.getenv("HINDSIGHT_BASE_URL")
BANK_ID = os.getenv("HINDSIGHT_BANK_ID")

if not all([API_KEY, BASE_URL, BANK_ID]):
    raise ValueError("Missing Hindsight configuration in .env")

_client = None


def get_client():
    """Create a fresh Hindsight client when needed."""
    global _client

    if _client is None:
        _client = Hindsight(
            base_url=BASE_URL,
            api_key=API_KEY
        )

    return _client


def store_incident(content, metadata=None):
    client = get_client()

    return client.retain(
        bank_id=BANK_ID,
        content=content,
        context="SENTINEL production incident intelligence",
        metadata=metadata or {},
        tags=["sentinel", "incident"]
    )


def recall_incidents(query, max_tokens=3000):
    client = get_client()

    response = client.recall(
        bank_id=BANK_ID,
        query=query,
        max_tokens=max_tokens,
        budget="mid"
    )

    return [
        item.text
        for item in response.results
        if getattr(item, "text", None)
    ]


def reflect_on_incidents(query):
    client = get_client()

    response = client.reflect(
        bank_id=BANK_ID,
        query=query,
        budget="mid",
        max_tokens=1500
    )

    return response.text


def close_client():
    """Close the current client and allow a fresh one next time."""
    global _client

    if _client is not None:
        _client.close()
        _client = None


if __name__ == "__main__":
    try:
        print("SENTINEL Hindsight memory module loaded.")
        print("Bank configured:", bool(BANK_ID))
    finally:
        close_client()
