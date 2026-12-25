import sys, financeiro
import os, re, secrets, io, json, hashlib, time
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
from urllib.parse import urlsplit
from pathlib import Path
import click, qrcode
from PIL import Image, ImageOps, UnidentifiedImageError
from flask import (
    Flask,
    g,
    session,
    request,
    abort,
    redirect,
    render_template,
    flash,
    Response,
)
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from sqlalchemy import (
    create_engine,
    Column,
    Integer,
    String,
    LargeBinary,
    JSON,
    update,
    Boolean,
    select,
    func,
    text,
)
from sqlalchemy.orm import Session
from livro import Base, Book, Movimento, lock
from sqlalchemy.exc import IntegrityError
from werkzeug.security import generate_password_hash, check_password_hash

BASE = Path(__file__).resolve().parent
URL = os.getenv("APP_ORIGIN", "http://localhost:5180").rstrip("/")
if not URL.startswith("https://") and URL != "http://localhost:5180":
    raise RuntimeError("Configure HTTPS")
app = Flask(
    __name__, static_folder=str(BASE.parent / "dist"), static_url_path="/assets"
)
app.config.update(
    SECRET_KEY=os.environ["APP_SECRET"],
    SESSION_COOKIE_NAME="gc_portal",
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SECURE=URL.startswith("https:"),
    SESSION_COOKIE_SAMESITE="Lax",
    MAX_CONTENT_LENGTH=2500000,
    PERMANENT_SESSION_LIFETIME=3600,
)
if len(app.secret_key) < 32:
    raise RuntimeError("APP_SECRET deve ser aleatório e longo")
limiter = Limiter(get_remote_address, app=app, storage_uri="memory://")
dburl = os.getenv("APP_DATABASE_URL", "sqlite:///" + str(BASE / "portal.db"))
if dburl.startswith("postgresql://"):
    dburl = dburl.replace("postgresql://", "postgresql+psycopg://", 1)
engine = create_engine(
    dburl,
    pool_pre_ping=True,
    **(
        {"connect_args": {"sslmode": "verify-full", "sslrootcert": os.getenv("PGSSLROOTCERT", "system"), "prepare_threshold": None}}
        if dburl.startswith("postgres")
        else {}
    ),
)


def token():
    return secrets.token_hex(16)


def now():
    return int(time.time())


def digest(v):
    return hashlib.sha256(v.encode()).hexdigest()


class Person(Base):
    __tablename__ = "gc_accounts"
    id = Column(String, primary_key=True, default=token)
    email = Column(String, unique=True)
    password = Column(String)
    recovery = Column(String)
    name = Column(String)
    phone = Column(String)
    avatar = Column(LargeBinary)
    role = Column(String, default="cliente")
    ref = Column(String)
    epoch = Column(Integer, default=0)
    created = Column(Integer, default=now)
    accepted = Column(String)
    state = Column(JSON)
    revision = Column(Integer, default=0)
    key_id = Column(String, unique=True)
    pub = Column(LargeBinary)
    counter = Column(Integer)


class Partner(Base):
    __tablename__ = "gc_partners"
    code = Column(String, primary_key=True)
    owner = Column(String, unique=True)
    name = Column(String)
    enabled = Column(Boolean, default=True)


class Policy(Base):
    __tablename__ = "gc_prices"
    id = Column(Integer, primary_key=True)
    created = Column(Integer, default=now)
    rates = Column(JSON)
    author = Column(String)


class Event(Base):
    __tablename__ = "gc_events"
    id = Column(String, primary_key=True, default=token)
    uid = Column(String, index=True)
    created = Column(Integer, default=now)
    topic = Column(String)
    body = Column(String)
    reply = Column(String)


class Plan(Base):
    __tablename__ = "gc_plans"
    id = Column(String, primary_key=True, default=token)
    uid = Column(String, index=True)
    active = Column(String, unique=True, nullable=True)
    ref = Column(String)
    kind = Column(String)
    version = Column(Integer)
    amount = Column(Integer)
    fees = Column(Integer)
    commission = Column(Integer)
    created = Column(Integer, default=now)
    ends = Column(Integer)
    refunded = Column(Integer)


DEFAULT = {"mensal": 1490, "anual": 14990, "taxa": 0, "comissao": 0, "caixa": 0}
LABELS = {
    "mensal": "Plano mensal",
    "anual": "Plano anual",
    "taxa": "Tarifa por adesão",
    "comissao": "Comissão por aquisição",
    "caixa": "Caixa próprio informado",
}


