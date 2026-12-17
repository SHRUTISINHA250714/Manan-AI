"""Before diagnosing a line that came from a PHOTO, make sure it was read right.

A misread digit (a 7 read as a 1) looks exactly like a student's mistake. Teaching a misconception the
student does not have is the worst thing this tutor can do, so before the first diagnosis of a photo line:
  * if the reader was not confident about the line, or
  * if changing ONE easily-confused character (1/7, 4/9, 5/6, 3/8, 0/6, 0/8, 2/7, +/-, -/=, x/*) would make
    the line follow from the one before,
the tutor asks "Is line N exactly ...?". It never says which character or what the fix would be, so the
question gives nothing away. Typed lines, demo lines and lines the student edited are trusted (confidence 1).
"""
from __future__ import annotations

import re

from models import Move, Session, Step

CONFUSABLE = [('1', '7'), ('4', '9'), ('5', '6'), ('3', '8'), ('0', '6'), ('0', '8'), ('2', '7'),
              ('+', '-'), ('-', '='), ('x', '*')]
LOW_CONFIDENCE = 0.85
MAX_VARIANTS = 80
YES = re.compile(r"^\s*(y|yes|yeah|yep|yup|haan|ha|correct|right|ok|okay|it is|that'?s right|exactly|same)\b[\s.!]*$", re.I)
NO = re.compile(r'^\s*(no|nope|nahi|not exactly|wrong|it is not)\b[\s.!]*$', re.I)


def variants(text: str) -> list[str]:
    out: list[str] = []
    for i, ch in enumerate(text):
        for a, b in CONFUSABLE:
            for src, dst in ((a, b), (b, a)):
                if ch == src:
                    out.append(text[:i] + dst + text[i + 1:])
                    if len(out) >= MAX_VARIANTS:
                        return out
    return out


def _line_ok(s: Session, texts: list[str], i: int, candidate: str) -> bool:
    try:
        if s.domain == 'linear':
            from verify.steps import verify
            t2 = texts[:i] + [candidate] + texts[i + 1:]
            return verify(t2, s.question).statuses[i] == 'correct'
        from domains import get
        from domains.base import Problem
        from domains.engine import check_line
        return check_line(get(s.domain), candidate, Problem.from_dict(s.problem)).status == 'ok'
    except Exception:                                        # an unparseable variant is simply not a fix
        return False


def should_ask(s: Session, texts: list[str], fe) -> bool:
    if s.misread_checked or fe is None or fe >= len(s.steps):
        return False
    conf = s.steps[fe].confidence
    if conf >= 1.0:
        return False
    if conf < LOW_CONFIDENCE:
        return True
    return any(_line_ok(s, texts, fe, v) for v in variants(texts[fe]))


def ask(s: Session, texts: list[str], fe: int) -> str:
    from tutor import policy as P
    s.phase = 'reread'
    s.first_error = fe
    st = s.steps[fe]
    mv = Move(type='misread', payload={'line': fe, 'text': texts[fe], 'alt': st.alt,
                                       'ask': f'Is line {fe + 1} exactly "{texts[fe]}"?'})
    return P._send(s, mv)


def handle(s: Session, text: str):
    """The student's answer to 'is line N exactly ...?'. Returns an Update."""
    from tutor import policy as P
    mv = s.pending_move
    i = mv.payload['line']
    texts = [st.text for st in s.steps]
    t = text.strip()
    P._log(s, 'student', t)
    if NO.match(t):
        return P.update(s, P._say(s, f'Please type line {i + 1} exactly as you wrote it.'))
    s.misread_checked = True
    if YES.match(t) or P.classify_reply(mv.payload.get('ask', ''), t).intent == 'idk' or \
            re.sub(r'\s+', '', t) == re.sub(r'\s+', '', texts[i]):
        s.misread_ok = True
        return P.update(s, _diagnose(s, texts, i, 'Thanks for checking.'))
    # the student typed the line as they wrote it: replace it and check the whole attempt again
    s.steps[i] = Step(idx=i, text=t[:120], latex=P._latex(t[:120]), confidence=1.0, box=s.steps[i].box)
    s.phase = 'confirm'
    return P.confirm(s, [st.text for st in s.steps])


def _diagnose(s: Session, texts: list[str], fe: int, prefix: str) -> str:
    from tutor import policy as P
    if s.domain == 'linear':
        msg = P.diagnose_at(s, texts, fe)
    else:
        from domains import engine
        from domains.engine import verify_lines
        dom, p = engine._dom(s)
        msg = engine.diagnose_at(s, verify_lines(dom, texts, p).checks[fe], fe)
    return f'{prefix} {msg}'
