import os, unittest, secrets

os.environ.update(
    APP_SECRET=secrets.token_hex(32),
    APP_DATABASE_URL="sqlite://",
    APP_ORIGIN="http://localhost:5180",
)
from service import (
    app,
    Session,
    engine,
    Person,
    Plan,
    Partner,
    Policy,
    select,
    limiter,
    Base,
)

app.testing = True
limiter.enabled = False
pw = "apenas-para-teste"


def send(client, path, **data):
    with client.session_transaction() as s:
        data["csrf"] = s["csrf"]
    return client.post(path, data=data, follow_redirects=True)


def register(i, code=None):
    c = app.test_client()
    c.get("/convite/" + code if code else "/cadastro")
    r = send(
        c,
        "/cadastro",
        name="Pessoa " + str(i),
        email=str(i) + "@example.invalid",
        phone="11912345678",
        accept="1",
        affiliate="1",
        password=pw,
    )
    assert r.status_code == 200
    return c, r.text.split("<code>")[1].split("</code>")[0]


def auth(i):
    c = app.test_client()
    c.get("/")
    assert (
        send(c, "/entrar", email=str(i) + "@example.invalid", password=pw).status_code
        == 200
    )
    return c


class Portal(unittest.TestCase):
    def test_reject_script(self):
        c, _ = register(9)
        with c.session_transaction() as s:
            h = {"X-CSRF": s["csrf"]}
        data = dict(
            version=1,
            limit=0,
            stage=0,
            goal=1,
            items=[
                dict(id="GC01", type="pix", name="<b>teste</b>", time=100, amount=1)
            ],
        )
        self.assertEqual(c.post("/estado", json=data, headers=h).status_code, 400)

    def setUp(self):
        Base.metadata.drop_all(engine)
        Base.metadata.create_all(engine)
        with Session(engine) as db:
            from service import DEFAULT

            db.add(Policy(id=1, rates=DEFAULT))
            db.commit()

    def test_recovery(self):
        c, code = register(0)
        d = app.test_client()
        d.get("/")
        data = dict(email="0@example.invalid", password="outra-senha123", recovery=code)
        self.assertEqual(send(d, "/recuperar", **data).status_code, 200)
        self.assertEqual(c.get("/perfil").status_code, 403)
        self.assertEqual(send(c, "/recuperar", **data).status_code, 401)

    def test_roles(self):
        admin, _ = register(1)
        church, _ = register(2)
        with Session(engine) as db:
            db.scalar(
                select(Person).filter_by(email="1@example.invalid")
            ).role = "admin"
            db.commit()
        self.assertIn("R$ 2,00", admin.get("/simular").text)
        self.assertEqual(
            send(
                admin,
                "/admin",
                action="partner",
                email="2@example.invalid",
                name="Igreja Teste",
            ).status_code,
            200,
        )
        self.assertEqual(church.get("/igreja").status_code, 403)
        church = auth(2)
        self.assertEqual(church.get("/qr").mimetype, "image/png")
        self.assertEqual(church.get("/conta").status_code, 403)
        with Session(engine) as db:
            code = db.scalar(select(Partner)).code
        self.assertEqual(
            send(
                admin,
                "/admin",
                action="price",
                version="1",
                mensal="14,90",
                anual="149,90",
                taxa="1",
                comissao="2",
                caixa="200000",
            ).status_code,
            200,
        )
        clients = []
        for i in range(3, 8):
            c, _ = register(i, code)
            clients.append(c)
            self.assertEqual(
                send(c, "/planos", version="1", kind="mensal", accept="on").status_code,
                409,
            )
            self.assertEqual(
                send(c, "/planos", version="2", kind="mensal", accept="on").status_code,
                200,
            )
            self.assertEqual(
                send(c, "/planos", version="2", kind="mensal", accept="on").status_code,
                409,
            )
            if i < 7:
                self.assertIn("ocultos", church.get("/igreja").text)
        html = church.get("/igreja").text
        self.assertIn("10,00", html)
        self.assertNotIn("example.invalid", html)
        self.assertIn("230.000,00", admin.get("/admin?n=3000").text)
        with Session(engine) as db:
            id = db.scalar(
                select(Plan)
                .join(Person, Person.id == Plan.uid)
                .filter(Person.email == "7@example.invalid")
            ).id
        self.assertEqual(send(clients[0], "/planos", refund=id).status_code, 403)
        self.assertIn("Estorno integral", send(c, "/planos", refund=id).text)
        self.assertIn("ocultos", church.get("/igreja").text)
        self.assertIn("R$ 8,00", admin.get("/admin").text)

    def test_isolation(self):
        c, _ = register(0)
        d, _ = register(1)
        self.assertEqual(d.get("/admin").status_code, 403)
        self.assertEqual(c.post("/estado", json={}).status_code, 403)
        with c.session_transaction() as s:
            h = {"X-CSRF": s["csrf"]}
        payload = dict(version=1, limit=0, stage=0, goal=90807, items=[])
        self.assertEqual(c.post("/estado", json=payload, headers=h).status_code, 204)
        self.assertEqual(c.post("/estado", json=payload, headers=h).status_code, 409)
        self.assertIn("90807", c.get("/conta").text)
        self.assertNotIn("90807", d.get("/conta").text)
        self.assertIn("teste privado", send(c, "/mensagens", body="teste privado").text)
        self.assertNotIn("teste privado", d.get("/mensagens").text)
