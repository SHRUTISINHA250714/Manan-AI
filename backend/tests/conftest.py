import os
import sys
from pathlib import Path

os.environ['DEMO_MODE'] = 'true'            # deterministic templates, fixed demo twins
os.environ['GEMINI_API_KEY'] = ''           # tests never call the network
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pytest  # noqa: E402

import store  # noqa: E402
from config import settings  # noqa: E402


@pytest.fixture(autouse=True)
def _clean(monkeypatch):
    monkeypatch.setattr(settings, 'demo_mode', True)
    monkeypatch.setattr(settings, 'gemini_api_key', '')
    store.clear()
    yield
