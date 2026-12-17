"""Session store. No database by design.

Two modes, chosen by the SESSION_SECRET environment variable:
  * unset (local development): sessions live in memory in this process.
  * set (serverless, e.g. Vercel): every response carries the whole session, compressed and
    ENCRYPTED (Fernet: AES-128 + HMAC) in the X-Manan-State header; the browser sends it back
    with the next request. The browser cannot read or alter it, so server-only fields (answers,
    the twin, predictions) stay secret. Tokens expire after TOKEN_TTL_S. Memory is still used
    as a cache, but a token in the request always wins (it is the newest state).
"""
from __future__ import annotations

import base64
import contextvars
import hashlib
import json
import threading
import time
import uuid
import zlib
from typing import Optional

from config import settings
from models import Session

lock = threading.RLock()            # routes hold this while mutating a session
_sessions: dict[str, Session] = {}

HEADER = 'X-Manan-State'
TOKEN_TTL_S = 6 * 3600
# Per request: {'in': token sent by the browser, 'out': token to send back}. A dict (shared by
# reference) so that changes made in the endpoint's worker thread reach the middleware.
_request: contextvars.ContextVar[Optional[dict]] = contextvars.ContextVar('manan_state', default=None)


def _fernet():
    if not settings.session_secret:
        return None
    from cryptography.fernet import Fernet
    key = base64.urlsafe_b64encode(hashlib.sha256(settings.session_secret.encode()).digest())
    return Fernet(key)


def encode(s: Session) -> str:
    raw = zlib.compress(s.model_dump_json().encode(), 9)
    return _fernet().encrypt(raw).decode()


def decode(token: str) -> Optional[Session]:
    f = _fernet()
    if f is None or not token:
        return None
    try:
        from cryptography.fernet import InvalidToken
        try:
            raw = f.decrypt(token.encode(), ttl=TOKEN_TTL_S)
        except InvalidToken:
            return None
        return Session.model_validate_json(zlib.decompress(raw))
    except Exception:                       # malformed token: treat as no session
        return None


def begin_request(token: Optional[str]) -> dict:
    ctx = {'in': token, 'out': None}
    _request.set(ctx)
    return ctx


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
        ctx = _request.get()
        if ctx is not None and settings.session_secret:
            ctx['out'] = encode(s)
        dump()
        return s


def get(session_id: str) -> Optional[Session]:
    with lock:
        ctx = _request.get()
        if ctx is not None and ctx.get('in'):
            s = decode(ctx['in'])
            if s is not None and s.id == session_id:
                _sessions[s.id] = s
                return s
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
