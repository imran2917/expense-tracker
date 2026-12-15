from pathlib import Path
from zoneinfo import ZoneInfo

from dotenv import load_dotenv

# expense-tracker/ (project root) jahan .env rakhi hai
PROJECT_ROOT = Path(__file__).resolve().parents[3]
load_dotenv(PROJECT_ROOT / ".env")

MODEL_NAME = "openai/gpt-oss-20b"
RAG_PDF_PATH = Path(__file__).resolve().parent / "data" / "rag_guide.pdf"
PAKISTAN_TIMEZONE = ZoneInfo("Asia/Karachi")