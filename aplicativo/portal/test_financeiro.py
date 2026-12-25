import json, os, time, secrets, hmac, unittest
from unittest.mock import patch
import test_portal as t
from livro import Book, Rejected, DAY
from financeiro import disclosure


class Finance(unittest.TestCase):
    setUp = t.Portal.setUp

    def test_api(self):
        c, _ = t.register(71)
        with c.session_transaction() as sess:
            uid = sess["uid"]
            headers = {"X-CSRF": sess["csrf"]}

        def post(k, data, **kw):
            return c.post(
                "/api/financeiro",
                headers=headers,
                json=dict(kind=k, key=secrets.token_hex(), data=data, **kw),
            )

        assert c.get("/financeiro").status_code == 200
        assert post("kyc", dict(ref="k1", status="aprovado")).status_code == 403
        assert (
            post("kyc", dict(ref="k1", status="pendente"), uid="outro").status_code
            == 403
        )
        assert post("kyc", dict(ref="k1", status="pendente")).status_code == 200
        assert post("pix_entrada", dict(ref="p", amount=500)).status_code == 403
        assert c.get("/transparencia").status_code == 200
        assert t.app.test_client().get("/api/financeiro").status_code == 403
        secret = secrets.token_hex(32)
        config = dict(banco=dict(secret=secret, accounts=[uid], events=["pix_entrada"]))

        def hook(n=500, stamp=None, account=uid):
            stamp = str(stamp or int(time.time()))
            body = json.dumps(
                dict(
                    key="evt1",
                    kind="pix_entrada",
                    uid=account,
                    data=dict(ref="p", amount=n),
                    currency="BRL",
                )
            ).encode()
            sig = hmac.digest(
                secret.encode(), stamp.encode() + b"." + body, "sha256"
            ).hex()
            return c.post(
                "/api/instituicoes/banco",
                headers={"X-Timestamp": stamp, "X-Signature": sig},
                data=body,
                content_type="application/json",
            )

        with patch.dict(os.environ, GC_BANK_KEYS=json.dumps(config)):
            assert hook(stamp=1).status_code == 403
            assert hook(account="outro").status_code == 403
            assert hook().status_code == 200
            assert hook().status_code == 200
            assert hook(501).status_code == 422
            assert c.get("/api/financeiro").json["saldo"] == 500
        for i, role in enumerate(["admin", "igreja"]):
            user, _ = t.register(80 + i)
            with user.session_transaction() as sess, t.Session(t.engine) as db:
                db.get(t.Person, sess["uid"]).role = role
                db.commit()
            assert user.get("/financeiro").status_code == 200
            if role == "admin":
                assert t.send(user, "/financeiro", kind="publicar").status_code == 422

    def test_ledger(self):
        with t.Session(t.engine) as db:
            b = Book(db, 1736942400)

            def post(k, u="p", **data):
                return b.post(secrets.token_hex(), "a", u, k, data)

            def verify(u, k):
                for status in ["pendente", "aprovado"]:
                    post(k, u, ref=u, status=status)

            verify("p", "kyc")
            post("aporte", amount=10000, ref="capital")
            post("perdas", amount=2000)
            with self.assertRaises(Rejected):
                post("limite", amount=8001)
            post("limite", amount=8000)
            post("pix_entrada", amount=5000, ref="a")
            post("pix_solicitado", ref="b", amount=3000, destino="teste")
            with self.assertRaises(Rejected):
                post("pix_solicitado", ref="c", amount=2001, destino="teste")
            with self.assertRaises(Rejected):
                post("pix_confirmado", amount=3001, ref="b")
            post("pix_falhou", amount=3000, ref="b")
            post("pix_solicitado", ref="d", amount=1000, destino="teste")
            post("pix_confirmado", amount=1000, ref="d")
            post("conciliar", amount=4000)
            assert b.report()["conciliacao"]["local"]["gap"] == 0
            for card in ("virtual", "fisico"):
                for status in (
                    ["solicitado", "emitido"]
                    + (["enviado"] if card == "fisico" else [])
                    + ["ativo"]
                ):
                    post("cartao", ref=card, status=status, card=card)
            post(
                "compra_debito", ref="deb", amount=200, card="fisico", card_ref="fisico"
            )
            post(
                "compra_credito",
                ref="cred",
                amount=3000,
                card="virtual",
                card_ref="virtual",
            )
            post("cartao", ref="fisico", status="bloqueado", card="fisico")
            with self.assertRaises(Rejected):
                post(
                    "compra_debito",
                    ref="deb2",
                    amount=200,
                    card="fisico",
                    card_ref="fisico",
                )
            with self.assertRaises(Rejected):
                disclosure(b)
            post("pagar_fatura", due="2025-02-10", amount=2000)
            b = Book(db, b.ts + 30 * DAY)
            assert b.report()["faixas"]["1_30"] == 1000
            with self.assertRaises(Rejected):
                post(
                    "compra_credito",
                    ref="x",
                    amount=1,
                    card="virtual",
                    card_ref="virtual",
                )
            post("pagar_fatura", due="2025-02-10", amount=1000)
            assert b.account("p")["saldo"] == 800
            assert b.account("p")["disponivel"] == 8000
            assert b.report()["adimplencia_pct"] == 0
            assert b.report()["diferenca_contabil"] == 0

    def test_affiliate(self):
        with t.Session(t.engine) as db:
            b = Book(db)
            b.post(
                "1",
                "p",
                "p",
                "plano",
                dict(
                    id="x",
                    kind="mensal",
                    created=b.ts,
                    partner="igreja",
                    amount=1490,
                    fees=50,
                    commission=100,
                ),
            )

            def pay():
                b.post("2", "admin", "igreja", "repasse", dict(id="x"))

            with self.assertRaises(Rejected):
                pay()
            for status in ["pendente", "aprovado"]:
                b.post(status, "a", "igreja", "kyb", dict(ref="y", status=status))
            with self.assertRaises(Rejected):
                pay()
            b = Book(db, b.ts + 8 * DAY)
            pay()
            pay()
            assert b.report()["comissoes_pagas"] == 100
            b.post("3", "p", "p", "estorno", dict(id="x"))
            assert b.report()["recuperar"] == 100
            assert b.report()["resultado"] == -50

    def test_publication(self):
        admin, _ = t.register(99)
        with admin.session_transaction() as sess, t.Session(t.engine) as db:
            db.get(t.Person, sess["uid"]).role = "admin"
            b = Book(db)
            b.post(
                "capital", "admin", "sistema", "aporte", dict(amount=10000, ref="ap")
            )
            for n in range(5):
                uid = "privado" + str(n)

                def add(k, **params):
                    b.post(secrets.token_hex(), "admin", uid, k, params)

                for status in ("pendente", "aprovado"):
                    add("kyc", ref=uid, status=status)
                add("limite", amount=1000)
                for status in ("solicitado", "emitido", "ativo"):
                    add("cartao", card="virtual", status=status, ref=uid)
                add(
                    "compra_credito",
                    ref="c" + uid,
                    amount=750,
                    card_ref=uid,
                    card="virtual",
                )
            db.commit()
        page = t.send(admin, "/financeiro", kind="publicar")
        assert page.status_code == 200 and "37,50" in page.text
        assert t.send(admin, "/financeiro", kind="publicar").status_code == 422
        public = t.app.test_client().get(
            "/transparencia", headers={"Accept": "application/json"}
        )
        assert "privado" not in public.text and public.json["dados"]["aberto"] == 3750
