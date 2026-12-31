"""Configuration for the experimental multi-agent + RAG chatbot."""

from pathlib import Path

from core.config import get_settings

_settings = get_settings()

MODEL_NAME = _settings.groq_model
RAG_PDF_PATH = Path(__file__).resolve().parent / "data" / "rag_guide.pdf"
PAKISTAN_TIMEZONE = _settings.timezone
