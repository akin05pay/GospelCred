"""Prévia do portal. Uma única origem HTTPS para sessão, CSRF e passkeys."""

import os
import sys
from pathlib import Path
from flask import Flask, redirect, request

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "aplicativo" / "portal"))
env = os.environ
host = env.get("VERCEL_BRANCH_URL") or env.get("VERCEL_URL")
if not env.get("APP_ORIGIN") and host:
    env["APP_ORIGIN"] = "https://" + host

missing = []
if len(env.get("APP_SECRET", "")) < 32:
    missing.append("APP_SECRET")
if env.get("VERCEL") and not env.get("APP_DATABASE_URL", "").startswith(
    ("postgresql://", "postgresql+psycopg://")
):
    missing.append("APP_DATABASE_URL")


def create_app():
    if missing:
        app = Flask(__name__, static_folder=None)

        @app.before_request
        def setup_required():
            return (
                '<!doctype html><html lang="pt-BR"><meta charset="utf-8">'
                '<meta name="viewport" content="width=device-width,initial-scale=1">'
                "<title>Gospel Cred</title><h1>Gospel Cred</h1>"
                "<p>O login de teste aguarda configuração na Vercel.</p>"
                "<p>Confira em Environment Variables, no ambiente Preview, "
                + " e ".join(missing)
                + ". Depois, faça um novo deploy.</p></html>",
                503,
                {"Cache-Control": "no-store"},
            )
    else:
        from service import app, URL

        @app.before_request
        def canonical_preview():
            if (
                request.method in ("GET", "HEAD")
                and env.get("VERCEL_URL")
                and request.host == env["VERCEL_URL"]
                and URL != "https://" + request.host
            ):
                return redirect(URL + request.full_path.rstrip("?"), 302)

    return app


app = create_app()
