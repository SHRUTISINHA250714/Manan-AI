"""FastAPI entry point: uvicorn main:app --reload --port 8000 (run from backend/)."""
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

import store
from config import settings
from web.routes import router

app = FastAPI(title='MANAN AI', version='1.0.0',
              description='Understand the thinking behind every answer.')


@app.middleware('http')
async def session_token(request: Request, call_next):
    """Stateless mode (SESSION_SECRET set): read the encrypted session from the request header,
    and send the updated one back. A no-op when SESSION_SECRET is not set."""
    ctx = store.begin_request(request.headers.get(store.HEADER))
    response = await call_next(request)
    if ctx['out']:
        response.headers[store.HEADER] = ctx['out']
    return response


app.add_middleware(CORSMiddleware, allow_origins=list(settings.allowed_origins),
                   allow_methods=['GET', 'POST'], allow_headers=['Content-Type', store.HEADER],
                   expose_headers=[store.HEADER])
app.include_router(router)