def sync_plans(db):
    db.flush()
    book = Book(db)
    for p in db.scalars(select(Plan).order_by(Plan.created)):
        if p.id not in book.sales:
            partner = db.get(Partner, p.ref).owner if p.ref else ""
            book.post(
                "plan/" + p.id,
                p.uid,
                p.uid,
                "plano",
                dict(
                    id=p.id,
                    kind=p.kind,
                    version=p.version,
                    amount=p.amount,
                    fees=p.fees,
                    commission=p.commission,
                    partner=partner,
                    created=p.created,
                ),
            )
        if p.refunded and book.sales[p.id]["status"] != "revertida":
            book.post("refund/" + p.id, p.uid, p.uid, "estorno", dict(id=p.id))


def init():
    with engine.begin() as conn:
        if engine.dialect.name == "postgresql":
            conn.execute(text("create schema if not exists gospel_app"))
            conn.execute(text("revoke all on schema gospel_app from public"))
    if engine.dialect.name == "postgresql":
        engine.update_execution_options(schema_translate_map={None: "gospel_app"})
    Base.metadata.create_all(engine)
    with Session(engine) as db:
        lock(db)
        sync_plans(db)
        if not db.get(Policy, 1):
            db.add(Policy(id=1, rates=DEFAULT, author="inicial"))
        db.commit()


init()


@app.cli.command("promover")
@click.argument("email")
def promote(email):
    with Session(engine) as db:
        p = db.scalar(select(Person).filter_by(email=email.lower(), role="cliente"))
        if (
            not p
            or p.ref
            or db.scalar(select(Movimento).filter_by(uid=p.id))
            or db.scalar(select(Plan).filter_by(uid=p.id))
        ):
            raise click.ClickException("Crie uma conta administrativa dedicada.")
        p.role = "admin"
        p.epoch += 1
        db.commit()


@app.template_filter()
def br(n):
    return "R$ " + format(n / 100, ",.2f").translate(str.maketrans(",.", ".,"))


@app.template_filter()
def date(n):
    return datetime.fromtimestamp(n, ZoneInfo("America/Sao_Paulo")).strftime(
        "%d/%m/%Y %H:%M BRT"
    )


def cents(s):
    if not re.fullmatch(r"\d{1,7}([,.]\d{1,2})?", s):
        abort(400)
    a, _, b = s.replace(",", ".").partition(".")
    return int(a) * 100 + int(b.ljust(2, "0"))


def require(role=None):
    if not g.user or (role and g.user.role != role):
        abort(403)


def event(uid, body, topic="Aviso"):
    g.db.add(Event(uid=uid, body=body, topic=topic))


def page(view, **kw):
    return render_template("portal.html", view=view, labels=LABELS, **kw)


def finish(path="/"):
    g.db.commit()
    return redirect(path, 303)


def signin(p):
    session.clear()
    session.permanent = True
    session.update(uid=p.id, epoch=p.epoch, csrf=token())


@app.before_request
def start():
    if request.endpoint == "static":
        return
    g.db = Session(engine)
    g.user = g.db.get(Person, session["uid"]) if session.get("uid") else None
    if g.user and session.get("epoch") != g.user.epoch:
        session.clear()
        g.user = None
    session.setdefault("csrf", token())
    if request.method == "POST" and request.endpoint != "bank_event":
        if (
            request.headers.get("Origin", URL) != URL
            or (request.headers.get("X-CSRF") or request.form.get("csrf"))
            != session["csrf"]
        ):
            abort(403)


@app.teardown_request
def end(err):
    if hasattr(g, "db"):
        g.db.close()


@app.after_request
def headers(r):
    r.headers.update(
        {
            "Cache-Control": "no-store",
            "Referrer-Policy": "same-origin",
            "X-Content-Type-Options": "nosniff",
            "Content-Security-Policy": "default-src 'self'; img-src 'self' data:; frame-ancestors 'none'; base-uri 'none'; form-action 'self'; worker-src 'none'",
        }
    )
    return r


@app.errorhandler(IntegrityError)
def conflict(e):
    g.db.rollback()
    return page(
        "erro",
        message="Registro duplicado. Confira se já tem uma conta ou um plano ativo.",
    ), 409


