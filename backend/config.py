"""Environment configuration. Read once at import; tests may monkeypatch `settings`."""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


def _load_dotenv() -> None:
    """Minimal .env loader (no extra dependency). Real environment variables win."""
    for p in (Path(__file__).parent / '.env', Path(__file__).parent.parent / '.env'):
        if p.exists():
            for raw in p.read_text().splitlines():
                line = raw.strip()
                if line and not line.startswith('#') and '=' in line:
                    k, v = line.split('=', 1)
                    os.environ.setdefault(k.strip(), v.strip())


_load_dotenv()


@dataclass
class Settings:
    gemini_api_key: str = os.getenv('GEMINI_API_KEY', '')
    gemini_model: str = os.getenv('GEMINI_MODEL', '')         # set from current Gemini docs; never hard-code
    demo_mode: bool = os.getenv('DEMO_MODE', 'true').lower() == 'true'
    session_dump: str = os.getenv('SESSION_DUMP', '')        # optional path for a JSON dump of sessions
    ai_hypotheses: bool = os.getenv('AI_HYPOTHESES', 'true').lower() == 'true'   # LLM proposes, SymPy checks
    vision_double_read: bool = os.getenv('VISION_DOUBLE_READ', 'true').lower() == 'true'   # read each photo twice
    session_secret: str = os.getenv('SESSION_SECRET', '')    # set on serverless hosts: encrypted session tokens
    allowed_origins: tuple = tuple(os.getenv('ALLOWED_ORIGINS', 'http://localhost:5173').split(','))
    max_upload_bytes: int = 8 * 1024 * 1024
    max_sessions: int = 500
    llm_timeout_s: float = 20.0

    @property
    def llm_configured(self) -> bool:
        return bool(self.gemini_api_key and self.gemini_model)


settings = Settings()

_client = None


def gemini_client():
    """Lazily build the google-genai client. Returns None when no key/model is configured."""
    global _client
    if not settings.llm_configured:
        return None
    if _client is None:
        from google import genai            # package: google-genai
        from google.genai import types
        _client = genai.Client(api_key=settings.gemini_api_key,
                               http_options=types.HttpOptions(timeout=int(settings.llm_timeout_s * 1000)))
    return _client
