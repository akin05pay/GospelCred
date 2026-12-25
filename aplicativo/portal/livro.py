"""Livro de teste. Valores inteiros em centavos, lançamentos em partidas dobradas."""

from collections import Counter, defaultdict
from datetime import datetime, timedelta, date
from zoneinfo import ZoneInfo
from sqlalchemy import Column, Integer, String, JSON, select, text
import re, hashlib, json, time
from sqlalchemy.orm import declarative_base

Base = declarative_base()
ZONE = ZoneInfo("America/Sao_Paulo")
DAY = 86400


class Movimento(Base):
    __tablename__ = "gc_ledger"
    seq = Column(Integer, primary_key=True)
    key = Column(String, unique=True, nullable=False)
    fingerprint = Column(String, nullable=False)
    actor = Column(String, nullable=False)
    uid = Column(String, index=True, nullable=False)
    kind = Column(String, index=True, nullable=False)
    at = Column(Integer, nullable=False)
    data = Column(JSON, nullable=False)
    lines = Column(JSON, nullable=False)


class Published(Base):
    __tablename__ = "gc_disclosures"
    period = Column(String, primary_key=True)
    at = Column(Integer, nullable=False)
    data = Column(JSON, nullable=False)


class Rejected(ValueError):
    pass


def need(cond, msg):
    if not cond:
        raise Rejected(msg)


def day(ts):
    return datetime.fromtimestamp(ts, ZONE).date()


def lock(db):
    # Single writer for this small pilot, including shared funding and payouts.
    if db.bind.dialect.name == "postgresql":
        db.execute(text("SELECT pg_advisory_xact_lock(73251002)"))
    else:
        db.execute(text("UPDATE gc_ledger SET seq=seq WHERE 0"))


