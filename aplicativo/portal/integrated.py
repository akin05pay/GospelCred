"""Portal de homologação. Não importa o simulador ou o livro de teste."""

import base64
import hashlib
import json
import os
import re
import time
from pathlib import Path
from uuid import UUID

from flask import Flask, abort, g, jsonify, render_template, request
from foundation import (
    Audit,
    Case,
    Membership,
    Notice,
    Profile,
    Quota,
    SessionRecord,
    now,
    uid,
)
from providers import (
    DELIVERY,
    Communications,
    Didit,
    Invalid,
    Supabase,
    Unavailable,
    allowed,
    next_delivery,
    next_identity,
    phone,
)
from sqlalchemy import create_engine, func, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from werkzeug.exceptions import HTTPException

env = os.environ
COOKIE = "__Host-gc-access"
# CA pública do Supabase: o pooler apresenta certificado assinado por ela,
# que não consta da store do sistema. Mantém sslmode=verify-full.
SUPABASE_CA_CERT = Path(__file__).with_name("prod-ca-2021.crt")


def digest(s):
    return hashlib.sha256(s.encode()).hexdigest()


def check(ok, status=400):
    if not ok:
        abort(status)


def body():
    data = request.get_json()
    check(isinstance(data, dict))
    return data


def lock():
    if g.db.bind.dialect.name == "postgresql":
        g.db.execute(text("SELECT pg_advisory_xact_lock(73251004)"))


