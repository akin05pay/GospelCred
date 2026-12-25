"""Entrypoint exclusivo do portal de testes na Vercel."""
from pathlib import Path
import os
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "aplicativo" / "portal"))
if not os.environ.get("APP_ORIGIN"):
    os.environ["APP_ORIGIN"] = "https://" + os.environ["VERCEL_URL"]
if os.environ.get("VERCEL") and not os.getenv("APP_DATABASE_URL","").startswith(("postgresql://","postgresql+psycopg://")):
    raise RuntimeError("Configure APP_DATABASE_URL com um PostgreSQL dedicado a testes.")
from service import app
