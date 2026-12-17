"""In-memory session store with an optional JSON dump. No database by design."""
from __future__ import annotations

import json
import threading
import time
import uuid
from typing import Optional

from config import settings
from models import Session

lock = threading.RLock()            # routes hold this while mutating a session
_sessions: dict[str, Session] = {}


def new_id() -> str:
    return uuid.uuid4().hex[:16]


def put(s: Session) -> Session:
    with lock:
        if not s.created:
            s.created = time.time()
        if s.id not in _sessions and len(_sessions) >= settings.max_sessions:
            oldest = min(_sessions.values(), key=lambda x: x.created)
            del _sessions[oldest.id]
        _sessions[s.id] = s
        dump()
        return s


def get(session_id: str) -> Optional[Session]:
    with lock:
        return _sessions.get(session_id)


def dump() -> None:
    """Write all sessions to SESSION_DUMP if set (debugging / evaluation only). Contains no personal data:
    sessions hold only maths lines and replies, never names or images."""
    if not settings.session_dump:
        return
    with open(settings.session_dump, 'w') as f:
        json.dump({k: v.model_dump(mode='json') for k, v in _sessions.items()}, f, indent=1)


def clear() -> None:
    with lock:
        _sessions.clear()
