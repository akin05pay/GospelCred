from collections import Counter

"""Portal e entrada normalizada de eventos de homologação."""

import hmac, json, os
import click
from flask import request, g, abort, jsonify
from sqlalchemy import select
from livro import Book, Published, Rejected, lock, need, reference, day

FIELDS = {
    "kyc": "status ref",
    "kyb": "status ref",
    "aporte": "amount ref",
    "perdas": "amount",
    "limite": "amount",
    "pix_entrada": "amount ref",
    "pix_solicitado": "amount ref destino",
    "pix_confirmado": "amount ref",
    "pix_falhou": "amount ref",
    "cartao": "card status ref",
    "compra_debito": "amount ref card card_ref",
    "compra_credito": "amount ref card card_ref",
    "pagar_fatura": "amount due",
    "despesa": "amount category",
    "posicao": "amount product",
    "conciliar": "amount",
    "repasse": "id",
}
BANK = {
    "kyc",
    "kyb",
    "pix_entrada",
    "pix_confirmado",
    "pix_falhou",
    "cartao",
    "compra_debito",
    "compra_credito",
    "posicao",
    "conciliar",
}
GLOBAL = {"aporte", "perdas", "despesa", "conciliar"}


def disclosure(book):
    report = book.report()
    borrowers = [u for u, bills in book.invoices.items() if bills]
    need(
        len(borrowers) >= 5, "A publicação exige pelo menos cinco titulares com fatura."
    )
    data = {"titulares": len(borrowers)}
    risks = [book.account(u)["risco"] for u in borrowers]
    groups = Counter(
        (
            bool(x["aberto"]),
            bool(x["vencido"]),
            bool(x["pago"]),
            bool(x["pagas_no_prazo"]),
            x["faturas_vencidas"] > x["pagas_no_prazo"],
        )
        for x in risks
    )
    if min(groups.values()) >= 5:
        for key in (
            "aberto",
            "vencido",
            "pago",
            "inadimplencia_saldo_pct",
            "adimplencia_pct",
        ):
            if report[key] is not None:
                data[key] = report[key]
    return data