def quota(key, limit, seconds):
    lock()
    k = digest(key + ":" + str(now() // seconds))
    row = g.db.get(Quota, k)
    if not row:
        row = Quota(id=k, count=0)
        g.db.add(row)
    check(row.count < limit, 429)
    row.count += 1
    g.db.commit()


def audit(event, source="portal", dedup=None, org=None, subject=None, **detail):
    a = Audit(
        id=uid(),
        subject=subject or getattr(g, "user_id", None),
        org=org,
        event=event,
        source=source,
        correlation=g.trace,
        dedup=dedup,
        detail=detail,
    )
    g.db.add(a)
    g.db.flush()
    return a


def notify(p, event, template):
    for ch in ("internal", "sms", "whatsapp"):
        if ch == "internal" or (p.phone and getattr(p, ch)):
            g.db.add(
                Notice(
                    subject=p.id,
                    event=event.id,
                    channel=ch,
                    template=template,
                    status="DELIVERED" if ch == "internal" else "QUEUED",
                    delivered=now() if ch == "internal" else None,
                )
            )


def claims(token):
    # Only called after this exact token has been validated by the configured Auth server.
    try:
        part = token.split(".")[1]
        data = json.loads(base64.urlsafe_b64decode(part + "=" * (-len(part) % 4)))
        check(int(data["exp"]) > now(), 401)
        return (
            str(UUID(data["session_id"])),
            data.get("aal"),
            int(data["exp"]),
            str(UUID(data["sub"])),
        )
    except (IndexError, KeyError, ValueError, TypeError, AttributeError):
        abort(401)


def permission(name, org):
    check(g.aal == "aal2", 403)
    check(
        g.db.scalar(
            select(Membership.id).filter_by(subject=g.user_id, org=org, permission=name)
        ),
        403,
    )


def active(kind, org):
    return g.db.scalar(
        select(Case)
        .filter_by(subject=g.user_id, kind=kind, org=org)
        .order_by(Case.created.desc(), Case.id.desc())
        .limit(1)
    )


def view(case):
    return (
        dict(
            id=case.id,
            status=case.state,
            review=case.review,
            kind=case.kind,
            created=case.created,
        )
        if case
        else dict(status="NOT_STARTED")
    )


def settings():
    return {
        "Supabase": ["SUPABASE_URL", "SUPABASE_PUBLISHABLE_KEY", "APP_DATABASE_URL"],
        "Twilio Verify": ["STAGING_PHONES"],
        "Twilio Messaging": [
            "TWILIO_ACCOUNT_SID",
            "TWILIO_API_KEY_SID",
            "TWILIO_API_KEY_SECRET",
            "TWILIO_MESSAGING_SERVICE_SID",
            "TWILIO_AUTH_TOKEN",
        ],
        "WhatsApp": ["TWILIO_WHATSAPP_IDENTITY_SID"],
        "Didit KYC": [
            "DIDIT_API_KEY",
            "DIDIT_WEBHOOK_SECRET",
            "DIDIT_KYC_WORKFLOW_ID",
            "DIDIT_HOST",
        ],
        "Didit KYB": [
            "DIDIT_API_KEY",
            "DIDIT_WEBHOOK_SECRET",
            "DIDIT_KYB_WORKFLOW_ID",
            "DIDIT_HOST",
        ],
        "Vercel": ["VERCEL_URL"],
        "Financeiro": [],
    }


def create(engine=None, auth=None, didit=None, twilio=None):
    origin = env.get("APP_ORIGIN", "").rstrip("/")
    if not engine:
        if (
            env.get("APP_ENV") != "staging"
            or env.get("VERCEL_ENV") == "production"
            or not re.fullmatch(r"https://[a-zA-Z0-9.-]+", origin)
        ):
            raise Unavailable()
        url = env.get("APP_DATABASE_URL", "").replace(
            "postgresql://", "postgresql+psycopg://", 1
        )
        if not url.startswith("postgresql+psycopg://"):
            raise Unavailable()
        engine = create_engine(
            url,
            hide_parameters=True,
            pool_size=1,
            max_overflow=2,
            connect_args={
                "prepare_threshold": None,
                "sslmode": "verify-full",
                "sslrootcert": env.get("PGSSLROOTCERT")
                or (str(SUPABASE_CA_CERT) if SUPABASE_CA_CERT.exists() else "system"),
                "connect_timeout": 5,
            },
        )
    auth = auth or Supabase()
    didit = didit or Didit()
    twilio = twilio or Communications()
    app = Flask(
        __name__,
        static_folder=str(Path(__file__).resolve().parents[1] / "dist"),
        static_url_path="/assets",
    )
    app.config["MAX_CONTENT_LENGTH"] = 262144

    @app.cli.command("dispatch-one")
    def job():
        with Session(engine, expire_on_commit=False) as db:
            dispatch(db, twilio, origin)

    @app.errorhandler(Exception)
    def error(e):
        if hasattr(g, "db"):
            g.db.rollback()
        code = (
            e.code
            if isinstance(e, HTTPException)
            else 400
            if isinstance(e, Invalid)
            else 409
            if isinstance(e, IntegrityError)
            else 503
        )
        if code == 503:
            # Só a classe/SQLSTATE: a mensagem pode conter host e usuário.
            cause = getattr(e, "orig", e)
            print(
                json.dumps(
                    dict(
                        event="app.unavailable",
                        trace=getattr(g, "trace", None),
                        route=request.endpoint,
                        error=type(cause).__name__,
                        sqlstate=getattr(cause, "sqlstate", None),
                    )
                )
            )
        if getattr(request, "endpoint", None) in ("tw_hook", "didit_hook") and code in (
            400,
            403,
            415,
        ):
            print(
                json.dumps(
                    dict(
                        event="security.invalid_webhook",
                        trace=g.trace,
                        route=request.endpoint,
                    )
                )
            )
        return jsonify(
            erro={
                401: "Entre novamente.",
                403: "Acesso indisponível.",
                429: "Aguarde antes de tentar novamente.",
                409: "Solicitação em andamento ou já registrada.",
                503: "Serviço indisponível. Tente mais tarde.",
            }.get(code, "Confira os dados ou o código informado.")
        ), code

    @app.before_request
    def start():
        g.start = time.monotonic()
        g.trace = uid()
        g.db = Session(engine, expire_on_commit=False)
        if request.endpoint == "static":
            check(
                request.view_args.get("filename")
                in {
                    "style.css",
                    "portal.css",
                    "onboarding.css",
                    "onboarding.js",
                    "icon.svg",
                    "oracao.webp",
                },
                404,
            )
        if request.endpoint in ("static", "page", "health", "ready", None):
            return
        if request.endpoint in ("tw_hook", "didit_hook"):
            quota("hooks:" + request.endpoint, 240, 60)
            return
        if request.method not in ("GET", "HEAD"):
            check(request.headers.get("Origin") == origin and request.is_json, 403)
            quota("write:" + str(request.remote_addr), 60, 60)
        if request.endpoint in ("login", "logout"):
            return
        token = request.cookies.get(COOKIE)
        check(token, 401)
        try:
            user = auth.call("GET", "user", token)
        except Invalid:
            abort(401)
        sid, g.aal, exp, g.user_id = claims(token)
        check(user.get("id") == g.user_id and user.get("email_confirmed_at"), 401)
        session = g.db.get(SessionRecord, sid)
        check(
            session
            and session.subject == g.user_id
            and not session.revoked
            and session.expires > now(),
            401,
        )
        g.sid = sid
        g.token = token
        g.user = user
        g.p = g.db.get(Profile, g.user_id)
        if g.p.phone and (
            not user.get("phone_confirmed_at")
            or "+" + str(user.get("phone", "")).lstrip("+") != g.p.phone
        ):
            g.p.phone = None
            g.p.sms = g.p.whatsapp = False
            g.db.commit()

    @app.after_request
    def finish(response):
        if response.status_code < 400:
            g.db.commit()
        response.headers.update(
            {
                "Cache-Control": "no-store",
                "X-Correlation-ID": g.trace,
                "X-Content-Type-Options": "nosniff",
                "Referrer-Policy": "no-referrer",
                "Content-Security-Policy": "default-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'; object-src 'none'",
            }
        )
        print(
            json.dumps(
                dict(
                    trace=g.trace,
                    route=request.endpoint,
                    status=response.status_code,
                    ms=round(1000 * (time.monotonic() - g.start)),
                )
            )
        )
        return response

    @app.teardown_request
    def close(_):
        if hasattr(g, "db"):
            g.db.close()

    @app.get("/api/health")
    def health():
        return {"ok": True}

    @app.get("/api/readiness")
    def ready():
        g.db.scalar(select(Profile.id).limit(1))
        check(all(env.get(k) for k in settings()["Supabase"]), 503)
        return {"ok": True}

    @app.get("/")
    @app.get("/entrar")
    @app.get("/cadastro")
    @app.get("/onboarding")
    def page():
        return render_template("integrated.html")

    def establish(data, *, step_up=False):
        token = data.get("access_token")
        check(token, 401)
        user = auth.call("GET", "user", token)
        sid, aal, exp, sub = claims(token)
        check(user.get("id") == sub and user.get("email_confirmed_at"), 401)
        if step_up:
            check(sub == g.user_id and aal == "aal2", 403)
            audit("security.mfa.verified")
        p = g.db.get(Profile, sub)
        if not p:
            p = Profile(id=sub)
            g.db.add(p)
            g.db.flush()
            notify(p, audit("customer.created", subject=sub), "welcome")
            audit("email.verified", subject=sub)
        s = g.db.get(SessionRecord, sid)
        if not s:
            s = SessionRecord(
                id=sid,
                subject=sub,
                expires=exp,
                device=digest(request.user_agent.string)[:16],
            )
            g.db.add(s)
            notify(p, audit("security.device.detected", subject=sub), "access")
        check(s.subject == sub and not s.revoked, 401)
        s.expires = exp
        response = jsonify(authenticated=True, mfa=aal == "aal2")
        response.set_cookie(
            COOKIE,
            token,
            secure=True,
            httponly=True,
            samesite="Strict",
            max_age=exp - now(),
        )
        return response

    @app.post("/api/auth/<any(login,signup,recovery):action>")
    def login(action):
        r = body()
        email = r.get("email")
        check(
            isinstance(email, str)
            and len(email) < 255
            and re.fullmatch(r"[^@\s]+@[^@\s]+", email)
        )
        quota("auth:" + email.lower(), 6, 900)
        if email.lower() not in env.get("STAGING_EMAILS", "").lower().split(","):
            if action == "login":
                raise Invalid()
            return {"message": "Se aplicável, confira seu e-mail."}, 202
        data = dict(email=email)
        if action != "recovery":
            pw = r.get("password")
            check(isinstance(pw, str) and 12 <= len(pw) <= 128)
            data["password"] = pw
        if action == "login":
            return establish(auth.call("POST", "token?grant_type=password", data=data))
        try:
            auth.call(
                "POST", "recover" if action == "recovery" else "signup", data=data
            )
        except Invalid:
            pass
        return {"message": "Se aplicável, confira seu e-mail."}, 202

    @app.post("/api/auth/logout")
    def logout():
        token = request.cookies.get(COOKIE)
        if token:
            try:
                user = auth.call("GET", "user", token)
                sid, _, _, sub = claims(token)
                s = g.db.get(SessionRecord, sid)
                if s and s.subject == user.get("id") == sub:
                    s.revoked = now()
                    audit("security.session.revoked", subject=sub)
                    g.db.commit()
                    auth.call("POST", "logout?scope=local", token)
            except (Invalid, Unavailable, HTTPException):
                pass
        res = jsonify(logged_out=True)
        res.delete_cookie(COOKIE, secure=True, httponly=True, samesite="Strict")
        return res

    @app.get("/api/auth/session")
    @app.get("/api/customers/<any(me,permissions,verification,requirements):area>")
    def me(area=None):
        p = g.p
        return dict(
            name=p.name,
            email_verified=True,
            phone_verified=bool(p.phone),
            terms=bool(p.consent),
            mfa=g.aal == "aal2",
            identity=view(active("kyc", p.id)),
            financial_access=False,
            resend_after=max(0, p.sent + 60 - now()),
        )

    @app.patch("/api/customers/me")
    def update():
        r = body()
        check(set(r) <= {"name", "terms"})
        if "name" in r:
            check(isinstance(r["name"], str) and 2 <= len(r["name"].strip()) <= 70)
            g.p.name = r["name"].strip()
        if r.get("terms") is True and not g.p.consent:
            g.p.consent = now()
            audit("consent.recorded", version_id="staging-v1")
        audit("customer.updated")
        return me()

    @app.post("/api/auth/otp/<any(send,resend,verify):action>")
    def otp(action):
        number = phone(body().get("phone"))
        allowed(number)
        quota("otp:" + g.user_id, 12, 900)
        if action != "verify":
            check(env.get("OTP_ENABLED") == "yes", 503)
            quota("sms:" + number, 3, 3600)
            quota("sms:global", 20, 86400)
        lock()
        p = g.db.get(Profile, g.user_id, populate_existing=True)
        check(not p.phone, 409)
        if action == "verify":
            check(
                p.pending == digest(number) and p.expires > now() and p.attempts < 5,
                403,
            )
            code = body().get("code")
            check(isinstance(code, str) and re.fullmatch("[0-9]{6,10}", code))
            p.attempts += 1
            g.db.commit()
            auth.call(
                "POST",
                "verify",
                g.token,
                dict(type="phone_change", phone=number, token=code),
            )
            user = auth.call("GET", "user", g.token)
            check(
                user.get("id") == p.id
                and user.get("phone_confirmed_at")
                and "+" + user.get("phone", "").lstrip("+") == number,
                403,
            )
            p.phone = number
            p.pending = None
            audit("phone.verified")
            return {"verified": True}
        check(now() - p.sent >= 60, 429)
        if action == "resend":
            check(p.pending == digest(number), 409)
        p.sent = now()
        p.pending = digest(number)
        p.attempts = 0
        p.expires = now() + 300
        audit("phone.verification.requested")
        g.db.commit()
        try:
            auth.call("PUT", "user", g.token, dict(phone=number))
        except Invalid:
            pass
        return {"resend_after": 60}, 202

    @app.get("/api/security/mfa")
    def mfa():
        return dict(
            verified=g.aal == "aal2",
            pending=[
                x["id"]
                for x in (g.user.get("factors") or [])
                if x["factor_type"] == "totp" and x["status"] == "unverified"
            ],
            factors=[
                x["id"]
                for x in (g.user.get("factors") or [])
                if x["factor_type"] == "totp" and x["status"] == "verified"
            ],
        )

    @app.post("/api/security/step-up")
    def stepup():
        quota("mfa:" + g.user_id, 6, 600)
        r = body()
        factors = mfa()
        if r.get("cancel"):
            check(not factors["factors"] and r["cancel"] in factors["pending"], 403)
            auth.call("DELETE", "factors/" + str(UUID(r["cancel"])), g.token)
            audit("security.mfa.pending_canceled")
            return {"canceled": True}
        if r.get("enroll") is True:
            check(not factors["pending"], 409)
            check(not mfa()["factors"], 403)
            data = auth.call(
                "POST",
                "factors",
                g.token,
                dict(factor_type="totp", issuer="Gospel Cred"),
            )
            audit("security.mfa.enrollment_started")
            return dict(id=data["id"], secret=data["totp"]["secret"])
        factor = r.get("factor")
        check(factor in (factors["factors"] or factors["pending"]), 403)
        code = r.get("code")
        check(isinstance(code, str) and re.fullmatch("[0-9]{6}", code))
        path = "factors/" + str(UUID(factor))
        challenge = auth.call("POST", path + "/challenge", g.token, {})
        result = auth.call(
            "POST",
            path + "/verify",
            g.token,
            dict(challenge_id=challenge["id"], code=code),
        )
        return establish(result, step_up=True)

    @app.route("/api/security/<any(devices,sessions):area>", methods=["GET"])
    @app.delete("/api/security/<any(devices,sessions):area>/<key>")
    def sessions(area, key=None):
        if key:
            s = g.db.get(SessionRecord, key)
            check(s and s.subject == g.user_id and g.aal == "aal2", 403)
            s.revoked = now()
            audit("security.session.revoked")
            return {"revoked": True}
        return jsonify(
            [
                dict(id=s.id, device=s.device, current=s.id == g.sid, expires=s.expires)
                for s in g.db.scalars(
                    select(SessionRecord)
                    .filter_by(subject=g.user_id, revoked=None)
                    .where(SessionRecord.expires > now())
                )
            ]
        )

    def org_scope(kind):
        if kind == "kyc":
            return g.user_id
        org = request.args.get("org")
        check(org)
        permission("represent", org)
        return org

    @app.get("/api/<any(kyc,kyb):kind>/status")
    def status(kind):
        return view(active(kind, org_scope(kind)))

    @app.get("/api/kyb/requirements")
    def requirements():
        return dict(
            required=[
                "CNPJ",
                "Razão social",
                "Nome fantasia",
                "Endereço",
                "Representantes",
                "Administradores",
                "Sócios",
                "Beneficiários finais",
                "Documentos societários",
            ]
        )

    @app.post("/api/<any(kyc,kyb):kind>/<any(session,retry):action>")
    def begin(kind, action):
        org = org_scope(kind)
        p = g.p
        # Homologação inicial: e-mail confirmado + termos bastam quando
        # IDENTITY_STAGING_RELAXED=yes (somente Preview). Sem a variável,
        # a trava completa (telefone + autenticador) continua valendo.
        relaxed = (
            env.get("APP_ENV") == "staging"
            and env.get("IDENTITY_STAGING_RELAXED") == "yes"
        )
        check(
            p.consent
            and p.name
            and (relaxed or (p.phone and g.aal == "aal2")),
            403,
        )
        quota("identity:" + p.id, 3, 86400)
        lock()
        prior = active(kind, org)
        check(not prior or prior.state in ("EXPIRED", "CANCELED", "ERROR"), 409)
        if prior:
            prior.active = None
            g.db.flush()
        case = Case(
            id=uid(),
            subject=p.id,
            kind=kind,
            org=org,
            state="PROCESSING",
            active=kind + ":" + org,
        )
        g.db.add(case)
        g.db.commit()
        try:
            if env.get("IDENTITY_ENABLED") != "yes":
                raise Unavailable()
            external, url = didit.create(kind, case.id, origin)
        except (Unavailable, Invalid):
            case.state = "MANUAL_REVIEW"
            audit("identity.review.required", org=org, case=case.id)
            return view(case), 202
        case.external = external
        case.state = "SESSION_CREATED"
        audit("identity.session.created", org=org, case=case.id)
        return dict(**view(case), url=url), 201

    @app.get("/api/security/events")
    @app.get("/api/kyc/history")
    def history():
        prefix = "identity." if request.path.endswith("history") else "security."
        return jsonify(
            [
                dict(type=x.event, at=x.created)
                for x in g.db.scalars(
                    select(Audit)
                    .filter_by(
                        subject=g.user_id,
                        org=g.user_id if prefix == "identity." else None,
                    )
                    .where(Audit.event.startswith(prefix))
                    .order_by(Audit.created.desc())
                    .limit(60)
                )
            ]
        )

    @app.post("/api/webhooks/didit")
    def didit_hook():
        check(request.is_json)
        external, new, stamp = didit.verify(request.get_data(), request.headers)
        lock()
        case = g.db.scalar(select(Case).filter_by(external=external))
        check(case, 404)
        key = digest("didit:" + external + new + str(stamp))
        if g.db.scalar(select(Audit.id).filter_by(dedup=key)):
            return "", 204
        if not case.active or stamp < case.stamp or not next_identity(case.state, new):
            return "", 204
        case.state = new
        case.stamp = stamp
        case.review = "PENDING"
        event = audit(
            "identity."
            + ("review.required" if new == "MANUAL_REVIEW" else new.lower()),
            "didit",
            key,
            case.org,
            case.subject,
            case=case.id,
        )
        notify(g.db.get(Profile, case.subject), event, "identity")
        return "", 204

    @app.route("/api/notifications/preferences", methods=["GET", "PATCH"])
    def preferences():
        p = g.p
        if request.method == "PATCH":
            data = body()
            check(
                data
                and set(data) <= {"sms", "whatsapp"}
                and all(type(v) == bool for v in data.values())
            )
            check(
                not any(data.values()) or p.phone and p.consent and g.aal == "aal2", 403
            )
            for k, v in data.items():
                setattr(p, k, v)
            audit("consent.updated", choices=data)
        return dict(sms=p.sms, whatsapp=p.whatsapp)

    @app.get("/api/notifications")
    @app.get("/api/notifications/unread")
    def notices():
        q = select(Notice).filter_by(subject=g.user_id)
        if request.path.endswith("unread"):
            q = q.filter_by(channel="internal", read=None)
        return jsonify(
            [
                dict(
                    id=x.id,
                    event=x.template,
                    status=x.status,
                    at=x.created,
                    read=bool(x.read),
                    channel=x.channel,
                )
                for x in g.db.scalars(q.order_by(Notice.created.desc()).limit(80))
            ]
        )

    @app.post("/api/notifications/read")
    def read():
        n = g.db.get(Notice, body().get("id"))
        check(n and n.subject == g.user_id, 404)
        n.read = now()
        return dict(read=True)

    @app.post("/api/webhooks/twilio/<any(status,inbound):action>")
    def tw_hook(action):
        check(
            not request.query_string
            and request.mimetype == "application/x-www-form-urlencoded"
        )
        f = request.form
        sid = twilio.verify(
            origin, request.path, f, request.headers.get("X-Twilio-Signature")
        )
        lock()
        if action == "inbound":
            key = digest("in:" + sid)
            if g.db.scalar(select(Audit.id).filter_by(dedup=key)):
                return "", 204
            if f.get("OptOutType") == "STOP" or f.get("Body", "").strip().upper() in (
                "STOP",
                "SAIR",
                "PARAR",
            ):
                source = f.get("From", "")
                p = g.db.scalar(
                    select(Profile).filter_by(
                        phone=phone(source.removeprefix("whatsapp:"))
                    )
                )
                if p:
                    channel = "whatsapp" if source.startswith("whatsapp:") else "sms"
                    setattr(p, channel, False)
                    audit(
                        "consent.withdrawn",
                        "twilio",
                        key,
                        subject=p.id,
                        channel=channel,
                    )
            return "", 204
        n = g.db.scalar(select(Notice).filter_by(sid=sid))
        check(n, 404)
        state = DELIVERY.get(f.get("MessageStatus"), "UNKNOWN")
        key = digest("tw:" + sid + state)
        if g.db.scalar(select(Audit.id).filter_by(dedup=key)) or not next_delivery(
            n.status, state
        ):
            return "", 204
        if state == "UNKNOWN" and n.status == "SENT":
            return "", 204
        n.status = state
        if state == "DELIVERED":
            n.delivered = now()
        if state in ("DELIVERED", "SENT") and not n.sent:
            n.sent = now()
        if re.fullmatch("[0-9]{1,8}", f.get("ErrorCode", "")):
            n.error = f["ErrorCode"]
        audit(
            "notification." + state.lower(),
            "twilio",
            key,
            subject=n.subject,
            notice=n.id,
        )
        return "", 204

    @app.get("/api/admin/communications")
    def metrics():
        permission("monitor", "platform")
        audit("admin.communications")
        rows = g.db.execute(
            select(
                Notice.channel,
                Notice.status,
                func.count(Notice.id),
                func.max(Notice.delivered),
            ).group_by(Notice.channel, Notice.status)
        )
        return jsonify(
            [
                dict(channel=c, status=s, volume=n, last_delivery=t)
                for c, s, n, t in rows
            ]
        )

    @app.get("/api/admin/integrations/status")
    def integrations():
        permission("monitor", "platform")
        audit("admin.integrations")
        return jsonify(
            {
                k: dict(
                    environment="staging",
                    status="CONFIGURED"
                    if keys and all(env.get(x) for x in keys)
                    else "NOT_CONFIGURED",
                    operational=None,
                )
                for k, keys in settings().items()
            }
        )

    @app.get("/api/compliance/cases")
    @app.get("/api/compliance/cases/<key>")
    @app.get("/api/compliance/customer/<customer>")
    @app.post("/api/compliance/cases/<key>/<any(review,escalate):action>")
    def cases(key=None, customer=None, action=None):
        org = request.args.get("org")
        check(org)
        permission("review" if action else "inspect", org)
        query = select(Case).filter_by(org=org)
        if customer:
            query = query.filter_by(subject=customer)
        if key:
            query = query.filter_by(id=key)
        if action:
            lock()
            case = g.db.scalar(query)
            check(
                case
                and case.active
                and case.subject != g.user_id
                and case.review in ("PENDING", "ESCALATED"),
                403,
            )
            r = body()
            reason = r.get("reason")
            check(
                reason in ("INCONSISTENCY", "MISSING_DATA", "POLICY", "CHECKS_COMPLETE")
            )
            decision = "ESCALATED" if action == "escalate" else r.get("decision")
            check(decision in ("APPROVED", "DECLINED", "ESCALATED"))
            check(decision != "APPROVED" or case.state == "APPROVED", 409)
            case.review = decision
            audit(
                "compliance.review",
                org=org,
                case=case.id,
                decision=decision,
                reason=reason,
            )
            return view(case)
        audit("compliance.read", org=org, case=key)
        return jsonify([view(c) for c in g.db.scalars(query.limit(100))])

    return app


def dispatch(db, provider, origin):
    """Um job por chamada. Falha ambígua exige conciliação antes de repetir."""
    item = db.scalar(
        select(Notice)
        .filter_by(status="QUEUED", sid=None)
        .where(Notice.due <= now(), Notice.channel != "internal")
        .order_by(Notice.created)
        .with_for_update(skip_locked=True)
        .limit(1)
    )
    if not item:
        return
    p = db.get(Profile, item.subject)
    if not p.phone or not getattr(p, item.channel):
        item.status = "CANCELED"
        db.commit()
        return
    if (
        db.scalar(
            select(func.count(Notice.id)).where(
                Notice.channel != "internal",
                Notice.created >= now() - 86400,
                Notice.attempts > 0,
            )
        )
        >= 20
    ):
        item.due = now() + 3600
        db.commit()
        return
    item.attempts += 1
    item.status = "SENDING"
    db.commit()
    try:
        response = provider.send(p.phone, item.channel, item.template, origin)
        item.sid = response.sid
        item.status = DELIVERY.get(response.status, "UNKNOWN")
        if item.status == "SENT":
            item.sent = now()
    except Unavailable:
        item.status = "QUEUED" if item.attempts < 4 else "FAILED"
        item.due = now() + 60 * 2**item.attempts
    except Invalid:
        item.status = "CANCELED"
    except Exception:
        item.status = "UNKNOWN"
    db.commit()