for code in [400, 403, 404, 409, 413, 429]:
    app.register_error_handler(
        code,
        lambda err: (
            page(
                "erro",
                message={
                    400: "Confira os dados informados.",
                    403: "Acesso restrito ou sessão expirada.",
                    404: "Página não encontrada.",
                    409: "Os dados mudaram. Confira novamente.",
                    413: "A foto deve ter até 2 MB.",
                    429: "Aguarde antes de tentar novamente.",
                }[err.code],
            ),
            err.code,
        ),
    )


@app.get("/convite/<code>")
def invite(code):
    p = g.db.get(Partner, code)
    if not p or not p.enabled:
        abort(404)
    if not g.user:
        session.setdefault("ref", code)
    return redirect("/cadastro")


@app.route("/<any(entrar,cadastro,recuperar):action>", methods=["GET", "POST"])
@limiter.limit("12 per minute", methods=["POST"])
def auth(action):
    if g.user:
        return redirect("/")
    church = g.db.get(Partner, session["ref"]) if session.get("ref") else None
    if request.method == "GET":
        return page(action, church=church)
    r = request.form
    email = r["email"].strip().lower()
    pw = r["password"]
    p = g.db.scalar(select(Person).filter_by(email=email))
    if action == "entrar":
        if not p or not check_password_hash(p.password, pw):
            return page("erro", message="Verifique o e-mail e a senha."), 401
        signin(p)
        return finish()
    if (
        not 12 <= len(pw) <= 128
        or len(email) > 254
        or not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email)
    ):
        abort(400)
    if action == "cadastro":
        name = r["name"].strip()
        phone = re.sub(r"[ ()+-]", "", r["phone"])
        if (
            not r.get("accept")
            or not 2 <= len(name) <= 70
            or not re.fullmatch(r"(55)?[1-9]{2}9\d{8}", phone)
        ):
            abort(400)
        p = Person(
            name=name,
            email=email,
            phone=phone[-11:],
            accepted="teste-v1",
            ref=church.code
            if church and church.enabled and r.get("affiliate")
            else None,
        )
        g.db.add(p)
    else:
        if not p or not secrets.compare_digest(
            p.recovery, digest(r["recovery"].strip())
        ):
            return page("erro", message="Dados de recuperação inválidos."), 401
        result = g.db.execute(
            update(Person)
            .where(Person.id == p.id, Person.epoch == p.epoch)
            .values(epoch=Person.epoch + 1)
        )
        if result.rowcount != 1:
            abort(409)
        p.pub = p.key_id = p.counter = None
    code = secrets.token_urlsafe(24)
    p.password = generate_password_hash(pw)
    p.recovery = digest(code)
    g.db.flush()
    event(
        p.id,
        "Conta de teste criada. Seu plano básico é gratuito."
        if action == "cadastro"
        else "Senha alterada. As sessões anteriores foram encerradas.",
    )
    g.db.commit()
    signin(p)
    return page("codigo", code=code)


@app.post("/sair")
def logout():
    if g.user:
        g.db.execute(
            update(Person).where(Person.id == g.user.id).values(epoch=Person.epoch + 1)
        )
        g.db.commit()
    session.clear()
    return redirect("/")


@app.get("/")
def home():
    if not g.user:
        return page("entrar")
    if g.user.role != "cliente":
        return redirect("/" + g.user.role)
    return page(
        "conta",
        plan=active(),
        alerts=g.db.scalars(
            select(Event)
            .filter_by(uid=g.user.id)
            .order_by(Event.created.desc())
            .limit(3)
        ).all(),
    )


@app.get("/conta")
def wallet():
    require("cliente")
    s = (BASE.parent / "dist/index.html").read_text()
    s = s.replace('<link rel="manifest" href="manifest.webmanifest" />', "")
    for asset in ("icon.svg", "192.png", "style.css", "app.js"):
        s = s.replace('"' + asset + '"', '"/assets/' + asset + '"')
    data = {"name": g.user.name, "state": g.user.state, "csrf": session["csrf"]}
    from flask import render_template_string

    return render_template_string(
        s.replace(
            "<head>",
            '<head><script type="application/json" id="account">{{data|tojson}}</script>',
        ),
        data=data,
    )


