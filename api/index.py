"""Somente o portal de homologação. A demonstração permanece na branch preview-login."""

import os
import sys
from pathlib import Path
from flask import Flask, redirect, request

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "aplicativo" / "portal"))


def create_app():
    env = os.environ
    host = env.get("VERCEL_BRANCH_URL") or env.get("VERCEL_URL")
    if not env.get("APP_ORIGIN") and host:
        env["APP_ORIGIN"] = "https://" + host
    origin = env.get("APP_ORIGIN", "").rstrip("/")
    if (
        env.get("APP_ENV") != "staging"
        or env.get("VERCEL_ENV") == "production"
        or not origin.startswith("https://")
        or not env.get("APP_DATABASE_URL", "").startswith(
            ("postgresql://", "postgresql+psycopg://")
        )
    ):
        closed = Flask(__name__, static_folder=None)

        @closed.before_request
        def unavailable():
            if request.path == "/api/health":
                return {"ok": True}
            if request.path.startswith("/api/"):
                return {"ok": False}, 503
            return (
                '<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
                "<h1>Gospel Cred</h1><p>Homologação ainda indisponível. Nenhum dado foi enviado.</p>",
                503,
                {"Cache-Control": "no-store"},
            )

        return closed
    from integrated import create

    portal = create()

    @portal.before_request
    def canonical():
        if (
            request.method == "GET"
            and request.host == env.get("VERCEL_URL")
            and "https://" + request.host != origin
        ):
            return redirect(origin + request.full_path.rstrip("?"), 302)

    return portal


app = create_app()
