"""Quick check that the Gemini key and a model answer a structured-JSON call. Run from manan-ai/backend."""
import sys
import time

from google import genai
from google.genai import types
from pydantic import BaseModel


class M(BaseModel):
    message: str


key = [l.split('=', 1)[1].strip() for l in open('.env') if l.startswith('GEMINI_API_KEY=')][0]
c = genai.Client(api_key=key, http_options=types.HttpOptions(timeout=25000))
for m in sys.argv[1:]:
    t = time.time()
    try:
        r = c.models.generate_content(
            model=m,
            contents='Reword warmly as one question for a student: "Work out 3(x + 2) when x = 1." Return JSON {"message": ...}',
            config=types.GenerateContentConfig(response_mime_type='application/json',
                                               response_json_schema=M.model_json_schema(), temperature=0.3))
        print(m, round(time.time() - t, 1), 's |', M.model_validate_json(r.text).message, flush=True)
    except Exception as e:
        print(m, round(time.time() - t, 1), 's | ERROR', type(e).__name__, str(e)[:300], flush=True)
