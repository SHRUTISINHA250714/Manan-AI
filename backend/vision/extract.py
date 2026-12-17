"""LLM job 1: transcribe the question and each handwritten line. Never corrects or solves.

google-genai calls verified against the installed SDK:
  client.models.generate_content(model=..., contents=[...], config=types.GenerateContentConfig(...))
  types.Part.from_bytes(data=..., mime_type=...)
  GenerateContentConfig(response_mime_type='application/json', response_json_schema=<JSON schema>)
"""
from __future__ import annotations

import logging

from pydantic import BaseModel, Field, ValidationError

from config import gemini_client, settings

log = logging.getLogger('manan.vision')

ALLOWED_MIME = {'image/jpeg', 'image/png', 'image/webp', 'image/heic', 'image/heif'}


class TranscribedLine(BaseModel):
    text: str = Field(max_length=120)
    confidence: float = Field(ge=0, le=1)
    crossed_out: bool = False


class Transcription(BaseModel):
    question: str = Field(default='', max_length=120)
    lines: list[TranscribedLine] = Field(default_factory=list, max_length=20)
    needs_retake: bool = False


class VisionUnavailable(Exception):
    pass


TRANSCRIBE_PROMPT = """You transcribe handwritten Class 10 maths (linear or quadratic equations, arithmetic
progressions, coordinate geometry, trigonometry). The first image is the question, the second image is
the student's attempt.
- Write the question as written, including its words (e.g. "Find the 10th term of the AP 3, 7, 11, ...").
- Write each line of the attempt as plain ASCII maths, e.g. 2(x+3)=14, x^2-5x+6=0, a10 = 3 + 9*4,
  d = sqrt((5-2)^2 + (7-3)^2), M = (3, 5), 2 sin 30 + tan 60 cos 30. Use sqrt( ) for a root sign,
  ^2 for a square, and * for multiplication (x is only ever the variable). Leave out the degree sign and the
  word "deg". Plain text only, never LaTeX. Keep labels such as a10, S20, d, D, AB as written.
- Keep every sign and bracket EXACTLY as written, even if it is mathematically wrong.
- Do NOT correct, solve, complete or comment on anything.
- Set crossed_out true for text that is struck through.
- confidence is your certainty from 0 to 1 for each line.
- If either image is blurry, rotated, cut off or unreadable, set needs_retake true.
Return JSON matching the schema."""


def transcribe(question_img: bytes, question_mime: str, attempt_img: bytes, attempt_mime: str) -> Transcription:
    client = gemini_client()
    if client is None:
        raise VisionUnavailable('Set GEMINI_API_KEY and GEMINI_MODEL to transcribe photos, or use a demo student.')
    from google.genai import types
    try:
        resp = client.models.generate_content(
            model=settings.gemini_model,
            contents=[
                types.Part.from_bytes(data=question_img, mime_type=question_mime),
                types.Part.from_bytes(data=attempt_img, mime_type=attempt_mime),
                TRANSCRIBE_PROMPT,
            ],
            config=types.GenerateContentConfig(
                response_mime_type='application/json',
                response_json_schema=Transcription.model_json_schema(),
                temperature=0,
            ),
        )
        return Transcription.model_validate_json(resp.text)
    except ValidationError as e:
        log.warning('transcription failed validation: %s', e)
        return Transcription(needs_retake=True)
    except Exception as e:
        log.warning('transcription call failed: %s', e)
        raise VisionUnavailable('The photo could not be read right now. Please try again.') from e
