import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env", override=False)

FRONTEND_ORIGINS = [
    origin.strip().rstrip("/")
    for origin in os.getenv("FRONTEND_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",")
    if origin.strip()
]
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite").strip()
GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-20b").strip()
TIMEOUT_SECONDS = 20


def provider_key(provider, model):
    key = os.getenv(f"{provider.upper()}_API_KEY", "").strip()
    if not key or not model:
        raise ConfigurationError()
    return key


class ConfigurationError(Exception):
    """Missing provider configuration. Never include values in the message."""
