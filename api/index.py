"""Vercel serverless entrypoint (Mangum wraps the ASGI app)."""

import sys
from pathlib import Path

_root = Path(__file__).resolve().parent.parent
if str(_root) not in sys.path:
    sys.path.insert(0, str(_root))

from mangum import Mangum

from app.main import app

handler = Mangum(app, lifespan="off")
