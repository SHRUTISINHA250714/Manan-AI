"""Vercel serverless entry point. The FastAPI app lives in backend/; this file only exposes it.
Every /api/* request is rewritten here (see vercel.json). Sessions are stateless on Vercel:
set SESSION_SECRET so they travel encrypted in the X-Manan-State header (see backend/store.py)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'backend'))

from main import app  # noqa: E402,F401
