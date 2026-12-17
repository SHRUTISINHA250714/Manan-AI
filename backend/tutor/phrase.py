"""LLM jobs 2 and 3 (classify reply, phrase move) plus the teach-back rubric.

The LLM is NEVER the authority on correctness. It only:
  - classifies the intent of a reply (answer / rule_restatement / idk / off_topic),
  - rewords a structured move in a warm tone,
  - fills two teach-back booleans that are logged as supporting evidence only.
Every call has strict JSON output validated by Pydantic and a deterministic fallback.
DEMO_MODE=true forces the fallbacks so the demo video is reproducible.
"""
from __future__ import annotations

import json
import logging
import re
import time
from typing import Literal, Optional

from pydantic import BaseModel, Field, ValidationError

from config import gemini_client, settings
from models import Move, Session
from tutor import checks
from tutor.guard import leaks
from tutor.moves import template

log = logging.getLogger('manan.phrase')

Intent = Literal['answer', 'rule_restatement', 'idk', 'off_topic']


class ReplyClass(BaseModel):
    intent: Intent
    expression: str = Field(default='', max_length=120)


class PhrasedMessage(BaseModel):
    message: str = Field(max_length=500)


class Rubric(BaseModel):
    mentions_every_term: bool
    gives_a_reason: bool


def _llm_json(prompt: str, schema: type[BaseModel]) -> Optional[BaseModel]:
    """One structured call. Returns None on ANY failure (no key, network, invalid JSON)."""
    client = gemini_client()
    if client is None:
        return None
    for attempt in range(2):                                     # one retry, only when the model is overloaded
        try:
            from google.genai import types
            resp = client.models.generate_content(
                model=settings.gemini_model,
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type='application/json',
                    response_json_schema=schema.model_json_schema(),
                    temperature=0.3,
                ),
            )
            return schema.model_validate_json(resp.text)
        except (ValidationError, ValueError, TypeError) as e:
            log.warning('LLM output failed validation: %s', e)
            return None
        except Exception as e:                                   # network, quota, SDK errors
            log.warning('LLM call failed: %s', e)
            if attempt == 0 and re.search(r'\b(503|504)\b|UNAVAILABLE|DEADLINE', str(e)):
                time.sleep(1.5)
                continue
            return None
    return None


def use_llm() -> bool:
    return (not settings.demo_mode) and settings.llm_configured


# ------------------------------------------------------------ job 3: phrase
PHRASE_PROMPT = """You are a warm maths tutor for a Class 10 student (India, NCERT).
Rewrite the tutor move below as ONE short message (at most 3 sentences).
Rules:
- Ask exactly one question, and end the message with it.
- Use only the facts in the move. Do not solve anything, do not state any answer or
  any corrected line of the student's work, and do not add new maths.
- Never say the student is wrong or careless; say "check this step" instead.
- Tone: {tone}.
Move (JSON): {move}
Last turns: {recent}
Return JSON: {{"message": "..."}}"""


def _valid_message(msg: str, move: Move, s: Session) -> bool:
    q = msg.count('?')
    if move.type == 'handoff':
        return q == 0 and 'not found a way' in msg.lower()
    return q == 1 and not leaks(msg, s)


def phrase(move: Move, s: Session) -> str:
    """Template in DEMO_MODE / no key. Otherwise LLM, regenerate once, then template.
    The template itself is always checked by the guard too (tests assert templates never leak)."""
    fallback = template(move, s)
    if not use_llm() or move.type == 'handoff':
        return fallback
    tone = 'very gentle and encouraging' if s.struggle >= 2 else 'warm and brief'
    recent = [{'from': e['actor'], 'text': e['text'][:200]} for e in s.log[-3:]]
    prompt = PHRASE_PROMPT.format(tone=tone, move=json.dumps({'type': move.type, **move.payload})[:1500],
                                  recent=json.dumps(recent))
    for _ in range(2):                                           # first try + one regeneration
        out = _llm_json(prompt, PhrasedMessage)
        if out and _valid_message(out.message, move, s):
            return out.message
    return fallback


# ---------------------------------------------------------- job 2: classify
IDK = re.compile(r"^\s*(idk|i\s*don'?t\s*know|dont\s*know|dunno|no\s*idea|not\s*sure|pass|skip|\?+)?\s*[.!]*\s*$", re.I)
REASON_WORDS = re.compile(r'\b(because|since|multipl\w*|times|rule|bracket|each|both|every|means|sign)\b', re.I)


def classify_rule_based(text: str) -> ReplyClass:
    if IDK.match(text or ''):
        return ReplyClass(intent='idk')
    line = checks.extract_line(text)
    if line is not None:
        return ReplyClass(intent='answer', expression=text.strip()[:120])
    if REASON_WORDS.search(text):
        return ReplyClass(intent='rule_restatement')
    if re.search(r'\d|√|sqrt', text):            # points '(3, 5)', roots '2, 3', '√3/2': graded by the domain
        return ReplyClass(intent='answer', expression=text.strip()[:120])
    return ReplyClass(intent='off_topic')


CLASSIFY_PROMPT = """Classify a Class 10 student's reply to a maths tutor. Do NOT judge correctness.
Tutor asked: {ask}
Student replied: {reply}
intent is one of: answer (contains a number or expression attempting the task),
rule_restatement (describes a rule in words without an answer), idk (does not know / blank),
off_topic. expression: copy the maths from the reply exactly, or "".
Return JSON: {{"intent": "...", "expression": "..."}}"""


def classify_reply(ask: str, text: str) -> ReplyClass:
    base = classify_rule_based(text)
    if base.intent in ('idk', 'answer') or not use_llm():
        return base                                   # deterministic cases never need the LLM
    out = _llm_json(CLASSIFY_PROMPT.format(ask=ask[:300], reply=text[:500]), ReplyClass)
    return out or base


# -------------------------------------------------------- teach-back rubric
RUBRIC_PROMPT = """A Class 10 student explained why {statement}.
Explanation: {explanation}
mentions_every_term: true if the explanation refers to every term inside the bracket or equation.
gives_a_reason: true if it gives a reason (not only the result).
Return JSON: {{"mentions_every_term": true/false, "gives_a_reason": true/false}}"""


def rubric_rule_based(statement_expr: str, explanation: str) -> Rubric:
    tokens = set(re.findall(r'\d+|x', statement_expr))
    said = set(re.findall(r'\d+|x', explanation.lower()))
    return Rubric(mentions_every_term=tokens <= said,
                  gives_a_reason=bool(REASON_WORDS.search(explanation)))


def rubric(statement: str, statement_expr: str, explanation: str) -> Rubric:
    """Supporting evidence only: never changes the mastered status."""
    if use_llm():
        out = _llm_json(RUBRIC_PROMPT.format(statement=statement, explanation=explanation[:500]), Rubric)
        if out:
            return out
    return rubric_rule_based(statement_expr, explanation)
