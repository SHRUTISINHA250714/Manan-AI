"""FastAPI entry point: uvicorn main:app --reload --port 8000 (run from backend/)."""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.routes import router
from config import settings

app = FastAPI(title='MANAN AI', version='1.0.0',
              description='Understand the thinking behind every answer.')
app.add_middleware(CORSMiddleware, allow_origins=list(settings.allowed_origins),
                   allow_methods=['GET', 'POST'], allow_headers=['Content-Type'])
app.include_router(router)
