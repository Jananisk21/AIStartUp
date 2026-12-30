"""Application settings, read from environment variables or backend/.env."""
import os
import secrets
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parents[1]
load_dotenv(BASE_DIR / ".env")
DATA_DIR = BASE_DIR / "data"
VAR_DIR = Path(os.getenv("VAR_DIR", BASE_DIR / "var"))
VAR_DIR.mkdir(parents=True, exist_ok=True)


def _flag(name: str, default: str = "false") -> bool:
    return os.getenv(name, default).strip().lower() in {"1", "true", "yes", "on"}


def _secret() -> str:
    """Use JWT_SECRET when set; otherwise create one per installation."""
    if os.getenv("JWT_SECRET"):
        return os.environ["JWT_SECRET"]
    f = VAR_DIR / "jwt_secret"
    if not f.exists():
        f.write_text(secrets.token_hex(32))
        f.chmod(0o600)
    return f.read_text().strip()


DATABASE_URL = os.getenv("DATABASE_URL") or f"sqlite:///{(VAR_DIR / 'startup_intelligence.db').as_posix()}"
JWT_SECRET = _secret()
JWT_HOURS = int(os.getenv("JWT_HOURS", "72"))
CORS_ORIGINS = [o.strip() for o in os.getenv("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",") if o.strip()]

LLM_ORDER = [p.strip() for p in os.getenv("LLM_ORDER", "openai,gemini,anthropic,groq,ollama,local").split(",") if p.strip()]
LLM_TIMEOUT = float(os.getenv("LLM_TIMEOUT", "60"))
LLM_MAX_TOKENS = int(os.getenv("LLM_MAX_TOKENS", "1200"))
LIVE_DATA_ENABLED = _flag("LIVE_DATA_ENABLED", "true")
LIVE_TIMEOUT = float(os.getenv("LIVE_TIMEOUT", "6"))
LOCAL_LLM_ENABLED = _flag("LOCAL_LLM_ENABLED")
FRONTEND_DIST = BASE_DIR.parent / "frontend" / "dist"
