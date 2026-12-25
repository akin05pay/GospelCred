"""Contratos de staging com fornecedores simulados exclusivamente nos testes."""

import base64
import hmac
import json
import os
import secrets
import unittest
from unittest.mock import Mock, patch

from foundation import Audit, Base, Membership, Notice, Profile, now, uid
from integrated import create, dispatch
from providers import Invalid, Unavailable, next_identity, phone
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session
from twilio.request_validator import RequestValidator

URL = "https://portal.invalid"


class Contracts(unittest.TestCase):
    def setUp(self):
        self.key = secrets.token_hex(32)
        self.env = patch.dict(
            os.environ,
            APP_ORIGIN=URL,
            STAGING_EMAILS="teste@example.invalid",
            STAGING_PHONES="+5511900000000",
            IDENTITY_ENABLED="yes",
            OTP_ENABLED="yes",
            DIDIT_WEBHOOK_SECRET=self.key,
            TWILIO_ACCOUNT_SID="AC" + "0" * 32,
            TWILIO_AUTH_TOKEN=self.key,
        )
        self.env.start()
        self.addCleanup(self.env.stop)
        self.db = create_engine(
            "sqlite://",
            execution_options={"schema_translate_map": {"gc_private": None}},
        )
        Base.metadata.create_all(self.db)
        self.sub = uid()
        self.sid = uid()
        self.user = dict(id=self.sub, email_confirmed_at="date", factors=[])
        self.auth = Mock()
        self.didit = Mock()
        self.auth.call.side_effect = self.provider
        self.app = create(self.db, self.auth, self.didit)
        self.c = self.app.test_client()
        self.creds = dict(email="teste@example.invalid", password=secrets.token_hex(12))
        self.assertEqual(self.post("/api/auth/signup", self.creds).status_code, 202)
        self.assertEqual(self.post("/api/auth/login", self.creds).status_code, 200)

    def provider(self, method, path, token=None, data=None):
        if path == "user":
            return self.user
        if path.startswith("token"):
            claims = dict(
                sub=self.sub, session_id=self.sid, aal="aal2", exp=now() + 600
            )
            return dict(
                access_token="x."
                + base64.urlsafe_b64encode(json.dumps(claims).encode()).decode()
                + ".x"
            )
        if path == "verify":
            if data["token"] != "123456":
                raise Invalid()
            self.user.update(phone="5511900000000", phone_confirmed_at="date")
        return {}

    def post(self, path, data):
        return self.c.post(path, json=data, base_url=URL, headers={"Origin": URL})

    def get(self, path):
        return self.c.get(path, base_url=URL)

    def test_otp(self):
        d = dict(phone="(11) 90000-0000")
        self.assertEqual(phone(d["phone"]), "+5511900000000")
        for op, code in [("send", 202), ("resend", 429)]:
            self.assertEqual(self.post("/api/auth/otp/" + op, d).status_code, code)
        self.assertEqual(
            self.post("/api/auth/otp/verify", dict(**d, code="987654")).status_code, 400
        )
        self.assertEqual(
            self.post("/api/auth/otp/verify", dict(**d, code="123456")).status_code, 200
        )
        assert self.get("/api/auth/session").json["phone_verified"]

    def test_expired(self):
        d = dict(phone="11900000000")
        self.post("/api/auth/otp/send", d)
        with Session(self.db) as db:
            db.get(Profile, self.sub).expires = 1
            db.commit()
        assert (
            self.post("/api/auth/otp/verify", dict(**d, code="123456")).status_code
            == 403
        )

    def test_permissions(self):
        assert self.get("/api/admin/integrations/status").status_code == 403
        assert (
            self.c.patch(
                "/api/customers/me",
                json={"role": "admin"},
                headers={"Origin": URL},
                base_url=URL,
            ).status_code
            == 400
        )
        assert (
            self.c.post(
                "/api/auth/logout",
                json={},
                base_url=URL,
                headers={"Origin": "https://other.invalid"},
            ).status_code
            == 403
        )
        assert self.post("/api/auth/logout", {}).status_code == 200
        assert self.get("/api/auth/session").status_code == 401

    def test_session(self):
        assert (
            self.c.delete(
                "/api/security/sessions/" + self.sid,
                json={},
                headers={"Origin": URL},
                base_url=URL,
            ).status_code
            == 200
        )
        assert self.get("/api/auth/session").status_code == 401

    def test_org(self):
        with Session(self.db) as db:
            db.add(Membership(subject=self.sub, org="a", permission="inspect"))
            db.commit()
        assert self.get("/api/compliance/cases?org=a").status_code == 200
        assert self.get("/api/compliance/cases?org=b").status_code == 403
        assert self.post("/api/compliance/cases/x/review?org=a", {}).status_code == 403

    def prepare(self):
        self.user.update(phone="5511900000000", phone_confirmed_at="date")
        with Session(self.db) as db:
            p = db.get(Profile, self.sub)
            p.name = "Teste"
            p.phone = "+5511900000000"
            p.consent = now()
            db.commit()

    def test_failure(self):
        self.prepare()
        self.didit.create.side_effect = Unavailable()
        assert self.post("/api/kyc/session", {}).json["status"] == "MANUAL_REVIEW"
        assert self.post("/api/kyc/retry", {}).status_code == 409

    def test_didit(self):
        from providers import Didit

        self.prepare()
        external = uid()
        self.didit.create.return_value = (external, "https://test.invalid")
        self.didit.verify.side_effect = Didit().verify
        self.assertEqual(self.post("/api/kyc/session", {}).status_code, 201)

        def hook(status, offset=0, bad=False):
            t = now() + offset
            raw = json.dumps(
                dict(
                    timestamp=t,
                    webhook_type="status.updated",
                    session_id=external,
                    status=status,
                    decision={"secret": "DO_NOT_KEEP"},
                )
            ).encode()
            sig = hmac.digest(self.key.encode(), raw, "sha256").hex()
            return self.c.post(
                "/api/webhooks/didit",
                data=raw,
                base_url=URL,
                content_type="application/json",
                headers={"X-Signature": "bad" if bad else sig, "X-Timestamp": str(t)},
            ).status_code

        assert hook("Approved", bad=True) == 400 and hook("Approved", -500) == 400
        assert hook("In Review", -5) == 204
        assert hook("Declined", -30) == 204
        assert self.get("/api/kyc/status").json["status"] == "MANUAL_REVIEW"
        assert hook("Approved") == hook("Approved") == 204
        assert self.get("/api/kyc/status").json["status"] == "APPROVED"
        assert not self.get("/api/auth/session").json["financial_access"]
        assert next_identity("IN_PROGRESS", "DECLINED") and next_identity(
            "APPROVED", "EXPIRED"
        )
        with Session(self.db) as db:
            assert "DO_NOT_KEEP" not in str(
                [x.detail for x in db.scalars(select(Audit))]
            )
            assert (
                len(
                    list(db.scalars(select(Audit).filter_by(event="identity.approved")))
                )
                == 1
            )

    def test_delivery(self):
        for target in ["delivered", "undelivered"]:
            sid = "SM" + secrets.token_hex(16)
            with Session(self.db) as db:
                db.add(
                    Notice(
                        subject=self.sub,
                        channel="sms",
                        event=uid(),
                        template="identity",
                        sid=sid,
                        status="QUEUED",
                    )
                )
                db.commit()
            path = "/api/webhooks/twilio/status"
            for status in ["sent", target, target, "sent"]:
                d = dict(
                    AccountSid=os.environ["TWILIO_ACCOUNT_SID"],
                    MessageSid=sid,
                    MessageStatus=status,
                )
                assert self.c.post(path, data=d, base_url=URL).status_code == 400
                sig = RequestValidator(self.key).compute_signature(URL + path, d)
                self.assertEqual(
                    self.c.post(
                        path, data=d, base_url=URL, headers={"X-Twilio-Signature": sig}
                    ).status_code,
                    204,
                )
            with Session(self.db) as db:
                assert (
                    db.scalar(select(Notice).filter_by(sid=sid)).status
                    == target.upper()
                )

    def test_job(self):
        self.prepare()
        with Session(self.db) as db:
            db.get(Profile, self.sub).sms = True
            n = Notice(
                subject=self.sub,
                channel="sms",
                event=uid(),
                template="identity",
                status="QUEUED",
            )
            db.add(n)
            db.commit()
            provider = Mock()
            provider.send.side_effect = Unavailable()
            dispatch(db, provider, URL)
            assert n.status == "QUEUED" and n.due > now()

    def test_resume_mfa(self):
        pending = uid()
        self.user["factors"] = [
            dict(id=pending, factor_type="totp", status="unverified")
        ]
        assert self.get("/api/security/mfa").json["pending"] == [pending]
        path = "/api/security/step-up"
        assert self.post(path, {"enroll": True}).status_code == 409
        assert self.post(path, {"cancel": uid()}).status_code == 403
        assert self.post(path, {"cancel": pending}).status_code == 200
        self.auth.call.assert_called_with(
            "DELETE", "factors/" + pending, unittest.mock.ANY
        )
        self.user["factors"][0]["status"] = "verified"
        assert self.post(path, {"cancel": pending}).status_code == 403

    def test_mfa_rejects_wrong_identity_or_level(self):
        factor = uid()
        self.user["factors"] = [dict(id=factor, factor_type="totp", status="verified")]
        for sub, level in [(uid(), "aal2"), (self.sub, "aal1"), (self.sub, "aal2")]:

            def call(method, path, token=None, data=None):
                if path.endswith("/challenge"):
                    return {"id": uid()}
                if path.endswith("/verify"):
                    payload = dict(
                        sub=sub, session_id=self.sid, aal=level, exp=now() + 300
                    )
                    return dict(
                        access_token="x."
                        + base64.urlsafe_b64encode(
                            json.dumps(payload).encode()
                        ).decode()
                        + ".x"
                    )
                if (
                    path == "user"
                    and token
                    and token
                    != self.c.get_cookie(
                        "__Host-gc-access", domain="portal.invalid"
                    ).value
                ):
                    return dict(self.user, id=sub)
                return self.provider(method, path, token, data)

            self.auth.call.side_effect = call
            r = self.post("/api/security/step-up", dict(factor=factor, code="123456"))
            self.assertEqual(
                r.status_code, 200 if sub == self.sub and level == "aal2" else 403
            )