@app.post("/estado")
def sync():
    require("cliente")
    s = request.json
    if (
        not isinstance(s, dict)
        or set(s)
        - {
            "items",
            "version",
            "hidden",
            "goal",
            "large",
            "blocked",
            "virtual",
            "stage",
            "limit",
        }
        or type(s.get("version")) is not int
        or not isinstance(s.get("items"), list)
        or len(s["items"]) > 3000
    ):
        abort(400)
    if (
        not all(
            type(s.get(k)) is int and 0 <= s[k] <= 99999999
            for k in ("limit", "goal", "stage")
        )
        or s["stage"] > 5
    ):
        abort(400)
    for i in s["items"]:
        if (
            not isinstance(i, dict)
            or type(i.get("amount")) is not int
            or not 0 < i["amount"] <= 99999999
            or type(i.get("time")) is not int
        ):
            abort(400)
        if (
            type(i.get("name")) != str
            or type(i.get("id")) != str
            or not re.fullmatch("GC[0-9]+", str(i.get("id")))
            or i.get("type")
            not in "saldo pix receber guardar resgatar debito credito fatura boleto".split()
            or not re.fullmatch(r"[\w ·.-]{1,110}", str(i.get("name", "")))
        ):
            abort(400)
    if (
        g.db.execute(
            update(Person)
            .where(Person.id == g.user.id, Person.revision == s["version"] - 1)
            .values(state=s, revision=s["version"])
        ).rowcount
        != 1
    ):
        abort(409)
    g.db.commit()
    return "", 204


@app.get("/foto")
def photo():
    require()
    if not g.user.avatar:
        abort(404)
    return Response(g.user.avatar, mimetype="image/jpeg")


@app.route("/perfil", methods=["GET", "POST"])
def profile():
    require()
    if request.method == "POST":
        file = request.files.get("avatar")
        if request.form.get("clear"):
            g.user.avatar = None
        elif file:
            try:
                im = Image.open(file.stream, formats=["JPEG", "PNG", "WEBP"])
                if im.width * im.height > 16000000:
                    abort(400)
                im = ImageOps.exif_transpose(im)
                im.thumbnail((240, 240))
                out = io.BytesIO()
                im.convert("RGB").save(out, "JPEG")
                g.user.avatar = out.getvalue()
            except (OSError, ValueError, Image.DecompressionBombError):
                abort(400)
        return finish("/perfil")
    return page("perfil")


@app.route("/mensagens", methods=["GET", "POST"])
def messages():
    require()
    if request.method == "POST":
        body = request.form["body"].strip()
        if not 1 <= len(body) <= 500:
            abort(400)
        if g.user.role == "admin":
            ticket = g.db.get(Event, request.form["id"])
            if not ticket or ticket.topic != "Ajuda" or ticket.reply:
                abort(400)
            ticket.reply = body
            event(ticket.uid, "Sua solicitação recebeu uma resposta.")
        else:
            event(g.user.id, body, "Ajuda")
        return finish("/mensagens")
    query = (
        select(Event).filter_by(topic="Ajuda")
        if g.user.role == "admin"
        else select(Event).filter_by(uid=g.user.id)
    )
    return page(
        "mensagens", items=g.db.scalars(query.order_by(Event.created.desc())).all()
    )


def current():
    return g.db.scalar(select(Policy).order_by(Policy.id.desc()))


def active():
    return g.db.scalar(
        select(Plan).filter_by(active=g.user.id).where(Plan.ends > now())
    )


@app.route("/planos", methods=["GET", "POST"])
def plans():
    require("cliente")
    if request.method == "POST":
        lock(g.db)
    policy = current()
    if request.method == "POST":
        r = request.form
        if r.get("refund"):
            p = g.db.get(Plan, r["refund"])
            if not p or p.uid != g.user.id or not p.active or p.ends <= now():
                abort(403)
            if (
                g.db.execute(
                    update(Plan)
                    .where(Plan.id == p.id, Plan.refunded == None)
                    .values(active=None, refunded=now())
                ).rowcount
                != 1
            ):
                abort(409)
            event(
                g.user.id, "Plano cancelado. Estorno simulado de " + br(p.amount) + "."
            )
        else:
            k = r["kind"]
            if k not in ("mensal", "anual") or not r.get("accept"):
                abort(400)
            if str(policy.id) != r["version"] or active():
                abort(409)
            g.db.execute(
                update(Plan)
                .where(Plan.active == g.user.id, Plan.ends <= now())
                .values(active=None)
            )
            rates = policy.rates
            first = not g.db.scalar(
                select(Plan).filter_by(uid=g.user.id, refunded=None)
            )
            ref = g.user.ref
            commission = (
                rates["comissao"]
                if ref and first and g.db.get(Partner, ref).enabled
                else 0
            )
            g.db.add(
                Plan(
                    uid=g.user.id,
                    active=g.user.id,
                    ref=ref,
                    kind=k,
                    amount=rates[k],
                    fees=rates["taxa"],
                    version=policy.id,
                    commission=commission,
                    ends=now() + (30 if k == "mensal" else 365) * 86400,
                )
            )
            event(
                g.user.id,
                "Adesão simulada ao plano "
                + k
                + " por "
                + br(rates[k])
                + ". Sem renovação automática.",
            )
        sync_plans(g.db)
        return finish("/planos")
    return page(
        "planos",
        policy=policy,
        plan=active(),
        history=g.db.scalars(
            select(Plan).filter_by(uid=g.user.id).order_by(Plan.created.desc())
        ).all(),
    )


