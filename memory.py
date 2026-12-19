
import os
import streamlit as st
from dotenv import load_dotenv
from hindsight_client import Hindsight

load_dotenv()


def get_setting(name):
    """Read configuration from environment variables or Streamlit secrets."""
    value = os.getenv(name)

    if value:
        return value

    try:
        return st.secrets.get(name)
    except Exception:
        return None


API_KEY = get_setting("HINDSIGHT_API_KEY")
BASE_URL = get_setting("HINDSIGHT_BASE_URL")
BANK_ID = get_setting("HINDSIGHT_BANK_ID")

missing = [
    name
    for name, value in [
        ("HINDSIGHT_API_KEY", API_KEY),
        ("HINDSIGHT_BASE_URL", BASE_URL),
        ("HINDSIGHT_BANK_ID", BANK_ID),
    ]
    if not value
]

if missing:
    raise ValueError(
        "Missing Hindsight configuration: " + ", ".join(missing)
    )

_client = None


def get_client():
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
    global _client

    if _client is not None:
        _client.close()
        _client = None