def install(s):
    app = s.app

    @app.errorhandler(Rejected)
    def invalid(exc):
        g.db.rollback()
        if request.is_json:
            return jsonify(erro=str(exc)), 422
        return s.page("financeiro", erro=str(exc)), 422

    @app.get("/transparencia")
    def public_report():
        snap = g.db.scalar(select(Published).order_by(Published.at.desc()).limit(1))
        if request.accept_mimetypes.best == "application/json":
            return jsonify(
                dados=snap.data if snap else None, at=snap.at if snap else None
            )
        return s.page("transparencia", snap=snap)

    @app.cli.command("monitorar")
    @click.option("--strict", is_flag=True)
    def monitorar(strict):
        with s.Session(s.engine) as db:
            report = Book(db).report()
            click.echo(json.dumps(report, ensure_ascii=False))
            if strict and report["alertas"]:
                raise click.exceptions.Exit(1)

    def record(actor, uid, k, key, p, source):
        reference(key)
        need(isinstance(k, str) and k in FIELDS, "Evento inválido.")
        need(
            isinstance(p, dict) and set(p) == set(FIELDS[k].split()),
            "Confira os campos do evento.",
        )
        for name, v in p.items():
            if name == "amount":
                need(type(v) == int and abs(v) <= 10**11, "Valor inválido.")
            else:
                reference(v)
        if k in GLOBAL:
            uid = "sistema"
        else:
            reference(uid)
            person = g.db.get(s.Person, uid, populate_existing=True)
            role = "igreja" if k in ("kyb", "repasse") else "cliente"
            need(person and person.role == role, "Titular incompatível.")
            if k == "repasse":
                need(
                    g.db.scalar(select(s.Partner).filter_by(owner=uid, enabled=True)),
                    "Afiliado inativo.",
                )
        book = Book(g.db)
        row = book.post(actor + "/" + key, actor, uid, k, dict(p, source=source))
        seq = row.seq
        g.db.commit()
        return jsonify(seq=seq) if request.is_json else s.redirect("/financeiro", 303)

    @app.post("/api/instituicoes/<bank>")
    def bank_event(bank):
        reference(bank)
        config = json.loads(os.environ.get("GC_BANK_KEYS", "{}")).get(bank, {})
        secret = config.get("secret", "")
        stamp = request.headers.get("X-Timestamp", "")
        if (
            bank == "local"
            or len(secret) < 32
            or not stamp.isascii()
            or not stamp.isdigit()
            or len(stamp) > 11
            or abs(s.now() - int(stamp)) > 300
        ):
            abort(403)
        signature = hmac.digest(
            secret.encode(), stamp.encode() + b"." + request.get_data(), "sha256"
        ).hex()
        if not hmac.compare_digest(
            signature.encode(), request.headers.get("X-Signature", "").encode()
        ):
            abort(403)
        body = request.get_json()
        need(
            isinstance(body, dict)
            and set(body) == {"key", "uid", "kind", "data", "currency"}
            and body["currency"] == "BRL",
            "Envelope inválido.",
        )
        k = body["kind"]
        uid = body["uid"]
        if (
            not isinstance(k, str)
            or k not in BANK
            or k not in config.get("events", [])
            or uid not in config.get("accounts", [])
            or (k == "conciliar" and uid != "sistema")
        ):
            abort(403)
        lock(g.db)
        return record("bank/" + bank, uid, k, body["key"], body["data"], bank)

    @app.route("/financeiro", methods=["GET", "POST"])
    @app.route("/api/financeiro", methods=["GET", "POST"])
    def finance():
        s.require()
        u = g.user
        admin = u.role == "admin"
        if request.method == "POST":
            lock(g.db)
            if request.is_json:
                body = request.get_json()
                need(isinstance(body, dict), "Informe um objeto.")
                k = body.get("kind")
                key = body.get("key")
                p = body.get("data")
            else:
                body = request.form
                k = body.get("kind")
                key = body.get("key")
                p = {a: body.get(a, "") for a in FIELDS.get(k, "").split()}
                if "amount" in p:
                    p["amount"] = s.cents(p["amount"])
            uid = body.get("uid", u.id)
            source = body.get("source", "local")
            reference(source)
            need(isinstance(k, str) and isinstance(p, dict), "Evento inválido.")
            if admin and k == "publicar":
                period = day(s.now()).strftime("%Y-%m")
                need(
                    not g.db.get(Published, period),
                    "Já existe uma publicação neste mês.",
                )
                g.db.add(
                    Published(period=period, at=s.now(), data=disclosure(Book(g.db)))
                )
                return s.finish("/transparencia")
            if not admin:
                if uid != u.id:
                    abort(403)
                allowed = (k in ("kyc", "kyb") and p.get("status") == "pendente") or (
                    u.role == "cliente"
                    and (
                        k in ("pix_solicitado", "pagar_fatura")
                        or k == "cartao"
                        and p.get("status") in ("solicitado", "bloqueado")
                    )
                )
                if not allowed:
                    abort(403)
                if source != "local":
                    config = json.loads(os.environ.get("GC_BANK_KEYS", "{}")).get(
                        source, {}
                    )
                    if uid not in config.get("accounts", []):
                        abort(403)
            return record("user/" + u.id, uid, k, key, p, source)
        book = Book(g.db)
        if admin:
            data = dict(
                relatorio=book.report(),
                atrasos=[
                    dict(uid=uid, vencimento=f["due"], saldo=f["open"])
                    for uid, bills in book.invoices.items()
                    for f in bills.values()
                    if f["open"] and f["due"] < day(book.ts).isoformat()
                ],
                reservas=list(book.pending.values()),
                eventos=[
                    dict(seq=r.seq, uid=r.uid, tipo=r.kind, at=r.at, dados=r.data)
                    for r in reversed(book.rows[-100:])
                ],
                repasses=[
                    dict(id=x["id"], uid=x["partner"], valor=x["commission"])
                    for x in book.sales.values()
                    if x["commission"] and x["status"] == "provisionada"
                ],
            )
        elif u.role == "igreja":
            data = dict(verificacao=book.cases.get(u.id))
            partner = g.db.scalar(select(s.Partner).filter_by(owner=u.id))
            if partner:
                users = set(
                    g.db.scalars(select(s.Person.id).filter_by(ref=partner.code))
                )
                paid = {
                    r.data["id"]
                    for r in book.rows
                    if r.uid == u.id and r.kind == "repasse"
                }
                sales = [
                    x
                    for x in book.sales.values()
                    if x["partner"] == u.id and x["commission"]
                ]
                groups = [
                    {x["uid"] for x in sales if x["status"] == "provisionada"},
                    {x["uid"] for x in sales if x["id"] in paid},
                    {
                        x["uid"]
                        for x in sales
                        if x["id"] in paid and x["status"] == "revertida"
                    },
                ]

                counts = Counter(
                    tuple(user in group for group in groups) for user in users
                )
                if counts and min(counts.values()) >= 5:
                    data.update(
                        pendente=-book.balance["comissao/" + u.id],
                        recuperar=book.balance["recuperar/" + u.id],
                        pago=sum(x["commission"] for x in sales if x["id"] in paid),
                    )
        else:
            data = book.account(u.id)
            data["extrato"] = [
                dict(tipo=r.kind, at=r.at, valor=-r.lines["wallet/" + u.id])
                for r in reversed(book.rows)
                if "wallet/" + u.id in r.lines
            ][:100]
        if request.path.startswith("/api/"):
            return jsonify(data)
        return s.page("financeiro", a=data, fields=FIELDS, token=s.token)