@app.get("/igreja")
def church():
    require("igreja")
    p = g.db.scalar(select(Partner).filter_by(owner=g.user.id))
    n = g.db.scalar(select(func.count()).select_from(Person).filter_by(ref=p.code))
    paid = g.db.scalars(
        select(Plan).filter_by(ref=p.code, refunded=None).where(Plan.commission > 0)
    ).all()
    # Uma aquisição por titular. Ocultar também grupos complementares pequenos.
    m = len(set(x.uid for x in paid))
    show = n >= 5 and (m == 0 or m >= 5) and (m == n or n - m >= 5)
    return page(
        "igreja",
        church=p,
        url=URL + "/convite/" + p.code,
        show=show,
        n=n,
        m=m,
        total=sum(x.commission for x in paid),
        policy=current(),
    )


@app.get("/qr")
def qr():
    require("igreja")
    p = g.db.scalar(select(Partner).filter_by(owner=g.user.id))
    if not p.enabled:
        abort(403)
    out = io.BytesIO()
    qrcode.make(URL + "/convite/" + p.code).save(out, format="PNG")
    return Response(out.getvalue(), mimetype="image/png")


@app.route("/admin", methods=["GET", "POST"])
def admin():
    require("admin")
    if request.method == "POST":
        r = request.form
        if r["action"] == "partner":
            p = g.db.scalar(
                select(Person).filter_by(
                    email=r["email"].strip().lower(), role="cliente"
                )
            )
            if (
                not p
                or p.ref
                or g.db.scalar(select(Movimento).filter_by(uid=p.id))
                or p.state
                or g.db.scalar(select(Plan).filter_by(uid=p.id))
                or not 2 <= len(r["name"].strip()) <= 80
            ):
                abort(400)
            p.role = "igreja"
            p.epoch += 1
            g.db.add(
                Partner(
                    owner=p.id, code=secrets.token_urlsafe(10), name=r["name"].strip()
                )
            )
        elif r["action"] == "toggle":
            p = g.db.get(Partner, r["code"])
            if not p:
                abort(404)
            p.enabled = not p.enabled
        elif r["action"] == "price":
            if r["version"] != str(current().id):
                abort(409)
            rates = {k: cents(r[k]) for k in DEFAULT}
            if (
                min(rates["mensal"], rates["anual"])
                <= rates["taxa"] + rates["comissao"]
            ):
                abort(400)
            g.db.add(Policy(id=current().id + 1, rates=rates, author=g.user.id))
        else:
            abort(400)
        return finish("/admin")
    allplans = g.db.scalars(select(Plan)).all()
    valid = [x for x in allplans if not x.refunded]
    people = g.db.scalar(
        select(func.count()).select_from(Person).filter_by(role="cliente")
    )
    active_count = sum(x.ends > now() for x in valid)
    gross = sum(x.amount for x in allplans)
    fee = sum(x.fees for x in allplans)
    reversal = sum(x.amount for x in allplans if x.refunded)
    com = sum(x.commission for x in valid)
    policies = g.db.scalars(select(Policy).order_by(Policy.id.desc())).all()
    target = (
        int(request.args.get("n", "2000"))
        if re.fullmatch("[0-9]{1,7}", request.args.get("n", "2000"))
        else 2000
    )
    target = max(2000, target)
    cost = 20000000 + (target - 2000) * 3000
    rates = policies[0].rates
    wait = None
    if engine.dialect.name == "postgresql" and os.getenv("READ_WAITLIST") == "1":
        try:
            with engine.connect() as conn:
                wait = conn.scalar(
                    text("select count(*) from gospel_privado.interessados")
                )
        except Exception:
            wait = None
    return page(
        "admin",
        partners=g.db.scalars(select(Partner)).all(),
        n=people,
        paid=active_count,
        gross=gross,
        refund=reversal,
        fee=fee,
        com=com,
        policies=policies,
        cost=cost,
        target=target,
        gap=max(0, cost + fee + com - rates["caixa"]),
        wait=wait,
    )


