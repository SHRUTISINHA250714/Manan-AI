"""LLM job 1: transcribe the question and each handwritten line. Never corrects or solves.

Bad handwriting is handled in four layers:
  1. the photo is prepared in the browser (rotation, size, contrast) and checked for darkness and blur;
  2. the photo is READ TWICE with two different instructions; a line the two readings disagree on gets a low
     confidence and keeps the other reading as an alternative the student can pick (merge_readings);
  3. every line comes back with its position in the photo (box), so the confirm screen can show the student
     their own handwriting next to what was read;
  4. a line that does not follow, where a common misread would make it follow, is asked about before any
     diagnosis (tutor/misread.py), so a misread is never taught as a misconception.

google-genai calls verified against the installed SDK:
  client.models.generate_content(model=..., contents=[...], config=types.GenerateContentConfig(...))
  types.Part.from_bytes(data=..., mime_type=...)
  GenerateContentConfig(response_mime_type='application/json', response_json_schema=<JSON schema>)
"""
from __future__ import annotations

import logging
import re
from concurrent.futures import ThreadPoolExecutor
from typing import Literal, Optional

from pydantic import BaseModel, Field, ValidationError

from config import gemini_client, settings

log = logging.getLogger('manan.vision')

ALLOWED_MIME = {'image/jpeg', 'image/png', 'image/webp', 'image/heic', 'image/heif'}

RetakeReason = Literal['', 'blurry', 'dark', 'cut_off', 'rotated', 'not_maths', 'too_small', 'several_questions']


class TranscribedLine(BaseModel):
    text: str = Field(max_length=120)
    confidence: float = Field(ge=0, le=1)
    crossed_out: bool = False
    # where the line is in the ATTEMPT photo: [ymin, xmin, ymax, xmax], each 0..1000
    box: Optional[list[int]] = Field(default=None, min_length=4, max_length=4)
    alt: str = Field(default='', max_length=120)          # the other reading, when the two readings differ


class Transcription(BaseModel):
    question: str = Field(default='', max_length=240)
    lines: list[TranscribedLine] = Field(default_factory=list, max_length=20)
    needs_retake: bool = False
    retake_reason: RetakeReason = ''


class VisionUnavailable(Exception):
    pass


_COMMON = """- Write the question as written, including its words (e.g. "Find the 10th term of the AP 3, 7, 11, ...",
  "The product of two consecutive positive odd integers is 143. Find the integers.").
- Write each line of the attempt as plain ASCII maths, e.g. 2(x+3)=14, x^2-5x+6=0, a10 = 3 + 9*4,
  d = sqrt((5-2)^2 + (7-3)^2), M = (3, 5), 2 sin 30 + tan 60 cos 30. Use sqrt( ) for a root sign,
  ^2 for a square, and * for multiplication (x is only ever the variable). Leave out the degree sign and the
  word "deg". Plain text only, never LaTeX. Keep labels such as a10, S20, d, D, AB, CI, A as written.
  A line of words ("Let the breadth be x") is written as the words.
- Keep every sign, digit and bracket EXACTLY as written, even if it is mathematically wrong.
- Do NOT correct, solve, complete or comment on anything.
- Set crossed_out true for text that is struck through.
- confidence is your certainty from 0 to 1 for each line. Use a LOW value when any character is hard to read.
- box is the line's position in the second image as [ymin, xmin, ymax, xmax], each from 0 to 1000.
- If either image is unusable, set needs_retake true and retake_reason to one of: blurry, dark, cut_off,
  rotated, not_maths, too_small, several_questions.
Return JSON matching the schema."""

TRANSCRIBE_PROMPT = """You transcribe handwritten Class 10 maths (linear and quadratic equations, word problems,
arithmetic progressions, coordinate geometry, trigonometry, interest). The first image is the question, the
second image is the student's attempt.
""" + _COMMON

# The second reading looks at the same photo differently: character by character, so the two readings fail in
# different ways and a disagreement points at the hard-to-read characters.
SECOND_PROMPT = """Read a student's handwritten maths CHARACTER BY CHARACTER. The first image is the question,
the second image is the attempt. For every digit, look closely at the shapes that are easy to confuse:
1 and 7, 4 and 9, 5 and 6, 3 and 8, 0 and 6, + and -, - and =, x and ×. Write what is on the page, not what
would make sense.
""" + _COMMON


def _norm(t: str) -> str:
    return re.sub(r'\s+', '', t.lower().replace('×', '*').replace('−', '-').replace('·', '*'))


def merge_readings(a: Transcription, b: Optional[Transcription]) -> Transcription:
    """Combine two independent readings of the same photos. Pure function (tested without the API).
    Lines are compared in order. Where they differ, the line's confidence drops and the other reading is kept
    as `alt`, so the confirm screen can ask the student which one they wrote."""
    if b is None or b.needs_retake:
        return a
    if a.needs_retake:
        return a
    out = a.model_copy(deep=True)
    for i, line in enumerate(out.lines):
        if i >= len(b.lines):
            line.confidence = min(line.confidence, 0.7)          # the second reading did not see this line
            continue
        other = b.lines[i]
        if line.box is None and other.box is not None:
            line.box = other.box
        if _norm(line.text) != _norm(other.text):
            line.alt = other.text
            line.confidence = min(line.confidence, other.confidence, 0.6)
    if len(b.lines) > len(a.lines):                                  # the first reading missed a line
        for line in out.lines:
            line.confidence = min(line.confidence, 0.8)
    if a.question and b.question and _norm(a.question) != _norm(b.question) and len(b.question) > len(a.question):
        out.question = b.question                                    # keep the fuller question text
    return out


def _call(client, prompt: str, question_img: bytes, question_mime: str, attempt_img: bytes, attempt_mime: str) -> Transcription:
    from google.genai import types
    resp = client.models.generate_content(
        model=settings.gemini_model,
        contents=[
            types.Part.from_bytes(data=question_img, mime_type=question_mime),
            types.Part.from_bytes(data=attempt_img, mime_type=attempt_mime),
            prompt,
        ],
        config=types.GenerateContentConfig(
            response_mime_type='application/json',
            response_json_schema=Transcription.model_json_schema(),
            temperature=0,
        ),
    )
    return Transcription.model_validate_json(resp.text)


def transcribe(question_img: bytes, question_mime: str, attempt_img: bytes, attempt_mime: str) -> Transcription:
    client = gemini_client()
    if client is None:
        raise VisionUnavailable('Set GEMINI_API_KEY and GEMINI_MODEL to transcribe photos, or use a demo student.')
    args = (question_img, question_mime, attempt_img, attempt_mime)
    with ThreadPoolExecutor(max_workers=2) as pool:
        first = pool.submit(_call, client, TRANSCRIBE_PROMPT, *args)
        second = pool.submit(_call, client, SECOND_PROMPT, *args) if settings.vision_double_read else None
        results, errors = [], []
        for fut in (first, second):
            if fut is None:
                continue
            try:
                results.append(fut.result())
            except Exception as e:                                   # either reading alone is enough
                errors.append(e)
                log.warning('a reading failed: %s', e)
        if not results:
            if all(isinstance(e, ValidationError) for e in errors):
                return Transcription(needs_retake=True, retake_reason='blurry')
            raise VisionUnavailable('The photo could not be read right now. Please try again.') from errors[0]
        a, b = results[0], (results[1] if len(results) > 1 else None)
    return merge_readings(a, b)