def signed_key(data):
    return hashlib.sha256(
        json.dumps(data, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


def value(n, zero=False):
    need(type(n) == int and int(not zero) <= n <= 10**11, "Valor inválido em centavos.")
    return n


def reference(code):
    need(
        isinstance(code, str) and re.fullmatch(r"[A-Za-z0-9_-]{1,80}", code),
        "Referência externa inválida.",
    )
    return code


def summary(bills, today):
    opened = late = paid = ontime = due = 0
    ages = Counter({"em_dia": 0, "1_30": 0, "31_60": 0, "61_90": 0, "mais_90": 0})
    worst = 0
    for bill in bills:
        days = (today - date.fromisoformat(bill["due"])).days
        amount = bill["open"]
        opened += amount
        paid += bill["total"] - amount
        if days > 0:
            due += 1
            late += amount
            if bill.get("settled", "9999-12-31") <= bill["due"]:
                ontime += 1
        if amount:
            worst = max(worst, days)
            ages[
                "em_dia"
                if days <= 0
                else "1_30"
                if days <= 30
                else "31_60"
                if days <= 60
                else "61_90"
                if days <= 90
                else "mais_90"
            ] += amount
    return dict(
        aberto=opened,
        vencido=late,
        pago=paid,
        faixas=dict(ages),
        maior_atraso=worst,
        faturas_vencidas=due,
        pagas_no_prazo=ontime,
        adimplencia_pct=round(100 * ontime / due, 2) if due else None,
        inadimplencia_saldo_pct=round(100 * late / opened, 2) if opened else None,
    )


class Book:
    def __init__(self, db, ts=None):
        self.ts = int(time.time()) if ts is None else ts
        self.db = db
        self.balance = Counter()
        self.cases = {}
        self.cards = defaultdict(dict)
        self.limits = Counter()
        self.invoices = defaultdict(dict)
        self.pending = {}
        self.sales = {}
        self.last = {}
        self.holdings = defaultdict(dict)
        self.refs = set()
        self.rows = list(db.scalars(select(Movimento).order_by(Movimento.seq)))
        for row in self.rows:
            self.apply(row)

    def apply(self, row):
        self.balance.update(row.lines)
        k, u, d = row.kind, row.uid, row.data
        if k in ("kyc", "kyb"):
            self.cases[u] = dict(d, kind=k, at=row.at)
        if k == "cartao":
            self.cards[u][d["card"]] = d
        if k == "limite":
            self.limits[u] = d["amount"]
        if k == "compra_credito":
            bill = self.invoices[u].setdefault(
                d["due"], dict(total=0, open=0, due=d["due"])
            )
            bill["total"] += d["amount"]
            bill["open"] += d["amount"]
            bill.pop("settled", None)
        if k == "pagar_fatura":
            bill = self.invoices[u][d["due"]]
            bill["open"] -= d["amount"]
            if bill["open"] == 0:
                bill["settled"] = day(row.at).isoformat()
        if k == "pix_solicitado":
            self.pending[d["ref"]] = dict(d, uid=u, at=row.at)
        if k in ("pix_confirmado", "pix_falhou"):
            self.pending.pop(d["ref"])
        if k == "plano":
            self.sales[d["id"]] = dict(d, uid=u, status="provisionada", at=d["created"])
        if k in ("estorno", "repasse"):
            self.sales[d["id"]]["status"] = "revertida" if k == "estorno" else "paga"
        if k == "posicao":
            self.holdings[u][d["product"]] = dict(d, at=row.at)
        if k == "conciliar":
            self.last[d["source"]] = dict(d, at=row.at)
        if k in ("pix_entrada", "pix_solicitado", "compra_credito", "compra_debito"):
            self.refs.add((d["source"], d["ref"]))

    def verified(self, u, kind="kyc"):
        case = self.cases.get(u, {})
        return (
            case.get("kind") == kind
            and case.get("status") == "aprovado"
            and case["at"] + 365 * DAY > self.ts
        )

    def account(self, u):
        b = self.balance
        bills = list(self.invoices[u].values())
        risk = summary(bills, day(self.ts))
        return dict(
            verificacao=self.cases.get(u),
            saldo=-b["wallet/" + u],
            reservado=-b["hold/" + u],
            limite=self.limits[u],
            disponivel=self.limits[u] - risk["aberto"],
            faturas=bills,
            risco=risk,
            cartoes=self.cards[u],
            patrimonio=self.holdings[u],
        )

    def report(self):
        b = self.balance
        bills = [x for group in self.invoices.values() for x in group.values()]
        result = summary(bills, day(self.ts))

        def total(prefix):
            return sum(v for k, v in b.items() if k.startswith(prefix))

        costs = total("custo/")
        gross = -b["receita"]
        result.update(
            limites=sum(self.limits.values()),
            alocado=sum(self.limits.values()) - result["aberto"],
            capital=-b["aporte"],
            livre=-b["aporte"] - sum(self.limits.values()) - b["perdas"],
            reserva=b["perdas"],
            clientes_com_limite=sum(v > 0 for v in self.limits.values()),
            saldo_carteiras=-total("wallet/"),
            pix_reservado=-total("hold/"),
            pix_pendentes=len(self.pending),
            pix_atrasados=sum(self.ts - x["at"] > 900 for x in self.pending.values()),
            receita_liquida_estornos=gross,
            despesas=costs,
            resultado=gross - costs,
            comissoes_a_pagar=-total("comissao/"),
            comissoes_pagas=-b["repasses"],
            recuperar=total("recuperar/"),
            custos={k: v for k, v in b.items() if k.startswith("custo/")},
            checagens_pendentes=sum(
                x["status"] == "pendente" for x in self.cases.values()
            ),
            diferenca_contabil=sum(b.values()),
            conciliacao=self.last,
        )
        result["utilizacao_pct"] = (
            round(100 * result["aberto"] / result["limites"], 2)
            if result["limites"]
            else None
        )
        result["planos"] = {
            k: sum(
                x["amount"]
                for x in self.sales.values()
                if x["kind"] == k and x["status"] != "revertida"
            )
            for k in ("mensal", "anual")
        }
        result["novos_limites_30d"] = sum(
            r.data["new"]
            for r in self.rows
            if r.kind == "limite" and r.at >= self.ts - 30 * DAY
        )
        result["alertas"] = []
        for test, msg in [
            (result["pix_atrasados"], "Pix pendente há mais de 15 minutos"),
            (result["vencido"], "Faturas em atraso"),
            (result["recuperar"], "Comissão estornada após repasse"),
            (
                result["diferenca_contabil"] or result["livre"] < 0,
                "Inconsistência no livro",
            ),
            (not self.last, "Sem conciliação registrada"),
        ]:
            if test:
                result["alertas"].append(msg)
        for bank, x in self.last.items():
            if x["gap"] or self.ts - x["at"] > DAY:
                result["alertas"].append("Conferir extrato de " + bank)
        return result

    def post(self, key, actor, u, k, p):
        fp = signed_key([actor, u, k, p])
        old = self.db.scalar(select(Movimento).filter_by(key=key))
        if old:
            need(old.fingerprint == fp, "Referência já utilizada com outros dados.")
            return old
        d = dict(p)
        n = d.get("amount")
        lines = Counter()

        def transfer(src, dst, amount):
            value(amount, True)
            lines[src] -= amount
            lines[dst] += amount

        b = self.balance
        wallet = "wallet/" + u
        hold = "hold/" + u
        source = d.get("source", "local")
        reference(source)
        pix = "pix/" + source
        if k in ("pix_entrada", "pix_solicitado", "compra_debito", "compra_credito"):
            d["source"] = source
            reference(d.get("ref"))
            need((source, d["ref"]) not in self.refs, "Transação externa duplicada.")
            value(n)
        if k in ("kyc", "kyb"):
            reference(d.get("ref"))
            need(
                d.get("status") in ("pendente", "aprovado", "recusado", "suspenso"),
                "Estado inválido.",
            )
            previous = self.cases.get(u)
            need(
                d["status"] == "pendente"
                or previous
                and previous["status"] in ("pendente", "aprovado")
                and previous["ref"] == d["ref"]
                and previous["source"] == source,
                "Inicie a verificação ou confira o protocolo.",
            )
            d["source"] = source
        elif k in ("aporte", "perdas", "limite"):
            value(n, k == "limite")
            if k == "aporte":
                reference(d.get("ref"))
                need(
                    not any(
                        r.kind == "aporte" and r.data["ref"] == d["ref"]
                        for r in self.rows
                    ),
                    "Aporte duplicado.",
                )
                transfer("aporte", "capital", n)
            if k == "perdas":
                transfer("capital", "perdas", n)
            if k == "limite":
                need(self.verified(u), "KYC necessário.")
                a = self.account(u)
                delta = n - a["limite"]
                need(n >= a["risco"]["aberto"], "Limite inferior ao uso.")
                need(
                    delta <= 0 or not a["risco"]["vencido"],
                    "Limite em revisão por atraso.",
                )
                d["new"] = max(0, delta)
                if delta >= 0:
                    transfer("capital", "disponivel/" + u, delta)
                else:
                    transfer("disponivel/" + u, "capital", -delta)
            need(b["capital"] + lines["capital"] >= 0, "Capital livre insuficiente.")
        elif k == "pix_entrada":
            transfer(wallet, pix, n)
        elif k == "pix_solicitado":
            reference(d.get("destino"))
            need(
                self.verified(u) and d["ref"] not in self.pending,
                "KYC ou referência inválida.",
            )
            transfer(hold, wallet, n)
        elif k in ("pix_confirmado", "pix_falhou"):
            original = self.pending.get(d.get("ref"))
            need(
                original
                and original["uid"] == u
                and original["amount"] == value(n)
                and original["source"] == source,
                "Pix ou valor divergente.",
            )
            transfer(pix if k == "pix_confirmado" else wallet, hold, n)
        elif k == "cartao":
            c = d.get("card")
            status = d.get("status")
            need(
                c in ("fisico", "virtual")
                and (status == "bloqueado" or self.verified(u)),
                "Cartão ou KYC inválido.",
            )
            oldcard = self.cards[u].get(c, {})
            transitions = {
                None: ["solicitado"],
                "solicitado": ["emitido"],
                "emitido": ["enviado"] if c == "fisico" else ["ativo"],
                "enviado": ["ativo"],
                "ativo": ["bloqueado"],
                "bloqueado": ["ativo"],
            }
            need(
                status in transitions.get(oldcard.get("status"), []),
                "Transição de cartão inválida.",
            )
            reference(d.get("ref"))
            need(
                not oldcard
                or (oldcard["ref"] == d["ref"] and oldcard["source"] == source),
                "Cartão divergente.",
            )
            need(
                not any(
                    x["ref"] == d["ref"] and x["source"] == source
                    for user, cards in self.cards.items()
                    for name, x in cards.items()
                    if (user, name) != (u, c)
                ),
                "Cartão já cadastrado.",
            )
            d["source"] = source
        elif k in ("compra_credito", "compra_debito"):
            card = self.cards[u].get(d.get("card"), {})
            need(
                self.verified(u)
                and card.get("status") == "ativo"
                and card["source"] == source
                and card["ref"] == d.get("card_ref"),
                "Cartão inválido ou bloqueado.",
            )
            if k == "compra_debito":
                transfer("compras/" + source, wallet, n)
            else:
                a = self.account(u)
                need(
                    not a["risco"]["vencido"] and n <= a["disponivel"],
                    "Limite insuficiente ou atraso.",
                )
                due = day(self.ts).replace(day=1) + timedelta(days=32)
                d["due"] = due.replace(day=10).isoformat()
                transfer("disponivel/" + u, "credito/" + u, n)
        elif k == "pagar_fatura":
            bill = self.invoices[u].get(d.get("due"))
            need(bill and value(n) <= bill["open"], "Confira valor e vencimento.")
            transfer("liquidacao", wallet, n)
            transfer("credito/" + u, "disponivel/" + u, n)
        elif k == "plano":
            need(d["id"] not in self.sales, "Plano duplicado.")
            transfer("receita", "caixa", value(n))
            transfer("caixa", "custo/tarifas", d["fees"])
            if d["commission"]:
                transfer("comissao/" + d["partner"], "custo/comissoes", d["commission"])
        elif k in ("estorno", "repasse"):
            sale = self.sales.get(d.get("id"))
            need(
                sale and sale["status"] != "revertida",
                "Plano não localizado ou já estornado.",
            )
            partner = sale["partner"]
            fee = sale["commission"]
            if k == "repasse":
                need(
                    fee
                    and sale["status"] == "provisionada"
                    and self.verified(partner, "kyb")
                    and partner == u,
                    "Verifique KYB e provisão.",
                )
                need(
                    self.ts >= sale["at"] + 7 * DAY,
                    "Aguarde a janela de sete dias do teste.",
                )
                d["amount"] = fee
                transfer("repasses", "comissao/" + partner, fee)
            else:
                need(sale["uid"] == u, "Titular divergente.")
                d["amount"] = sale["amount"]
                transfer("caixa", "receita", sale["amount"])
                if fee:
                    transfer(
                        "custo/comissoes",
                        ("recuperar/" if sale["status"] == "paga" else "comissao/")
                        + partner,
                        fee,
                    )
        elif k == "despesa":
            need(
                d.get("category")
                in (
                    "tecnologia",
                    "logistica",
                    "emissao",
                    "licencas",
                    "atendimento",
                    "outras",
                ),
                "Categoria inválida.",
            )
            transfer("caixa", "custo/" + d["category"], value(n))
        elif k == "posicao":
            need(
                d.get("product") in ("cdb", "wealth", "token_credito"),
                "Produto não cadastrado.",
            )
            value(n, True)
        elif k == "conciliar":
            need(type(n) == int, "Saldo inválido.")
            d.update(source=source, gap=n - b[pix])
        else:
            raise Rejected("Evento desconhecido.")
        need(b[wallet] + lines[wallet] <= 0, "Saldo da carteira insuficiente.")
        need(sum(lines.values()) == 0, "Lançamento inválido.")
        row = Movimento(
            key=key,
            fingerprint=fp,
            actor=actor,
            uid=u,
            kind=k,
            at=self.ts,
            data=d,
            lines=dict(lines),
        )
        self.db.add(row)
        self.db.flush()
        self.apply(row)
        self.rows.append(row)
        return row