import webauthn as wa
from webauthn.helpers import bytes_to_base64url
from webauthn.helpers.structs import (
    AuthenticatorSelectionCriteria,
    ResidentKeyRequirement,
    UserVerificationRequirement,
)
from webauthn.helpers.exceptions import WebAuthnException


class Challenge(Base):
    __tablename__ = "gc_challenges"
    id = Column(String, primary_key=True)
    expires = Column(Integer)


Challenge.__table__.create(engine, checkfirst=True)
RP = urlsplit(URL).hostname


@app.post("/chave/<mode>/<step>")
@limiter.limit("20 per minute")
def passkey(mode, step):
    if mode not in ("criar", "entrar"):
        abort(404)
    enroll = mode == "criar"
    if enroll:
        require()
    if step == "inicio":
        if enroll:
            if not check_password_hash(
                g.user.password, request.json.get("password", "")
            ):
                abort(403)
            opt = wa.generate_registration_options(
                rp_id=RP,
                rp_name="Gospel Cred",
                user_id=g.user.id.encode(),
                user_name=g.user.email,
                authenticator_selection=AuthenticatorSelectionCriteria(
                    resident_key=ResidentKeyRequirement.REQUIRED,
                    user_verification=UserVerificationRequirement.REQUIRED,
                ),
            )
        else:
            opt = wa.generate_authentication_options(
                rp_id=RP, user_verification=UserVerificationRequirement.REQUIRED
            )
        nonce = bytes_to_base64url(opt.challenge)
        session["challenge"] = [mode, nonce]
        g.db.query(Challenge).filter(Challenge.expires < now()).delete()
        g.db.add(Challenge(id=nonce, expires=now() + 120))
        g.db.commit()
        return json.loads(wa.options_to_json(opt))
    prev, nonce = session.pop("challenge", [None, None])
    if (
        step != "fim"
        or prev != mode
        or not g.db.query(Challenge)
        .filter(Challenge.id == nonce, Challenge.expires >= now())
        .delete()
    ):
        abort(403)
    g.db.commit()
    params = dict(
        credential=request.json,
        expected_challenge=wa.base64url_to_bytes(nonce),
        expected_rp_id=RP,
        expected_origin=URL,
        require_user_verification=True,
    )
    try:
        if enroll:
            result = wa.verify_registration_response(**params)
            g.user.key_id = bytes_to_base64url(result.credential_id)
            g.user.pub = result.credential_public_key
            g.user.counter = result.sign_count
            event(g.user.id, "Chave de acesso cadastrada.")
        else:
            p = g.db.scalar(select(Person).filter_by(key_id=request.json["id"]))
            if not p or not p.pub:
                abort(403)
            result = wa.verify_authentication_response(
                **params,
                credential_public_key=p.pub,
                credential_current_sign_count=p.counter,
            )
            p.counter = result.new_sign_count
            signin(p)
    except (WebAuthnException, ValueError, KeyError, TypeError):
        abort(403)
    g.db.commit()
    return {"ok": True}


@app.route("/simular", methods=["GET", "POST"])
def simulator():
    require("admin")
    fields = {
        "received": "Valor recebido",
        "cost": "Custo do serviço",
        "tax": "Tarifas e tributos",
        "returned": "Estornos",
        "management": "Administração",
        "commission": "Comissão",
        "individual": "Benefício individual",
    }
    sources = [
        "Mensalidade",
        "Anuidade",
        "Benefício vendido",
        "Contribuição voluntária",
        "Indicação elegível",
    ]
    values = dict(zip(fields, [1000, 350, 50, 0, 200, 100, 100]))
    source = sources[0]
    if request.method == "POST":
        source = request.form["source"]
        if source not in sources:
            abort(400)
        values = {k: cents(request.form[k]) for k in fields}
    remainder = values["received"] - sum(
        v for k, v in values.items() if k != "received"
    )
    return page(
        "simular",
        fields=fields,
        values=values,
        sources=sources,
        source=source,
        remainder=remainder,
    )


financeiro.install(sys.modules[__name__])
