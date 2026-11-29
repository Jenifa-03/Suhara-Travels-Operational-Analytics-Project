import os
from pathlib import Path
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[3]
load_dotenv(ROOT / ".env")

DATA_MODE = os.getenv("SUHARA_DATA_MODE", "auto")  # auto | live | demo
LIVE_DIR = Path(os.getenv("SUHARA_OUTPUT_DIR", ROOT / "data" / "outputs"))
DEMO_DIR = ROOT / "data" / "sample"
DECISION_LOG = Path(os.getenv("SUHARA_DECISION_LOG", ROOT / "data" / "decisions.json"))
CORS_ORIGINS = [o.strip() for o in os.getenv("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",") if o.strip()]

# LLM is optional. Keys come ONLY from the environment; never logged.
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "rules")  # rules | groq | anthropic
LLM_API_KEY = os.getenv("LLM_API_KEY", "")
LLM_MODEL = os.getenv("LLM_MODEL", "")
LLM_TIMEOUT = float(os.getenv("LLM_TIMEOUT", "20"))
